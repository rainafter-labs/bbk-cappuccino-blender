#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""将 i518.blend 导出为面向实时 Web / Three.js 消费的原始 glTF 资产包（B1–B5）。

运行方式：
    blender --background i518.blend --python scripts/export_web.py -- --out dist/web --version 1.0.0

设计约束：
- 只读取当前已打开的 i518.blend，所有修改仅发生在内存中，绝不回写 .blend 文件。
- 不修改 build_i518.py 与 render_validation.py，确保既有 Cycles 渲染路径完全不变。
- 仅导出未压缩原始 GLB（PNG 贴图）、manifest.json、许可声明、署名文件与预览图；
  meshopt / Draco / KTX2 压缩留待下游桌面壳仓库完成。
"""

import argparse
from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_i518  # noqa: E402
from io_scene_gltf2.blender.com.material_helpers import (  # noqa: E402
    create_settings_group,
    get_gltf_node_name,
)

MM = build_i518.MM
KEY_IDS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "STAR", "0", "HASH"]
VARIANTS = ("White", "Black")
BLEND_FILE = REPO_ROOT / "i518.blend"

# 排除在整机缝隙 AO 烘焙之外的部件关键字或后缀（透明覆盖件、发光屏幕、传感器、光圈与内腔遮罩）
AO_EXCLUDED_SUFFIXES = (
    "_FrontGlass",
    "_CrystalCap",
    "_CamLensGlass",
    "_CamIRFilter",
    "_CamApertureStop",
    "_CamInnerBarrel",
    "_ScreenLCD",
    "_ScreenInnerBezel",
    "_InnerChassis",
    "_CamSensor",
    "Cavity",
)

# 不挂接 AO 贴图的材质后缀
NO_AO_MATERIAL_SUFFIXES = (
    "_FrontGlass",
    "_CrystalKeycap",
    "_CamCoverGlass",
    "_LensGlass",
    "_MiddleLensGlass",
    "_RearLensGlass",
    "_CamIRFilter",
    "_Screen",
    "_ScreenBezel",
    "_DarkMatte",
    "_Sensor",
    "_CavityBlack",
)


def parse_args() -> argparse.Namespace:
    """解析 Blender `--` 之后的脚本参数。"""
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export BBK i518 web asset bundle (GLB + manifest)")
    parser.add_argument("--out", default="dist/web", help="Output directory relative to repo root or absolute")
    parser.add_argument("--version", default="1.0.0", help="Asset package semver string")
    parser.add_argument("--zip-out", default=None, help="Output zip archive path")
    parser.add_argument("--ao-size", type=int, default=2048, help="Crevice AO atlas resolution in pixels")
    parser.add_argument("--ao-samples", type=int, default=32, help="Cycles samples for crevice AO baking")
    parser.add_argument("--acoustic-size", type=int, default=1024, help="Acoustic mesh bake resolution in pixels")
    parser.add_argument("--noise-size", type=int, default=256, help="Tileable roughness noise resolution in pixels")
    parser.add_argument("--skip-ao", action="store_true", help="Skip crevice AO baking (debug only)")
    parser.add_argument("--skip-zip", action="store_true", help="Skip creating release zip archive and SHA256SUMS")
    return parser.parse_args(argv)


def resolve_path(raw: str) -> Path:
    """将相对路径解析为基于仓库根目录的绝对路径。"""
    p = Path(raw)
    return p if p.is_absolute() else (REPO_ROOT / p)


def compute_sha256(path: Path) -> str:
    """计算指定文件的 SHA256 十六进制摘要。"""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def get_git_commit() -> str:
    """获取当前仓库 HEAD 提交哈希。"""
    try:
        out = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return out.strip()
    except Exception:
        return "unknown"


def configure_cycles_bake(samples: int = 32) -> None:
    """配置 Cycles 烘焙引擎与可用设备（优先 GPU，回退 CPU）。"""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("CUDA", "OPTIX", "NONE"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type != "CPU" for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue


def count_evaluated_triangles(obj: bpy.types.Object) -> int:
    """统计对象经过修改器评估后的真实三角面数量。"""
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(dg)
    me = eval_obj.to_mesh()
    try:
        me.calc_loop_triangles()
        return len(me.loop_triangles)
    finally:
        eval_obj.to_mesh_clear()


def cleanup_studio_and_zero_roots() -> None:
    """移除 Studio_Lookdev 场景元素并将白/黑两个变体根节点归零。"""
    if "Studio_Lookdev" in bpy.data.collections:
        col = bpy.data.collections["Studio_Lookdev"]
        for ob in list(col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(col)

    for ob_name in ("Studio_Backdrop", "Camera_Hero"):
        ob = bpy.data.objects.get(ob_name)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)

    for variant in VARIANTS:
        root = bpy.data.objects.get(f"Root_BBK_i518_{variant}")
        if root is None:
            raise RuntimeError(f"Missing variant root object: Root_BBK_i518_{variant}")
        root.location = (0.0, 0.0, 0.0)

    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# B1: 数字键连通岛拆分与所有可交互按键枢轴置中
# ---------------------------------------------------------------------------

def _extract_mesh_islands(me: bpy.types.Mesh) -> list[dict]:
    """在 bmesh 中提取互不连通的网格岛及其局部质心/包围盒信息。"""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    visited_verts = set()
    islands = []
    for v in bm.verts:
        if v.index in visited_verts:
            continue
        q = deque([v])
        visited_verts.add(v.index)
        vert_indices = []
        edge_set = set()
        face_set = set()
        while q:
            cur = q.popleft()
            vert_indices.append(cur.index)
            for e in cur.link_edges:
                edge_set.add(e.index)
                ov = e.other_vert(cur)
                if ov.index not in visited_verts:
                    visited_verts.add(ov.index)
                    q.append(ov)
            for f in cur.link_faces:
                face_set.add(f.index)

        coords = [bm.verts[idx].co for idx in vert_indices]
        xs = [c.x for c in coords]
        ys = [c.y for c in coords]
        zs = [c.z for c in coords]
        bbox_min = Vector((min(xs), min(ys), min(zs)))
        bbox_max = Vector((max(xs), max(ys), max(zs)))
        center = 0.5 * (bbox_min + bbox_max)
        islands.append(
            {
                "vert_indices": sorted(vert_indices),
                "edge_indices": sorted(edge_set),
                "face_indices": sorted(face_set),
                "bbox_min": bbox_min,
                "bbox_max": bbox_max,
                "center": center,
            }
        )

    bm.free()
    return islands


def _sort_keypad_islands(islands: list[dict]) -> list[dict]:
    """将 12 个按键岛按手机正面俯视顺序排序为 1 2 3 / 4 5 6 / 7 8 9 / * 0 #。"""
    if len(islands) != 12:
        raise RuntimeError(f"Expected 12 keypad islands, got {len(islands)}")
    by_z = sorted(islands, key=lambda item: -item["center"].z)
    ordered = []
    for row_idx in range(4):
        row = sorted(by_z[row_idx * 3 : (row_idx + 1) * 3], key=lambda item: item["center"].x)
        ordered.extend(row)
    return ordered


