# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""烘焙接缝遮蔽，排除透光与活动部件。"""

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from PIL import Image

from i518.dimensions import MM
from i518.export.maps import _save_and_load_image
from i518.export.settings import AO_EXCLUDED_SUFFIXES, configure_cycles_bake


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
