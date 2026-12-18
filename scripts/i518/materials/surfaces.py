# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""塑料、金属、丝印和网孔材质节点。"""

import os

import bpy

from i518.paths import TEX_DIR


def _load_image(filename: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _make_pbr_mat(name: str, base_color, metallic: float = 0.0, roughness: float = 0.2,
                  coat: float = 0.0, coat_rough: float = 0.05, transmission: float = 0.0,
                  ior: float = 1.5, noise_rough: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    bsdf.inputs["Transmission Weight"].default_value = transmission

    if noise_rough > 0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 280.0
        noise.inputs["Detail"].default_value = 4.0
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.35
        ramp.inputs["From Max"].default_value = 0.65
        ramp.inputs["To Min"].default_value = max(0.02, roughness - noise_rough)
        ramp.inputs["To Max"].default_value = min(0.95, roughness + noise_rough)
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def _make_graphic_overlay_mat(name: str, base_color, tex_file: str, metallic: float = 0.0,
                              roughness: float = 0.14, coat: float = 0.9, coat_rough: float = 0.04,
                              ink_roughness: float = 0.24) -> bpy.types.Material:
    """Layer crisp RGBA decal graphics cleanly onto a physical base plastic material."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image(tex_file, "sRGB")
    tex.extension = "CLIP"

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (*base_color, 1.0)
    nt.links.new(tex.outputs["Alpha"], mix_col.inputs[0])
    nt.links.new(tex.outputs["Color"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mix_r = nt.nodes.new("ShaderNodeMix")
    mix_r.data_type = "FLOAT"
    mix_r.inputs[2].default_value = roughness
    mix_r.inputs[3].default_value = ink_roughness
    nt.links.new(tex.outputs["Alpha"], mix_r.inputs[0])
    nt.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])
    return mat


def _make_optical_acrylic_mat(name: str, ior: float = 1.49, roughness: float = 0.015) -> bpy.types.Material:
    """Crisp thin optical acrylic sheet: front Fresnel reflection + transparent transmission;
    backfacing/shadow/diffuse rays bypass 100% transparent to eliminate internal TIR blackening."""
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.992, 0.992, 0.994, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    mix_fresnel = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Fac"], mix_fresnel.inputs["Fac"])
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

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bypass_all.outputs["Value"], mix_shadow.inputs["Fac"])
    nt.links.new(mix_fresnel.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])
    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_crystal_keycap_mat(name: str, is_black: bool) -> bpy.types.Material:
    """Two-layer PMMA crystal keycap shader: front surface refracts cleanly (72% Refraction + 28% Transparent)
    with bright Fresnel bevel highlights; Backfacing/Shadow/Diffuse rays bypass 100% Transparent to
    prevent internal TIR ringing and keep printed substrate crisp on both White & Black."""
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.50

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.996, 0.996, 0.998, 1.0)

    refract = nt.nodes.new("ShaderNodeBsdfRefraction")
    refract.inputs["Color"].default_value = (0.996, 0.996, 0.998, 1.0)
    refract.inputs["Roughness"].default_value = 0.012
    refract.inputs["IOR"].default_value = 1.49

    mix_interior = nt.nodes.new("ShaderNodeMixShader")
    mix_interior.inputs["Fac"].default_value = 0.72
    nt.links.new(transp.outputs["BSDF"], mix_interior.inputs[1])
    nt.links.new(refract.outputs["BSDF"], mix_interior.inputs[2])

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.012

    ramp_f = nt.nodes.new("ShaderNodeMapRange")
    ramp_f.inputs["From Min"].default_value = 0.0
    ramp_f.inputs["From Max"].default_value = 1.0
    ramp_f.inputs["To Min"].default_value = 0.035 if is_black else 0.040
    ramp_f.inputs["To Max"].default_value = 0.72 if is_black else 0.88
    nt.links.new(fresnel.outputs["Fac"], ramp_f.inputs["Value"])

    mix_coat = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp_f.outputs["Result"], mix_coat.inputs["Fac"])
    nt.links.new(mix_interior.outputs["Shader"], mix_coat.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_coat.inputs[2])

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
    nt.links.new(mix_coat.outputs["Shader"], mix_bypass.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_bypass.inputs[2])
    nt.links.new(mix_bypass.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_perforated_mesh_mat(name: str, is_black: bool) -> bpy.types.Material:
    """Deep matte-black micro-woven acoustic dust filter cloth with subtle organic micro-fiber fuzz."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    # Fine micro-woven acoustic mesh pores
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.inputs["Scale"].default_value = 5200.0
    vor.inputs["Randomness"].default_value = 0.24
    nt.links.new(comb.outputs["Vector"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[1].position = 0.46
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])

    # Subtle micro-fiber / felt dust-cover fuzz modulating the woven fibers while keeping pores deep black
    fuzz = nt.nodes.new("ShaderNodeTexNoise")
    fuzz.inputs["Scale"].default_value = 4400.0
    fuzz.inputs["Detail"].default_value = 9.0
    fuzz.inputs["Roughness"].default_value = 0.82
    nt.links.new(tc.outputs["Object"], fuzz.inputs["Vector"])

    fuzz_range = nt.nodes.new("ShaderNodeMapRange")
    fuzz_range.inputs["From Min"].default_value = 0.22
    fuzz_range.inputs["From Max"].default_value = 0.78
    fuzz_range.inputs["To Min"].default_value = 0.50
    fuzz_range.inputs["To Max"].default_value = 1.00
    nt.links.new(fuzz.outputs["Fac"], fuzz_range.inputs["Value"])

    mul_height = nt.nodes.new("ShaderNodeMath")
    mul_height.operation = "MULTIPLY"
    mul_height.use_clamp = True
    nt.links.new(ramp.outputs["Color"], mul_height.inputs[0])
    nt.links.new(fuzz_range.outputs["Result"], mul_height.inputs[1])

    # Both White and Black phones use a jet-black / deep charcoal non-metallic acoustic dust filter cloth
    fiber_col = (0.025, 0.025, 0.027, 1.0) if not is_black else (0.022, 0.022, 0.024, 1.0)
    pore_col = (0.0004, 0.0004, 0.0005, 1.0)

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value = pore_col
    mix_c.inputs[7].default_value = fiber_col
    nt.links.new(mul_height.outputs["Value"], mix_c.inputs[0])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.00018
    nt.links.new(mul_height.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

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
    return mat