def _create_island_object(
    src_obj: bpy.types.Object,
    island: dict,
    new_name: str,
    pivot: Vector,
    col: bpy.types.Collection,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """从源网格提取单个连通岛建立独立对象，平移顶点使枢轴位于局部原点，并保留 UV 与 sharp_edge。"""
    src_me = src_obj.data
    src_bm = bmesh.new()
    src_bm.from_mesh(src_me)
    src_bm.verts.ensure_lookup_table()
    src_bm.edges.ensure_lookup_table()
    src_bm.faces.ensure_lookup_table()

    src_uv_layer = src_bm.loops.layers.uv.active
    src_sharp_attr = src_me.attributes.get("sharp_edge")

    dst_bm = bmesh.new()
    dst_uv_layer = dst_bm.loops.layers.uv.new(src_uv_layer.name if src_uv_layer else "UVMap")
    vert_map = {}
    for vi in island["vert_indices"]:
        sv = src_bm.verts[vi]
        vert_map[vi] = dst_bm.verts.new(sv.co - pivot)

    for fi in island["face_indices"]:
        sf = src_bm.faces[fi]
        nf = dst_bm.faces.new([vert_map[sv.index] for sv in sf.verts])
        nf.smooth = sf.smooth
        nf.material_index = sf.material_index
        if src_uv_layer is not None:
            for sl, dl in zip(sf.loops, nf.loops):
                dl[dst_uv_layer].uv = sl[src_uv_layer].uv

    # 记录每条源边的 sharp 标记以便按顶点对回写到新网格
    sharp_pairs = set()
    if src_sharp_attr is not None:
        for ei in island["edge_indices"]:
            if src_sharp_attr.data[ei].value:
                se = src_bm.edges[ei]
                a, b = se.verts[0].index, se.verts[1].index
                sharp_pairs.add((min(a, b), max(a, b)))

    dst_bm.normal_update()
    dst_me = bpy.data.meshes.new(new_name + "_Mesh")
    dst_bm.to_mesh(dst_me)
    dst_bm.free()

    for mat in src_me.materials:
        dst_me.materials.append(mat)

    # 重建 sharp_edge 布尔属性
    if sharp_pairs:
        old_index_by_dst = {
            idx_i: old_vi for idx_i, old_vi in enumerate(island["vert_indices"])
        }
        sh_dst = dst_me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        for edge in dst_me.edges:
            oa = old_index_by_dst[edge.vertices[0]]
            ob = old_index_by_dst[edge.vertices[1]]
            pair = (min(oa, ob), max(oa, ob))
            sh_dst.data[edge.index].value = pair in sharp_pairs

    dst_me.update()
    src_bm.free()

    new_obj = bpy.data.objects.new(new_name, dst_me)
    col.objects.link(new_obj)
    new_obj.parent = parent
    new_obj.location = tuple(pivot)
    new_obj.visible_shadow = src_obj.visible_shadow

    for mod in src_obj.modifiers:
        if mod.type == "WEIGHTED_NORMAL":
            wn = new_obj.modifiers.new(mod.name, "WEIGHTED_NORMAL")
            wn.mode = mod.mode
            wn.keep_sharp = mod.keep_sharp
            wn.weight = mod.weight

    return new_obj


def recenter_object_origin(obj: bpy.types.Object, pivot_local_to_parent: Vector) -> None:
    """将已有按键网格顶点平移至以给定枢轴为局部原点，保持世界空间几何不变。"""
    delta = pivot_local_to_parent - obj.location
    if delta.length_squared < 1e-12:
        return
    me = obj.data
    for v in me.vertices:
        v.co -= delta
    me.update()
    obj.location = tuple(pivot_local_to_parent)


def split_numeric_keys_and_recenter_buttons(variant: str) -> None:
    """执行 B1：按连通岛拆分 12 个数字键并置中所有交互按键枢轴。"""
    prefix = f"i518_{variant}"
    col = bpy.data.collections[f"BBK_i518_{variant}"]
    root = bpy.data.objects[f"Root_BBK_i518_{variant}"]

    base_obj = bpy.data.objects[f"{prefix}_NumericKeys_Base"]
    cap_obj = bpy.data.objects[f"{prefix}_NumericKeys_CrystalCap"]

    orig_base_tris = count_evaluated_triangles(base_obj)
    orig_cap_tris = count_evaluated_triangles(cap_obj)

    base_islands = _sort_keypad_islands(_extract_mesh_islands(base_obj.data))
    cap_islands = _sort_keypad_islands(_extract_mesh_islands(cap_obj.data))

    split_base_tris = 0
    split_cap_tris = 0
    for key_id, b_isl, c_isl in zip(KEY_IDS, base_islands, cap_islands):
        # 校验 Base 与 CrystalCap 对应键位置一致，并计算共用枢轴
        if (b_isl["center"].xz - c_isl["center"].xz).length > 0.001:
            raise RuntimeError(
                f"Mismatched island centers for {prefix} key {key_id}: "
                f"{b_isl['center']} vs {c_isl['center']}"
            )
        b_min = b_isl["bbox_min"] + base_obj.location
        b_max = b_isl["bbox_max"] + base_obj.location
        c_min = c_isl["bbox_min"] + cap_obj.location
        c_max = c_isl["bbox_max"] + cap_obj.location
        shared_min = Vector((min(b_min.x, c_min.x), min(b_min.y, c_min.y), min(b_min.z, c_min.z)))
        shared_max = Vector((max(b_max.x, c_max.x), max(b_max.y, c_max.y), max(b_max.z, c_max.z)))
        pivot = 0.5 * (shared_min + shared_max)

        new_base = _create_island_object(
            base_obj, b_isl, f"{prefix}_Key_{key_id}_Base", pivot, col, root
        )
        new_cap = _create_island_object(
            cap_obj, c_isl, f"{prefix}_Key_{key_id}_CrystalCap", pivot, col, root
        )
        split_base_tris += count_evaluated_triangles(new_base)
        split_cap_tris += count_evaluated_triangles(new_cap)

    if split_base_tris != orig_base_tris or split_cap_tris != orig_cap_tris:
        raise RuntimeError(
            f"Triangle count mismatch after split for {variant}: "
            f"Base {split_base_tris}!={orig_base_tris}, Cap {split_cap_tris}!={orig_cap_tris}"
        )

    old_base_me = base_obj.data
    old_cap_me = cap_obj.data
    bpy.data.objects.remove(base_obj, do_unlink=True)
    bpy.data.objects.remove(cap_obj, do_unlink=True)
    bpy.data.meshes.remove(old_base_me)
    bpy.data.meshes.remove(old_cap_me)

    # 置中 D-pad 与软键的枢轴（每组 Base 与 CrystalCap 严格共用同一枢轴）
    recenter_specs = [
        (
            [f"{prefix}_DpadRing_Base", f"{prefix}_DpadRing_CrystalCap"],
            Vector((build_i518.DPAD_CX, -6.65 * MM, build_i518.DPAD_CZ)),
        ),
        (
            [f"{prefix}_DpadOK_Base", f"{prefix}_DpadOK_CrystalCap"],
            Vector((build_i518.DPAD_CX, -6.68 * MM, build_i518.DPAD_CZ)),
        ),
        (
            [f"{prefix}_SoftkeyL_Base", f"{prefix}_SoftkeyL_CrystalCap"],
            Vector((-build_i518.SOFT_X, -6.70 * MM, build_i518.SOFT_CZ)),
        ),
        (
            [f"{prefix}_SoftkeyR_Base", f"{prefix}_SoftkeyR_CrystalCap"],
            Vector((+build_i518.SOFT_X, -6.70 * MM, build_i518.SOFT_CZ)),
        ),
    ]
    for names, pivot in recenter_specs:
        for obj_name in names:
            ob = bpy.data.objects[obj_name]
            recenter_object_origin(ob, pivot)

    print(
        f"[B1] {variant}: split 12 numeric keys cleanly "
        f"(Base={split_base_tris} tris, CrystalCap={split_cap_tris} tris) and recentered nav/softkeys"
    )


# ---------------------------------------------------------------------------
# B4: Anchor_* 空物体（带变体前缀，+Z 指向外法线）
# ---------------------------------------------------------------------------

def make_anchor_euler(z_outward_bl: Vector, up_hint_bl: Vector) -> Euler:
    """构造右手正交基旋转，使经过 glTF export_yup 后锚点局部 +Z 对齐 z_outward_bl。

    在 export_yup=True 下，glTF 导出器对空物体应用坐标系相似变换 (x,y,z)_bl -> (x,z,-y)_gltf，
    因此导出后的 glTF 局部 +Z 轴对应 Blender 中的局部 -Y 轴，glTF 局部 +Y 轴对应 Blender +Z 轴。
    """
    y_axis = -z_outward_bl.normalized()
    x_axis = y_axis.cross(up_hint_bl).normalized()
    z_axis = x_axis.cross(y_axis).normalized()
    rot_mat = Matrix((x_axis, y_axis, z_axis)).transposed()
    return rot_mat.to_euler()


def create_variant_anchors(variant: str) -> dict[str, str]:
    """执行 B4：基于 build_i518 常量生成 5 个带变体前缀的锚点空物体。"""
    col = bpy.data.collections[f"BBK_i518_{variant}"]
    root = bpy.data.objects[f"Root_BBK_i518_{variant}"]
    prefix = f"i518_{variant}"

    specs = [
        (
            "usb",
            f"{prefix}_Anchor_USB",
            Vector((build_i518.USB_X, build_i518.USB_Y, build_i518.Z_SHELL_BOT)),
            Vector((0.0, 0.0, -1.0)),
            Vector((0.0, -1.0, 0.0)),
        ),
        (
            "jack",
            f"{prefix}_Anchor_Jack",
            Vector((build_i518.JACK_X, build_i518.JACK_Y, 0.18 * MM)),
            Vector((0.0, 0.0, -1.0)),
            Vector((0.0, -1.0, 0.0)),
        ),
        (
            "speaker",
            f"{prefix}_Anchor_Speaker",
            Vector(
                (
                    build_i518.SPK_CX,
                    build_i518.back_surface_y(build_i518.SPK_CX, build_i518.SPK_CZ),
                    build_i518.SPK_CZ,
                )
            ),
            Vector((0.0, 1.0, 0.0)),
            Vector((0.0, 0.0, 1.0)),
        ),
        (
            "earpiece",
            f"{prefix}_Anchor_Earpiece",
            Vector((build_i518.EAR_CX, build_i518.Y_FRONT, build_i518.EAR_CZ)),
            Vector((0.0, -1.0, 0.0)),
            Vector((0.0, 0.0, 1.0)),
        ),
        (
            "camera",
            f"{prefix}_Anchor_Camera",
            Vector(
                (
                    build_i518.CAM_CX,
                    build_i518.CAM_COVER_GLASS_Y,
                    build_i518.CAM_CZ,
                )
            ),
            Vector((0.0, 1.0, 0.0)),
            Vector((0.0, 0.0, 1.0)),
        ),
    ]

    for _, node_name, loc, z_out, y_hint in specs:
        empty = bpy.data.objects.new(node_name, None)
        empty.empty_display_type = "ARROWS"
        empty.empty_display_size = 0.004
        col.objects.link(empty)
        empty.parent = root
        empty.location = tuple(loc)
        empty.rotation_euler = make_anchor_euler(z_out, y_hint)

    print(f"[B4] {variant}: created {len(specs)} variant anchors (+Z outward)")
    return {key: f"i518_{{v}}_Anchor_{key.upper() if key == 'usb' else key.capitalize()}" for key, *_ in specs}


# ---------------------------------------------------------------------------
# B2: 贴图合成与 Cycles 烘焙
# ---------------------------------------------------------------------------

def _srgb_to_linear(arr: np.ndarray) -> np.ndarray:
    return np.where(arr <= 0.04045, arr / 12.92, np.power((arr + 0.055) / 1.055, 2.4))


def _linear_to_srgb(arr: np.ndarray) -> np.ndarray:
    arr = np.clip(arr, 0.0, 1.0)
    return np.where(arr <= 0.0031308, arr * 12.92, 1.055 * np.power(arr, 1.0 / 2.4) - 0.055)


def _load_source_rgba_array(tex_image: bpy.types.Image) -> np.ndarray:
    """优先从磁盘 textures/ 读取原始 PNG，回退读取 Blender 内存图像像素，返回 top-down float32 [0..1] RGBA。"""
    tex_path = REPO_ROOT / "textures" / tex_image.name
    if not tex_path.exists() and tex_image.filepath:
        cand = Path(bpy.path.abspath(tex_image.filepath))
        if cand.exists():
            tex_path = cand

    if tex_path.exists():
        with Image.open(tex_path) as im:
            return np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0

    w, h = tex_image.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    tex_image.pixels.foreach_get(buf)
    arr = buf.reshape((h, w, 4))
    # Blender image.pixels 为 bottom-up，翻转为 top-down 供 PIL 保存
    return np.flipud(arr)


def _save_and_load_image(img_pil: Image.Image, path: Path, colorspace: str) -> bpy.types.Image:
    """将 PIL 图像保存至临时 PNG 并加载到 bpy.data.images。"""
    img_pil.save(path, format="PNG")
    img = bpy.data.images.load(str(path), check_existing=False)
    img.name = path.name
    img.colorspace_settings.name = colorspace
    return img


def _ensure_gltf_output_group() -> bpy.types.ShaderNodeTree:
    """确保 Blender glTF Material Output 节点组存在，供 Occlusion / Thickness / Iridescence 使用。"""
    group_name = get_gltf_node_name()
    if group_name in bpy.data.node_groups:
        return bpy.data.node_groups[group_name]
    return create_settings_group(group_name)


def _bake_graphic_overlay_textures(
    variant: str, mat: bpy.types.Material, tmp_dir: Path, ao_size: int
) -> tuple[bpy.types.Image, bpy.types.Image, float, float, float]:
    """将 graphic_overlay 材质合成为不透明 BaseColor PNG 与 Roughness PNG，并提取金属度/清漆参数。"""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_node = next(n for n in nt.nodes if n.type == "TEX_IMAGE")

    rgba_mix = next(
        n for n in nt.nodes if n.type == "MIX" and n.data_type == "RGBA"
    )
    float_mix = next(
        n for n in nt.nodes if n.type == "MIX" and n.data_type == "FLOAT"
    )

    base_col_lin = np.array(rgba_mix.inputs[6].default_value[:3], dtype=np.float32)
    base_rough = float(float_mix.inputs[2].default_value)
    ink_rough = float(float_mix.inputs[3].default_value)
    metallic = float(bsdf.inputs["Metallic"].default_value)
    coat_weight = float(bsdf.inputs["Coat Weight"].default_value)
    coat_rough = float(bsdf.inputs["Coat Roughness"].default_value)

    src_rgba = _load_source_rgba_array(tex_node.image)
    ink_lin = _srgb_to_linear(src_rgba[..., :3])
    alpha = src_rgba[..., 3:4]

    out_lin = base_col_lin[None, None, :] * (1.0 - alpha) + ink_lin * alpha
    out_srgb = np.round(_linear_to_srgb(out_lin) * 255.0).astype(np.uint8)

    rough_val = base_rough * (1.0 - alpha[..., 0]) + ink_rough * alpha[..., 0]
    rough_u8 = np.round(np.clip(rough_val, 0.0, 1.0) * 255.0).astype(np.uint8)

    slot = mat.name.replace(f"M_i518_{variant}_", "")
    base_img = _save_and_load_image(
        Image.fromarray(out_srgb, mode="RGB"),
        tmp_dir / f"T_Web_{variant}_{slot}_BaseColor.png",
        "sRGB",
    )

    rough_pil = Image.fromarray(rough_u8, mode="L")
    # 避免 Roughness 尺寸恰好与 AO 图相同而触发 glTF exporter 的 ORM 合并逻辑造成 UVMap 冲突
    if rough_pil.size == (ao_size, ao_size):
        half = max(128, ao_size // 2)
        rough_pil = rough_pil.resize((half, half), Image.Resampling.BILINEAR)
    rough_img = _save_and_load_image(
        rough_pil,
        tmp_dir / f"T_Web_{variant}_{slot}_Roughness.png",
        "Non-Color",
    )
    return base_img, rough_img, metallic, coat_weight, coat_rough


def _bake_tileable_noise_roughness(
    mat: bpy.types.Material, tmp_dir: Path, noise_size: int
) -> bpy.types.Image:
    """使用 Blender 4D 环面映射将程序化 Noise 粗糙度烘焙为严格无缝平铺 PNG（Non-Color）。"""
    nt = mat.node_tree
    noise = next(n for n in nt.nodes if n.type == "TEX_NOISE")
    ramp = next(n for n in nt.nodes if n.type == "MAP_RANGE")

    scale = float(noise.inputs["Scale"].default_value)
    detail = float(noise.inputs["Detail"].default_value)
    to_min = float(ramp.inputs["To Min"].default_value)
    to_max = float(ramp.inputs["To Max"].default_value)
    from_min = float(ramp.inputs["From Min"].default_value)
    from_max = float(ramp.inputs["From Max"].default_value)

    tile_m = 0.025  # 25 mm 物理平铺单元
    radius = (scale * tile_m) / (2.0 * math.pi)

    # 构造临时平面 + 临时烘焙材质在 Cycles EMIT 下烘焙 4D 周期噪波
    bm = bmesh.new()
    v0 = bm.verts.new((0.0, 0.0, 0.0))
    v1 = bm.verts.new((1.0, 0.0, 0.0))
    v2 = bm.verts.new((1.0, 1.0, 0.0))
    v3 = bm.verts.new((0.0, 1.0, 0.0))
    f = bm.faces.new([v0, v1, v2, v3])
    uv_l = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_l].uv = uv
    plane_me = bpy.data.meshes.new("_tmp_noise_plane")
    bm.to_mesh(plane_me)
    bm.free()
    plane_ob = bpy.data.objects.new("_tmp_noise_plane", plane_me)
    bpy.context.scene.collection.objects.link(plane_ob)

    bake_img = bpy.data.images.new(
        f"_tmp_{mat.name}_rough", width=noise_size, height=noise_size, alpha=False, float_buffer=False
    )
    bake_img.colorspace_settings.name = "Non-Color"

    tmp_mat = bpy.data.materials.new("_tmp_noise_bake_mat")
    tnt = tmp_mat.node_tree
    tnt.nodes.clear()
    out = tnt.nodes.new("ShaderNodeOutputMaterial")
    emit = tnt.nodes.new("ShaderNodeEmission")

    tc = tnt.nodes.new("ShaderNodeTexCoord")
    sep = tnt.nodes.new("ShaderNodeSeparateXYZ")
    tnt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    def _angle_node(sock):
        mul = tnt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 2.0 * math.pi
        tnt.links.new(sock, mul.inputs[0])
        return mul.outputs["Value"]

    def _trig_scaled(angle_sock, op: str):
        trig = tnt.nodes.new("ShaderNodeMath")
        trig.operation = op
        tnt.links.new(angle_sock, trig.inputs[0])
        sc = tnt.nodes.new("ShaderNodeMath")
        sc.operation = "MULTIPLY"
        sc.inputs[1].default_value = radius
        tnt.links.new(trig.outputs["Value"], sc.inputs[0])
        return sc.outputs["Value"]

    au = _angle_node(sep.outputs["X"])
    av = _angle_node(sep.outputs["Y"])

    comb = tnt.nodes.new("ShaderNodeCombineXYZ")
    tnt.links.new(_trig_scaled(au, "COSINE"), comb.inputs["X"])
    tnt.links.new(_trig_scaled(au, "SINE"), comb.inputs["Y"])
    tnt.links.new(_trig_scaled(av, "COSINE"), comb.inputs["Z"])

    n4 = tnt.nodes.new("ShaderNodeTexNoise")
    n4.noise_dimensions = "4D"
    n4.inputs["Scale"].default_value = 1.0
    n4.inputs["Detail"].default_value = detail
    tnt.links.new(comb.outputs["Vector"], n4.inputs["Vector"])
    tnt.links.new(_trig_scaled(av, "SINE"), n4.inputs["W"])

    mr = tnt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = from_min
    mr.inputs["From Max"].default_value = from_max
    mr.inputs["To Min"].default_value = to_min
    mr.inputs["To Max"].default_value = to_max
    tnt.links.new(n4.outputs["Fac"], mr.inputs["Value"])

    tnt.links.new(mr.outputs["Result"], emit.inputs["Color"])
    tnt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    tex_target = tnt.nodes.new("ShaderNodeTexImage")
    tex_target.image = bake_img
    tnt.nodes.active = tex_target
    tex_target.select = True

    plane_ob.data.materials.append(tmp_mat)

    configure_cycles_bake(samples=1)
    bpy.ops.object.select_all(action="DESELECT")
    plane_ob.select_set(True)
    bpy.context.view_layer.objects.active = plane_ob
    bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)

    out_path = tmp_dir / f"T_Web_{mat.name.replace('M_i518_', '')}_Roughness.png"
    buf = np.empty(noise_size * noise_size * 4, dtype=np.float32)
    bake_img.pixels.foreach_get(buf)
    arr = np.flipud(buf.reshape((noise_size, noise_size, 4)))
    gray_u8 = np.round(np.clip(arr[..., 0], 0.0, 1.0) * 255.0).astype(np.uint8)
    loaded_img = _save_and_load_image(Image.fromarray(gray_u8, mode="L"), out_path, "Non-Color")

    bpy.data.objects.remove(plane_ob, do_unlink=True)
    bpy.data.meshes.remove(plane_me)
    bpy.data.materials.remove(tmp_mat)
    bpy.data.images.remove(bake_img)
    return loaded_img


