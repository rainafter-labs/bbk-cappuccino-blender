# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""将离线材质转换为 glTF 支持的材质。"""

import argparse
from pathlib import Path

import bpy

from i518.dimensions import MM
from i518.export.ao import (
    _bake_crevice_ao_atlas,
    _is_ao_target_object,
    _setup_ao_uv_atlas,
)
from i518.export.maps import (
    _assign_physical_box_uv,
    _bake_acoustic_mesh_maps,
    _bake_graphic_overlay_textures,
    _bake_tileable_noise_roughness,
    _ensure_gltf_output_group,
)
from i518.export.settings import NO_AO_MATERIAL_SUFFIXES
from i518.materials.optics import LENS_OPTICS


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
        if (
            mat
            and not mat.name.endswith("_AcousticMesh")
            and any(n.type == "TEX_NOISE" for n in mat.node_tree.nodes)
        ):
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
            graphic_baked[mat.name] = _bake_graphic_overlay_textures(variant, mat, tmp_dir, args.ao_size)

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

        elif slot in LENS_OPTICS:
            ior, roughness, transmission, _ = LENS_OPTICS[slot]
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
