# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""移除摄影棚并为按键、镜头及接口设置交互锚点。"""

from collections import deque

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from i518.dimensions import (
    CAM_COVER_GLASS_Y,
    CAM_CX,
    CAM_CZ,
    DPAD_CX,
    DPAD_CZ,
    EAR_CX,
    EAR_CZ,
    JACK_X,
    JACK_Y,
    MM,
    SOFT_CZ,
    SOFT_X,
    SPK_CX,
    SPK_CZ,
    USB_X,
    USB_Y,
    Y_FRONT,
    Z_SHELL_BOT,
)
from i518.export.settings import KEY_IDS, VARIANTS
from i518.geometry.profiles import back_surface_y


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
            Vector((DPAD_CX, -6.65 * MM, DPAD_CZ)),
        ),
        (
            [f"{prefix}_DpadOK_Base", f"{prefix}_DpadOK_CrystalCap"],
            Vector((DPAD_CX, -6.68 * MM, DPAD_CZ)),
        ),
        (
            [f"{prefix}_SoftkeyL_Base", f"{prefix}_SoftkeyL_CrystalCap"],
            Vector((-SOFT_X, -6.70 * MM, SOFT_CZ)),
        ),
        (
            [f"{prefix}_SoftkeyR_Base", f"{prefix}_SoftkeyR_CrystalCap"],
            Vector((+SOFT_X, -6.70 * MM, SOFT_CZ)),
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
            Vector((USB_X, USB_Y, Z_SHELL_BOT)),
            Vector((0.0, 0.0, -1.0)),
            Vector((0.0, -1.0, 0.0)),
        ),
        (
            "jack",
            f"{prefix}_Anchor_Jack",
            Vector((JACK_X, JACK_Y, 0.18 * MM)),
            Vector((0.0, 0.0, -1.0)),
            Vector((0.0, -1.0, 0.0)),
        ),
        (
            "speaker",
            f"{prefix}_Anchor_Speaker",
            Vector(
                (
                    SPK_CX,
                    back_surface_y(SPK_CX, SPK_CZ),
                    SPK_CZ,
                )
            ),
            Vector((0.0, 1.0, 0.0)),
            Vector((0.0, 0.0, 1.0)),
        ),
        (
            "earpiece",
            f"{prefix}_Anchor_Earpiece",
            Vector((EAR_CX, Y_FRONT, EAR_CZ)),
            Vector((0.0, -1.0, 0.0)),
            Vector((0.0, 0.0, 1.0)),
        ),
        (
            "camera",
            f"{prefix}_Anchor_Camera",
            Vector(
                (
                    CAM_CX,
                    CAM_COVER_GLASS_Y,
                    CAM_CZ,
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