def _assign_physical_box_uv(obj: bpy.types.Object, tile_m: float = 0.025) -> None:
    """为使用平铺粗糙度贴图的网格生成等比例三轴盒式 UV，替换原微型重叠 UV。"""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    inv_tile = 1.0 / tile_m
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if ay >= ax and ay >= az:
                u, v = co.x * inv_tile, co.z * inv_tile
            elif ax >= ay and ax >= az:
                u, v = co.y * inv_tile, co.z * inv_tile
            else:
                u, v = co.x * inv_tile, co.y * inv_tile
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    me.update()


def _project_acoustic_non_overlapping_uv(
    spk_obj: bpy.types.Object, pin_obj: bpy.types.Object
) -> None:
    """为共用 AcousticMesh 材质的扬声器与听筒声学网投影紧凑且不重叠的 +Y 平面 UV。"""
    def _front_bounds(ob: bpy.types.Object) -> tuple[float, float, float, float]:
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        xs = []
        zs = []
        for f in bm.faces:
            if f.normal.y >= 0.25:
                for v in f.verts:
                    xs.append(v.co.x)
                    zs.append(v.co.z)
        bm.free()
        if not xs:
            raise RuntimeError(f"No +Y front faces found on {ob.name}")
        return min(xs), max(xs), min(zs), max(zs)

    s_min_x, s_max_x, s_min_z, s_max_z = _front_bounds(spk_obj)
    p_min_x, p_max_x, p_min_z, p_max_z = _front_bounds(pin_obj)
    spk_dx = max(s_max_x - s_min_x, 1e-6)
    spk_dz = max(s_max_z - s_min_z, 1e-6)
    pin_dx = max(p_max_x - p_min_x, 1e-6)
    pin_dz = max(p_max_z - p_min_z, 1e-6)

    margin_uv = 0.03
    gap_uv = 0.05
    avail = 0.96 - margin_uv  # 保留 [0.96..1.00] 给侧面安全停放点 (0.985, 0.985)

    # 对比横向并排与纵向堆叠两种紧凑排布，选取像素密度更高者且保持 X/Z 物理等比例
    scale_h = min((avail - gap_uv) / (spk_dx + pin_dx), avail / max(spk_dz, pin_dz))
    scale_v = min(avail / max(spk_dx, pin_dx), (avail - gap_uv) / (spk_dz + pin_dz))

    if scale_h >= scale_v:
        scale = scale_h
        spk_u0, spk_v0 = margin_uv, margin_uv
        pin_u0, pin_v0 = margin_uv + spk_dx * scale + gap_uv, margin_uv
    else:
        scale = scale_v
        spk_u0, spk_v0 = margin_uv, margin_uv
        pin_u0, pin_v0 = margin_uv, margin_uv + spk_dz * scale + gap_uv

    park_uv = (0.985, 0.985)

    def _project(
        ob: bpy.types.Object,
        min_x: float,
        min_z: float,
        u0: float,
        v0: float,
    ) -> tuple[float, float, float, float]:
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
        us, vs = [], []
        for f in bm.faces:
            if f.normal.y >= 0.25:
                for loop in f.loops:
                    co = loop.vert.co
                    u = u0 + (co.x - min_x) * scale
                    v = v0 + (co.z - min_z) * scale
                    loop[uv_layer].uv = (u, v)
                    us.append(u)
                    vs.append(v)
            else:
                # 侧面统一停放在安全角落，完全远离两块主岛
                for loop in f.loops:
                    loop[uv_layer].uv = park_uv
        bm.to_mesh(me)
        bm.free()
        me.update()
        return min(us), max(us), min(vs), max(vs)

    a_spk = _project(spk_obj, s_min_x, s_min_z, spk_u0, spk_v0)
    a_pin = _project(pin_obj, p_min_x, p_min_z, pin_u0, pin_v0)

    for lbl, (u0, u1, v0, v1) in (("BackSpeakerMesh", a_spk), ("BackPinMesh", a_pin)):
        assert 0.01 <= u0 and u1 <= 0.97 and 0.01 <= v0 and v1 <= 0.97, (
            f"{lbl} AcousticMesh UV out of safe [0.01..0.97] bounds: {(u0, u1, v0, v1)}"
        )
    disjoint_u = (a_spk[1] + 0.03 <= a_pin[0]) or (a_pin[1] + 0.03 <= a_spk[0])
    disjoint_v = (a_spk[3] + 0.03 <= a_pin[2]) or (a_pin[3] + 0.03 <= a_spk[2])
    assert disjoint_u or disjoint_v, f"AcousticMesh UV islands overlap: spk={a_spk}, pin={a_pin}"


