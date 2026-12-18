# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""镜片光学参数由建模与实时导出共用。"""

import bpy

from i518.materials.surfaces import _load_image


def _make_optical_glass_mat(
    name: str,
    *,
    ior: float = 1.52,
    roughness: float = 0.010,
    refl_color=(0.94, 0.97, 1.0),
    transp_color=(0.985, 0.990, 0.996),
    min_refl: float = 0.04,
    max_refl: float = 0.92,
) -> bpy.types.Material:
    """Thin-film / AR-coated optical camera glass with Fresnel reflection and shadow/diffuse/backfacing bypass.

    Bypassing shadow, diffuse, and backfacing rays keeps multi-element lens stacks crystal clear in Cycles
    without internal TIR blackening while preserving crisp coated specular reflections on every optical surface.
    """
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    ramp.inputs["To Min"].default_value = min_refl
    ramp.inputs["To Max"].default_value = max_refl
    nt.links.new(fresnel.outputs["Fac"], ramp.inputs["Value"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*transp_color, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*refl_color, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    mix_fresnel = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Result"], mix_fresnel.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fresnel.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fresnel.inputs[2])

    bypass_sd = nt.nodes.new("ShaderNodeMath")
    bypass_sd.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass_sd.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], bypass_sd.inputs[1])

    bypass_all = nt.nodes.new("ShaderNodeMath")
    bypass_all.operation = "MAXIMUM"
    nt.links.new(bypass_sd.outputs["Value"], bypass_all.inputs[0])
    nt.links.new(geom.outputs["Backfacing"], bypass_all.inputs[1])

    mix_bypass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bypass_all.outputs["Value"], mix_bypass.inputs["Fac"])
    nt.links.new(mix_fresnel.outputs["Shader"], mix_bypass.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_bypass.inputs[2])
    nt.links.new(mix_bypass.outputs["Shader"], out.inputs["Surface"])
    return mat


# Cycles 和 glTF 共用折射率、粗糙度和透射色。保留原有前镜片材质名。
LENS_OPTICS = {
    "LensGlass": (1.56, 0.042, (0.92, 0.93, 0.96), (0.46, 0.45, 0.55)),
    "MiddleLensGlass": (1.60, 0.058, (0.83, 0.84, 0.89), (0.30, 0.34, 0.46)),
    "RearLensGlass": (1.54, 0.075, (0.70, 0.72, 0.76), (0.27, 0.24, 0.37)),
}


def _make_cam_cover_glass_mat(name: str) -> bpy.types.Material:
    """Full-aperture outer protective mineral cover glass with sharp studio reflection."""
    return _make_optical_glass_mat(
        name,
        ior=1.52,
        roughness=0.008,
        refl_color=(0.25, 0.26, 0.28),
        transp_color=(0.990, 0.993, 0.996),
        min_refl=0.008,
        max_refl=0.58,
    )


def _make_screen_mat(name: str, is_lit: bool) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if is_lit:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _load_image("T_i518_Screen_Clock.png", "sRGB")
        tex.extension = "CLIP"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.05
        bsdf.inputs["Roughness"].default_value = 0.18
        bsdf.inputs["Coat Weight"].default_value = 0.25
    else:
        bsdf.inputs["Base Color"].default_value = (0.032, 0.035, 0.042, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
        bsdf.inputs["Coat Weight"].default_value = 0.30
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    return mat
