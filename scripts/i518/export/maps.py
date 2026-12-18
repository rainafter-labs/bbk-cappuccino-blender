# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""烘焙表面噪声、丝印与声学网孔。"""

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from io_scene_gltf2.blender.com.material_helpers import (
    create_settings_group,
    get_gltf_node_name,
)
from PIL import Image

from i518.export.settings import configure_cycles_bake
from i518.paths import REPO_ROOT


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