def _bake_acoustic_mesh_maps(
    variant: str, mat: bpy.types.Material, tmp_dir: Path, size: int
) -> tuple[bpy.types.Image, bpy.types.Image]:
    """用 Cycles 从原 Voronoi+Bump 材质烘焙 AcousticMesh 的 BaseColor 与 Normal PNG。"""
    prefix = f"i518_{variant}"
    spk_obj = bpy.data.objects[f"{prefix}_BackSpeakerMesh"]
    pin_obj = bpy.data.objects[f"{prefix}_BackPinMesh"]
    _project_acoustic_non_overlapping_uv(spk_obj, pin_obj)

    other_variant = "Black" if variant == "White" else "White"
    other_col = bpy.data.collections[f"BBK_i518_{other_variant}"]
    prev_other_hide_v = other_col.hide_viewport
    prev_other_hide_r = other_col.hide_render
    other_col.hide_viewport = True
    other_col.hide_render = True

    nt = mat.node_tree
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    nt.nodes.active = tex_node
    tex_node.select = True

    configure_cycles_bake(samples=8)

    def _init_image_fill(img: bpy.types.Image, rgba: tuple[float, float, float, float]) -> None:
        arr = np.empty((size, size, 4), dtype=np.float32)
        arr[..., :] = rgba
        img.pixels.foreach_set(arr.ravel())

    def _run_bake(
        bake_type: str,
        pass_filter: set[str],
        colorspace: str,
        suffix: str,
        fill_rgba: tuple[float, float, float, float],
    ) -> bpy.types.Image:
        # 使用线性浮点缓冲承接 Cycles 烘焙结果，避免 8-bit sRGB 图像被隐式编码后再叠加一次 _linear_to_srgb 导致双重伽马泛灰
        img = bpy.data.images.new(
            f"_tmp_{variant}_acoustic_{suffix}", width=size, height=size, alpha=False, float_buffer=True
        )
        img.colorspace_settings.name = "Non-Color"
        _init_image_fill(img, fill_rgba)
        tex_node.image = img

        bpy.ops.object.select_all(action="DESELECT")
        spk_obj.select_set(True)
        bpy.context.view_layer.objects.active = spk_obj
        bpy.ops.object.bake(
            type=bake_type,
            pass_filter=pass_filter if pass_filter else set(),
            margin=6,
            use_clear=False,
        )

        bpy.ops.object.select_all(action="DESELECT")
        pin_obj.select_set(True)
        bpy.context.view_layer.objects.active = pin_obj
        bpy.ops.object.bake(
            type=bake_type,
            pass_filter=pass_filter if pass_filter else set(),
            margin=6,
            use_clear=False,
        )

        out_path = tmp_dir / f"T_Web_{variant}_AcousticMesh_{suffix}.png"
        buf = np.empty(size * size * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = np.flipud(buf.reshape((size, size, 4)))
        if colorspace == "sRGB":
            # 浮点线性缓冲仅做一次 sRGB 编码写入 PNG，确保深黑防尘网色值与 Cycles 渲染严格一致
            rgb_u8 = np.round(_linear_to_srgb(arr[..., :3]) * 255.0).astype(np.uint8)
        else:
            rgb_u8 = np.round(np.clip(arr[..., :3], 0.0, 1.0) * 255.0).astype(np.uint8)
        saved = _save_and_load_image(Image.fromarray(rgb_u8, mode="RGB"), out_path, colorspace)
        bpy.data.images.remove(img)
        return saved

    bg_col = (0.012, 0.012, 0.014, 1.0) if variant == "Black" else (0.014, 0.014, 0.016, 1.0)
    base_img = _run_bake("DIFFUSE", {"COLOR"}, "sRGB", "BaseColor", bg_col)
    norm_img = _run_bake("NORMAL", set(), "Non-Color", "Normal", (0.5, 0.5, 1.0, 1.0))

    nt.nodes.remove(tex_node)
    other_col.hide_viewport = prev_other_hide_v
    other_col.hide_render = prev_other_hide_r
    return base_img, norm_img


def _is_ao_target_object(obj: bpy.types.Object) -> bool:
    if obj.type != "MESH":
        return False
    return not any(suf in obj.name for suf in AO_EXCLUDED_SUFFIXES)


def _setup_ao_uv_atlas(target_objs: list[bpy.types.Object]) -> None:
    """为目标不透明结构件创建第二套 UVMap_AO，压缩不可见内侧面并用较小间距紧凑打包图集。"""
    for ob in target_objs:
        uvs = ob.data.uv_layers
        if len(uvs) == 0:
            uvs.new(name="UVMap")
        if "UVMap_AO" not in uvs:
            uvs.new(name="UVMap_AO")
        uvs["UVMap_AO"].active = True
        uvs[0].active_render = True

    bpy.ops.object.select_all(action="DESELECT")
    for ob in target_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = target_objs[0]

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.005)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 缩小朝向机身内部且被 InnerChassis 遮挡的不可见内表面，把像素预算让位给外部壳面与缝隙
    for ob in target_objs:
        name = ob.name
        is_front_shell = name.endswith("_FrontShell")
        is_back_cover = name.endswith("_BackCover")
        is_bot_plate = name.endswith("_BottomPortPlate")
        is_key_base = name.endswith("_Base")
        if not (is_front_shell or is_back_cover or is_bot_plate or is_key_base):
            continue

        bm = bmesh.new()
        bm.from_mesh(ob.data)
        uv_layer = bm.loops.layers.uv.get("UVMap_AO")
        if uv_layer is not None:
            for f in bm.faces:
                c = f.calc_center_median()
                is_internal = (
                    (is_front_shell and f.normal.y > 0.7 and c.y > -4.8 * MM)
                    or (is_back_cover and f.normal.y < -0.7 and c.y < 4.5 * MM)
                    or (is_bot_plate and f.normal.z > 0.7 and c.z > 2.0 * MM)
                    or (is_key_base and f.normal.y > 0.7)
                )
                if is_internal and len(f.loops) > 0:
                    cu = sum(l[uv_layer].uv.x for l in f.loops) / len(f.loops)
                    cv = sum(l[uv_layer].uv.y for l in f.loops) / len(f.loops)
                    for l in f.loops:
                        uv = l[uv_layer].uv
                        l[uv_layer].uv = (cu + (uv.x - cu) * 0.15, cv + (uv.y - cv) * 0.15)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    for ob in target_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = target_objs[0]

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.005)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 恢复主 UV 层为当前激活状态
    for ob in target_objs:
        ob.data.uv_layers[0].active = True
        ob.data.uv_layers[0].active_render = True


def _bake_crevice_ao_atlas(
    variant: str, target_objs: list[bpy.types.Object], tmp_dir: Path, size: int, samples: int
) -> bpy.types.Image:
    """在隐藏玻璃罩与另一配色的前提下，用 Cycles AmbientOcclusion 节点烘焙整机缝隙 AO 图集。"""
    other_variant = "Black" if variant == "White" else "White"
    cur_col = bpy.data.collections[f"BBK_i518_{variant}"]
    other_col = bpy.data.collections[f"BBK_i518_{other_variant}"]

    prev_other_v = other_col.hide_viewport
    prev_other_r = other_col.hide_render
    other_col.hide_viewport = True
    other_col.hide_render = True

    # 隐藏透明覆盖件，防止玻璃/透明键帽遮挡底印刷孔、屏幕与摄像头深腔
    hidden_transparent = []
    for ob in cur_col.objects:
        if ob.type == "MESH" and (
            ob.name.endswith(("_FrontGlass", "_CrystalCap")) or "_CamLensGlass" in ob.name
        ):
            hidden_transparent.append((ob, ob.hide_viewport, ob.hide_render))
            ob.hide_viewport = True
            ob.hide_render = True

    bake_img = bpy.data.images.new(
        f"_tmp_{variant}_ao", width=size, height=size, alpha=False, float_buffer=False
    )
    bake_img.colorspace_settings.name = "Non-Color"
    # 预先填充纯白无遮蔽背景，避免图集岛外空白像素在 mipmap / bilinear 采样时向边缘渗漏黑边
    bake_img.pixels.foreach_set(np.ones(size * size * 4, dtype=np.float32))

    ao_mat = bpy.data.materials.new(f"_tmp_{variant}_ao_bake_mat")
    ant = ao_mat.node_tree
    ant.nodes.clear()
    out = ant.nodes.new("ShaderNodeOutputMaterial")
    emit = ant.nodes.new("ShaderNodeEmission")
    ao_micro = ant.nodes.new("ShaderNodeAmbientOcclusion")
    ao_micro.samples = 16
    ao_micro.inside = False
    ao_micro.only_local = False
    ao_micro.inputs["Distance"].default_value = 0.0015  # 1.5 mm 按键/接缝微遮蔽

    ao_macro = ant.nodes.new("ShaderNodeAmbientOcclusion")
    ao_macro.samples = 16
    ao_macro.inside = False
    ao_macro.only_local = False
    ao_macro.inputs["Distance"].default_value = 0.006   # 6.0 mm 镜头/接口/大凹槽遮蔽

    ao_min = ant.nodes.new("ShaderNodeMath")
    ao_min.operation = "MINIMUM"
    ant.links.new(ao_micro.outputs["AO"], ao_min.inputs[0])
    ant.links.new(ao_macro.outputs["AO"], ao_min.inputs[1])

    ant.links.new(ao_min.outputs["Value"], emit.inputs["Color"])
    ant.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    uv_node = ant.nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = "UVMap_AO"
    tex_node = ant.nodes.new("ShaderNodeTexImage")
    tex_node.image = bake_img
    ant.links.new(uv_node.outputs["UV"], tex_node.inputs["Vector"])
    ant.nodes.active = tex_node
    tex_node.select = True

    # 临时替换全部目标网格的材质并激活 UVMap_AO 进行 EMIT 烘焙
    saved_materials = {}
    for ob in target_objs:
        saved_materials[ob.name] = list(ob.data.materials)
        ob.data.materials.clear()
        ob.data.materials.append(ao_mat)
        ob.data.uv_layers["UVMap_AO"].active = True

    configure_cycles_bake(samples=samples)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in target_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = target_objs[0]
    bpy.ops.object.bake(type="EMIT", margin=8, use_clear=False)

    # 恢复原材质、活动 UV 和可见性
    for ob in target_objs:
        ob.data.materials.clear()
        for m in saved_materials[ob.name]:
            ob.data.materials.append(m)
        ob.data.uv_layers[0].active = True
        ob.data.uv_layers[0].active_render = True

    for ob, hv, hr in hidden_transparent:
        ob.hide_viewport = hv
        ob.hide_render = hr
    other_col.hide_viewport = prev_other_v
    other_col.hide_render = prev_other_r

    buf = np.empty(size * size * 4, dtype=np.float32)
    bake_img.pixels.foreach_get(buf)
    arr = np.flipud(buf.reshape((size, size, 4)))
    gray_u8 = np.round(np.clip(arr[..., 0], 0.0, 1.0) * 255.0).astype(np.uint8)
    out_path = tmp_dir / f"T_Web_{variant}_CreviceAO.png"
    saved_ao = _save_and_load_image(Image.fromarray(gray_u8, mode="L"), out_path, "Non-Color")

    bpy.data.materials.remove(ao_mat)
    bpy.data.images.remove(bake_img)
    return saved_ao


# ---------------------------------------------------------------------------
# B3: 实时材质重建（Principled BSDF + KHR 扩展 + glTF Material Output）
# ---------------------------------------------------------------------------

def _attach_gltf_output(
    nt: bpy.types.NodeTree,
    *,
    ao_img: bpy.types.Image | None = None,
    thickness: float | None = None,
    iridescence: float | None = None,
) -> None:
    """在材质节点树中添加 glTF Material Output 节点并挂接 Occlusion / Thickness / Iridescence。"""
    group_tree = _ensure_gltf_output_group()
    gnode = nt.nodes.new("ShaderNodeGroup")
    gnode.node_tree = group_tree
    gnode.label = "glTF Material Output"

    if ao_img is not None:
        uv_ao = nt.nodes.new("ShaderNodeUVMap")
        uv_ao.uv_map = "UVMap_AO"
        tex_ao = nt.nodes.new("ShaderNodeTexImage")
        tex_ao.image = ao_img
        tex_ao.interpolation = "Linear"
        nt.links.new(uv_ao.outputs["UV"], tex_ao.inputs["Vector"])
        nt.links.new(tex_ao.outputs["Color"], gnode.inputs["Occlusion"])

    if thickness is not None:
        gnode.inputs["Thickness"].default_value = thickness
    if iridescence is not None:
        gnode.inputs["Iridescence Factor"].default_value = iridescence


def _rebuild_principled_base(mat: bpy.types.Material) -> tuple[bpy.types.NodeTree, bpy.types.Node]:
    """清空材质节点并建立标准的 Principled BSDF -> Material Output 结构。"""
    mat.surface_render_method = "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf


def rebuild_variant_materials(variant: str, args: argparse.Namespace, tmp_dir: Path) -> None:
    """执行 B2 + B3：为指定变体烘焙贴图并重建所有实时 PBR 材质。"""
    col = bpy.data.collections[f"BBK_i518_{variant}"]
    prefix = f"M_i518_{variant}_"

    # 1. 为需要平铺 Noise 粗糙度的网格生成物理等比例盒式 UV，并先烘焙 Noise Roughness
    noise_mats = {}
    noise_objects = []
    for ob in col.objects:
        if ob.type != "MESH" or not ob.data.materials:
            continue
        mat = ob.data.materials[0]
        if mat and not mat.name.endswith("_AcousticMesh") and any(n.type == "TEX_NOISE" for n in mat.node_tree.nodes):
            noise_objects.append(ob)
            if mat.name not in noise_mats:
                noise_mats[mat.name] = _bake_tileable_noise_roughness(mat, tmp_dir, args.noise_size)

    for ob in noise_objects:
        _assign_physical_box_uv(ob, tile_m=0.025)

    # 2. 合成 6 张 graphic_overlay 的 BaseColor + Roughness
    graphic_baked = {}
    for mat in bpy.data.materials:
        if not mat.name.startswith(prefix):
            continue
        if any(n.type == "MIX" for n in mat.node_tree.nodes) and any(
            n.type == "TEX_IMAGE" for n in mat.node_tree.nodes
        ):
            graphic_baked[mat.name] = _bake_graphic_overlay_textures(
                variant, mat, tmp_dir, args.ao_size
            )

    # 3. 烘焙 AcousticMesh 的 BaseColor + Normal
    acoustic_mat = bpy.data.materials[f"{prefix}AcousticMesh"]
    acoustic_base_img, acoustic_norm_img = _bake_acoustic_mesh_maps(
        variant, acoustic_mat, tmp_dir, args.acoustic_size
    )

    # 4. 收集目标结构网格，展开 UVMap_AO 并烘焙整机缝隙 AO
    ao_targets = [ob for ob in col.objects if _is_ao_target_object(ob)]
    ao_img = None
    if not args.skip_ao and ao_targets:
        _setup_ao_uv_atlas(ao_targets)
        ao_img = _bake_crevice_ao_atlas(variant, ao_targets, tmp_dir, args.ao_size, args.ao_samples)

    # 5. 按材质类别逐一重建为实时 PBR + glTF KHR 扩展
    for mat in list(bpy.data.materials):
        if not mat.name.startswith(prefix):
            continue
        slot = mat.name[len(prefix) :]
        use_ao = ao_img if (ao_img is not None and not mat.name.endswith(NO_AO_MATERIAL_SUFFIXES)) else None

        if mat.name in graphic_baked:
            base_img, rough_img, metallic, coat_w, coat_r = graphic_baked[mat.name]
            nt, bsdf = _rebuild_principled_base(mat)
            uv0 = nt.nodes.new("ShaderNodeUVMap")
            uv0.uv_map = "UVMap"
            t_col = nt.nodes.new("ShaderNodeTexImage")
            t_col.image = base_img
            t_col.extension = "CLIP"
            t_rgh = nt.nodes.new("ShaderNodeTexImage")
            t_rgh.image = rough_img
            t_rgh.extension = "CLIP"
            nt.links.new(uv0.outputs["UV"], t_col.inputs["Vector"])
            nt.links.new(uv0.outputs["UV"], t_rgh.inputs["Vector"])
            nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Coat Weight"].default_value = coat_w
            bsdf.inputs["Coat Roughness"].default_value = coat_r
            _attach_gltf_output(nt, ao_img=use_ao)

        elif mat.name in noise_mats:
            old_bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            base_col = tuple(old_bsdf.inputs["Base Color"].default_value)
            metallic = float(old_bsdf.inputs["Metallic"].default_value)
            ior = float(old_bsdf.inputs["IOR"].default_value)
            coat_w = float(old_bsdf.inputs["Coat Weight"].default_value)
            coat_r = float(old_bsdf.inputs["Coat Roughness"].default_value)

            nt, bsdf = _rebuild_principled_base(mat)
            uv0 = nt.nodes.new("ShaderNodeUVMap")
            uv0.uv_map = "UVMap"
            t_rgh = nt.nodes.new("ShaderNodeTexImage")
            t_rgh.image = noise_mats[mat.name]
            t_rgh.extension = "REPEAT"
            nt.links.new(uv0.outputs["UV"], t_rgh.inputs["Vector"])
            nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
            bsdf.inputs["Base Color"].default_value = base_col
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["IOR"].default_value = ior
            bsdf.inputs["Coat Weight"].default_value = coat_w
            bsdf.inputs["Coat Roughness"].default_value = coat_r
            _attach_gltf_output(nt, ao_img=use_ao)

        elif slot == "AcousticMesh":
            nt, bsdf = _rebuild_principled_base(mat)
            uv0 = nt.nodes.new("ShaderNodeUVMap")
            uv0.uv_map = "UVMap"
            t_col = nt.nodes.new("ShaderNodeTexImage")
            t_col.image = acoustic_base_img
            t_col.extension = "CLIP"
            t_nrm = nt.nodes.new("ShaderNodeTexImage")
            t_nrm.image = acoustic_norm_img
            t_nrm.extension = "CLIP"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 1.0
            nt.links.new(uv0.outputs["UV"], t_col.inputs["Vector"])
            nt.links.new(uv0.outputs["UV"], t_nrm.inputs["Vector"])
            nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.90
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.14
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.22
            if "Sheen Roughness" in bsdf.inputs:
                bsdf.inputs["Sheen Roughness"].default_value = 0.78
            if "Sheen Tint" in bsdf.inputs:
                bsdf.inputs["Sheen Tint"].default_value = (0.055, 0.055, 0.060, 1.0)
            _attach_gltf_output(nt, ao_img=use_ao)

        elif slot == "FrontGlass":
            nt, bsdf = _rebuild_principled_base(mat)
            mat.surface_render_method = "BLENDED"
            bsdf.inputs["Base Color"].default_value = (0.992, 0.992, 0.994, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.0
            bsdf.inputs["IOR"].default_value = 1.49
            bsdf.inputs["Transmission Weight"].default_value = 1.0
            _attach_gltf_output(nt, thickness=0.42 * MM)

        elif slot == "CrystalKeycap":
            nt, bsdf = _rebuild_principled_base(mat)
            mat.surface_render_method = "BLENDED"
            bsdf.inputs["Base Color"].default_value = (0.996, 0.996, 0.998, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.012
            bsdf.inputs["IOR"].default_value = 1.49
            bsdf.inputs["Transmission Weight"].default_value = 0.98
            _attach_gltf_output(nt, thickness=0.50 * MM)

        elif slot == "CamCoverGlass":
            nt, bsdf = _rebuild_principled_base(mat)
            mat.surface_render_method = "BLENDED"
            bsdf.inputs["Base Color"].default_value = (0.990, 0.993, 0.996, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.0
            bsdf.inputs["IOR"].default_value = 1.52
            bsdf.inputs["Transmission Weight"].default_value = 1.0
            _attach_gltf_output(nt, thickness=0.15 * MM, iridescence=0.18)

        elif slot in build_i518.LENS_OPTICS:
            ior, roughness, transmission, _ = build_i518.LENS_OPTICS[slot]
            nt, bsdf = _rebuild_principled_base(mat)
            mat.surface_render_method = "BLENDED"
            bsdf.inputs["Base Color"].default_value = (*transmission, 1.0)
            bsdf.inputs["Roughness"].default_value = roughness
            bsdf.inputs["IOR"].default_value = ior
            bsdf.inputs["Transmission Weight"].default_value = 0.98
            _attach_gltf_output(nt, thickness=0.50 * MM, iridescence=0.12)

        elif slot == "DarkMatte":
            # 纯黑内衬遮光体：ShaderNodeBackground 触发 KHR_materials_unlit
            mat.surface_render_method = "DITHERED"
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bg = nt.nodes.new("ShaderNodeBackground")
            bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            bg.inputs["Strength"].default_value = 1.0
            nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        elif slot == "Screen":
            # 屏幕材质保持占位不变（白色保留待机时钟与发射强度，黑色保持深色高光）
            continue

        else:
            # 其余纯 Principled 材质（Accent, BodyRecess, CamBezel, DarkGloss, DarkGunmetal, Keycap, MeshDark, Black MidBand, CavityBlack, Sensor）
            if use_ao is not None:
                _attach_gltf_output(mat.node_tree, ao_img=use_ao)

    print(
        f"[B2/B3] {variant}: baked {len(graphic_baked)} graphic overlays, "
        f"{len(noise_mats)} tileable noises, AcousticMesh, and CreviceAO ({len(ao_targets)} meshes)"
    )


# ---------------------------------------------------------------------------
# B5: GLB 导出、uvFlipY 实测、manifest.json、署名与 zip 打包
# ---------------------------------------------------------------------------

def _read_glb(glb_path: Path) -> tuple[dict, bytes]:
    """读取 GLB 的 JSON chunk 与 BIN chunk。"""
    data = glb_path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2:
        raise RuntimeError(f"Invalid GLB header in {glb_path}")
    offset = 12
    gltf_json = None
    bin_blob = b""
    while offset < total_len:
        chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        payload = data[offset : offset + chunk_len]
        offset += chunk_len
        if chunk_type == 0x4E4F534A:
            gltf_json = json.loads(payload.decode("utf-8"))
        elif chunk_type == 0x004E4942:
            bin_blob = payload
    if gltf_json is None:
        raise RuntimeError("Missing JSON chunk in GLB")
    return gltf_json, bin_blob


def _read_accessor_vec(gltf: dict, bin_blob: bytes, accessor_idx: int) -> list[tuple[float, ...]]:
    """从 GLB BIN chunk 中读取指定 accessor 的浮点向量列表。"""
    acc = gltf["accessors"][accessor_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    base_off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    comp_count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    stride = bv.get("byteStride") or (comp_count * 4)
    fmt = "<" + ("f" * comp_count)
    return [
        struct.unpack_from(fmt, bin_blob, base_off + i * stride)
        for i in range(acc["count"])
    ]


def inspect_glb_metadata(glb_path: Path) -> tuple[bool, list[dict]]:
    """从导出的 GLB 中实测 ScreenLCD 的 uvFlipY 与全部嵌入 PNG 贴图尺寸。"""
    gltf, bin_blob = _read_glb(glb_path)

    # 1. 实测 i518_White_ScreenLCD 正面顶点（glTF +Z 朝前）顶部与底部的 V 坐标
    node_map = {n["name"]: n for n in gltf.get("nodes", []) if "name" in n}
    scr_node = node_map["i518_White_ScreenLCD"]
    prim = gltf["meshes"][scr_node["mesh"]]["primitives"][0]
    positions = _read_accessor_vec(gltf, bin_blob, prim["attributes"]["POSITION"])
    normals = _read_accessor_vec(gltf, bin_blob, prim["attributes"]["NORMAL"])
    uvs = _read_accessor_vec(gltf, bin_blob, prim["attributes"]["TEXCOORD_0"])

    front_pts = [
        (pos[1], uv[1])
        for pos, nrm, uv in zip(positions, normals, uvs)
        if nrm[2] > 0.5  # Blender -Y 正面经过 export_yup 后对应 glTF +Z
    ]
    if not front_pts:
        raise RuntimeError("Failed to find front-facing vertices on i518_White_ScreenLCD in GLB")
    top_y = max(y for y, _ in front_pts)
    bot_y = min(y for y, _ in front_pts)
    top_vs = [v for y, v in front_pts if y >= top_y - 0.001]
    bot_vs = [v for y, v in front_pts if y <= bot_y + 0.001]
    avg_top_v = sum(top_vs) / len(top_vs)
    avg_bot_v = sum(bot_vs) / len(bot_vs)
    # Three.js DataTexture 默认 flipY=false（图像第 0 行在 v=0）；若 glTF 顶部 v 接近 0，则 uvFlipY=False
    uv_flip_y = avg_top_v > avg_bot_v

    # 2. 解析所有嵌入 PNG 尺寸与名称
    textures_meta = []
    for idx, img_info in enumerate(gltf.get("images", [])):
        bv = gltf["bufferViews"][img_info["bufferView"]]
        start = bv.get("byteOffset", 0)
        raw = bin_blob[start : start + bv["byteLength"]]
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise RuntimeError(f"Embedded GLB image[{idx}] ({img_info.get('name')}) is not PNG")
        w, h = struct.unpack_from(">II", raw, 16)
        textures_meta.append(
            {
                "name": img_info.get("name", f"image_{idx}"),
                "mimeType": img_info.get("mimeType", "image/png"),
                "size": [w, h],
                "bytes": len(raw),
            }
        )

    print(
        f"[B5] Inspected GLB ScreenLCD UVs: top_v={avg_top_v:.4f}, bot_v={avg_bot_v:.4f} -> "
        f"uvFlipY={uv_flip_y}; {len(textures_meta)} embedded PNG textures"
    )
    return uv_flip_y, textures_meta


def build_manifest(
    version: str,
    source_commit: str,
    blend_sha256: str,
    uv_flip_y: bool,
    textures_meta: list[dict],
) -> dict:
    """构造 manifest.json v1（契约三）。"""
    keys = {
        "OK": {
            "node": "i518_{v}_DpadOK_CrystalCap",
            "baseNode": "i518_{v}_DpadOK_Base",
        },
        "DPAD": {
            "node": "i518_{v}_DpadRing_CrystalCap",
            "baseNode": "i518_{v}_DpadRing_Base",
            "mode": "angular",
            "map": ["RIGHT", "UP", "LEFT", "DOWN"],
        },
        "SOFTKEY_L": {
            "node": "i518_{v}_SoftkeyL_CrystalCap",
            "baseNode": "i518_{v}_SoftkeyL_Base",
            "mode": "rocker_v",
            "map": ["LSK", "SEND"],
        },
        "SOFTKEY_R": {
            "node": "i518_{v}_SoftkeyR_CrystalCap",
            "baseNode": "i518_{v}_SoftkeyR_Base",
            "mode": "rocker_v",
            "map": ["RSK", "POWER"],
        },
    }
    for key_id in KEY_IDS:
        keys[key_id] = {
            "node": f"i518_{{v}}_Key_{key_id}_CrystalCap",
            "baseNode": f"i518_{{v}}_Key_{key_id}_Base",
        }

    return {
        "manifestVersion": 1,
        "device": "bbk-i518",
        "assetVersion": version,
        "sourceCommit": source_commit,
        "blendSha256": blend_sha256,
        "coordinateSystem": {
            "units": "meters",
            "up": "+Y",
            "front": "+Z",
            "anchorOutwardAxis": "+Z",
            "scale": 1.0,
        },
        "variants": {
            "White": "Root_BBK_i518_White",
            "Black": "Root_BBK_i518_Black",
        },
        "keys": keys,
        "screen": {
            "node": "i518_{v}_ScreenLCD",
            "material": "M_i518_{v}_Screen",
            "pixels": [240, 320],
            "uvFlipY": uv_flip_y,
        },
        "anchors": {
            "usb": "i518_{v}_Anchor_USB",
            "jack": "i518_{v}_Anchor_Jack",
            "speaker": "i518_{v}_Anchor_Speaker",
            "earpiece": "i518_{v}_Anchor_Earpiece",
            "camera": "i518_{v}_Anchor_Camera",
        },
        "textures": textures_meta,
    }


def write_attribution_and_licenses(out_dir: Path, version: str, source_commit: str) -> None:
    """复制许可全文并生成符合仓库分层许可与字体要求的 ATTRIBUTION.md。"""
    shutil.copy2(REPO_ROOT / "LICENSE", out_dir / "LICENSE")
    lic_dst = out_dir / "LICENSES"
    lic_dst.mkdir(parents=True, exist_ok=True)
    for txt in sorted((REPO_ROOT / "LICENSES").glob("*.txt")):
        shutil.copy2(txt, lic_dst / txt.name)

    previews_dst = out_dir / "previews"
    previews_dst.mkdir(parents=True, exist_ok=True)
    for img in sorted((REPO_ROOT / "docs" / "assets").glob("*.png")):
        shutil.copy2(img, previews_dst / img.name)

    attribution = f"""# BBK i518 Web Asset Bundle Attribution

- **Asset Version**: `{version}`
- **Upstream Repository**: https://github.com/rainafter-labs/bbk-cappuccino-blender
- **Source Commit**: `{source_commit}`
- **Author / Maintainer**: IceTeacher

## Layered Licensing

1. **3D Model & Baked Textures (`i518.glb`, `previews/`)**
   - Copyright (C) 2026 IceTeacher
   - Dual-licensed under **`CC-BY-SA-4.0 OR GPL-2.0-or-later`**
   - Full texts: `LICENSES/CC-BY-SA-4.0.txt`, `LICENSES/GPL-2.0-or-later.txt`

2. **Fonts Used to Render the Textures**
   - **Liberation Sans** (v2.1.5): Copyright (c) 2010 Google Corporation / Copyright (c) 2012 Red Hat, Inc. — `OFL-1.1`
   - **Noto Sans SC Bold** (v2.002): Copyright (c) 2014-2020 Adobe — `OFL-1.1`
   - The OFL applies to the font software. The rendered artwork follows the asset licenses above.

3. **Third-party rights**
   - The dual license covers the author's original contributions. It grants no trademark rights or rights to third-party logos reproduced on the device.
   - BBK, SRS, WOW HD, and related product marks belong to their respective owners. This package is an independent visual reconstruction of a discontinued feature phone and carries no affiliation or endorsement.
"""
    (out_dir / "ATTRIBUTION.md").write_text(attribution, encoding="utf-8")


def package_zip_and_checksums(out_dir: Path, zip_path: Path) -> Path:
    """打包确定性 release zip 并生成 SHA256SUMS。"""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in out_dir.rglob("*") if p.is_file())
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in files:
            arcname = file_path.relative_to(out_dir).as_posix()
            zi = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, file_path.read_bytes())

    digest = compute_sha256(zip_path)
    sums_path = zip_path.parent / "SHA256SUMS"
    sums_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")
    print(f"[B5] Packaged {zip_path} ({zip_path.stat().st_size} bytes), sha256={digest}")
    return sums_path


def export_glb(glb_path: Path) -> None:
    """仅选中两个变体集合并导出原始未压缩 GLB。"""
    bpy.ops.object.select_all(action="DESELECT")
    for variant in VARIANTS:
        for ob in bpy.data.collections[f"BBK_i518_{variant}"].objects:
            ob.hide_viewport = False
            ob.hide_render = False
            ob.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
        export_meshopt_compression_enable=False,
    )
    print(f"[B5] Exported {glb_path} ({glb_path.stat().st_size} bytes)")


def main() -> None:
    args = parse_args()
    out_dir = resolve_path(args.out)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    zip_path = (
        resolve_path(args.zip_out)
        if args.zip_out
        else out_dir.parent / f"bbk-i518-web-{args.version}.zip"
    )

    source_commit = get_git_commit()
    blend_sha256 = compute_sha256(BLEND_FILE)

    cleanup_studio_and_zero_roots()

    for variant in VARIANTS:
        split_numeric_keys_and_recenter_buttons(variant)
        create_variant_anchors(variant)

    with tempfile.TemporaryDirectory(prefix="bbk_i518_bake_") as tmp_str:
        tmp_dir = Path(tmp_str)
        for variant in VARIANTS:
            rebuild_variant_materials(variant, args, tmp_dir)

        glb_path = out_dir / "i518.glb"
        export_glb(glb_path)

    uv_flip_y, textures_meta = inspect_glb_metadata(out_dir / "i518.glb")
    manifest = build_manifest(
        args.version, source_commit, blend_sha256, uv_flip_y, textures_meta
    )
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_attribution_and_licenses(out_dir, args.version, source_commit)

    if not args.skip_zip:
        package_zip_and_checksums(out_dir, zip_path)

    print("Web asset export completed successfully.")


if __name__ == "__main__":
    main()
