# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""将两款机型的颜色与纹理绑定到相同的材质槽。"""

from i518.materials.optics import (
    LENS_OPTICS,
    _make_cam_cover_glass_mat,
    _make_optical_glass_mat,
    _make_screen_mat,
)
from i518.materials.surfaces import (
    _make_crystal_keycap_mat,
    _make_graphic_overlay_mat,
    _make_optical_acrylic_mat,
    _make_pbr_mat,
    _make_perforated_mesh_mat,
)


def create_colorway_materials(variant: str) -> dict:
    is_black = variant == "Black"
    p = "M_i518_" + variant + "_"

    if not is_black:
        # 白色款在象牙白外壳上使用偏暖的铜色饰边。
        body_col = (0.68, 0.665, 0.63)
        recess_col = (0.28, 0.27, 0.25)
        key_col = (0.72, 0.705, 0.67)
        mats = {
            "body": _make_pbr_mat(
                p + "Body", body_col, roughness=0.12, coat=0.95, coat_rough=0.035, noise_rough=0.02
            ),
            "body_recess": _make_pbr_mat(
                p + "BodyRecess", recess_col, roughness=0.45, coat=0.15, coat_rough=0.18
            ),
            "keycap": _make_pbr_mat(p + "Keycap", key_col, roughness=0.16, coat=0.35, coat_rough=0.06),
            "trim_rim": _make_pbr_mat(
                p + "TrimRim", (0.76, 0.63, 0.54), metallic=0.96, roughness=0.13, noise_rough=0.01
            ),
            "mid_band": _make_pbr_mat(
                p + "MidBand", (0.64, 0.34, 0.19), metallic=0.96, roughness=0.11, noise_rough=0.01
            ),
            "accent": _make_pbr_mat(p + "Accent", (0.68, 0.38, 0.22), metallic=0.88, roughness=0.18),
            "cam_bezel": _make_pbr_mat(p + "CamBezel", (0.32, 0.21, 0.12), metallic=0.93, roughness=0.32),
            "front_face": _make_graphic_overlay_mat(
                p + "FrontLogo", body_col, "T_i518_FrontLogo_White.png", roughness=0.16, coat=0.25
            ),
            "back_shell": _make_graphic_overlay_mat(
                p + "BackGraphic",
                body_col,
                "T_i518_BackGraphic_White.png",
                roughness=0.12,
                coat=0.95,
                coat_rough=0.035,
            ),
            "keypad": _make_graphic_overlay_mat(
                p + "Keypad", key_col, "T_i518_Keypad_White.png", roughness=0.18, coat=0.20, coat_rough=0.08
            ),
            "soft_l": _make_graphic_overlay_mat(
                p + "SoftL", key_col, "T_i518_SoftkeyL_White.png", roughness=0.18, coat=0.20, coat_rough=0.08
            ),
            "soft_r": _make_graphic_overlay_mat(
                p + "SoftR", key_col, "T_i518_SoftkeyR_White.png", roughness=0.18, coat=0.20, coat_rough=0.08
            ),
            "dpad_ok": _make_graphic_overlay_mat(
                p + "DpadOK", key_col, "T_i518_DpadOK_White.png", roughness=0.18, coat=0.20, coat_rough=0.08
            ),
            "screen": _make_screen_mat(p + "Screen", is_lit=True),
        }
    else:
        body_col = (0.008, 0.0085, 0.010)
        recess_col = (0.004, 0.004, 0.005)
        key_col = (0.010, 0.0105, 0.012)
        orange_col = (0.94, 0.33, 0.018)
        mats = {
            "body": _make_pbr_mat(
                p + "Body", body_col, roughness=0.12, coat=1.0, coat_rough=0.035, noise_rough=0.02
            ),
            "body_recess": _make_pbr_mat(p + "BodyRecess", recess_col, roughness=0.30, coat=0.3),
            "keycap": _make_pbr_mat(p + "Keycap", key_col, roughness=0.15, coat=0.35, coat_rough=0.06),
            "trim_rim": _make_pbr_mat(
                p + "TrimRim", (0.48, 0.23, 0.08), metallic=0.88, roughness=0.22, noise_rough=0.02
            ),
            "mid_band": _make_pbr_mat(
                p + "MidBand", orange_col, metallic=0.0, roughness=0.20, coat=0.22, coat_rough=0.08
            ),
            "accent": _make_pbr_mat(
                p + "Accent", orange_col, metallic=0.0, roughness=0.17, coat=0.35, coat_rough=0.06
            ),
            "cam_bezel": _make_pbr_mat(p + "CamBezel", (0.36, 0.37, 0.39), metallic=0.93, roughness=0.30),
            "front_face": _make_graphic_overlay_mat(
                p + "FrontLogo", body_col, "T_i518_FrontLogo_Black.png", roughness=0.14, coat=0.5
            ),
            "back_shell": _make_graphic_overlay_mat(
                p + "BackGraphic",
                body_col,
                "T_i518_BackGraphic_Black.png",
                roughness=0.12,
                coat=1.0,
                coat_rough=0.035,
            ),
            "keypad": _make_graphic_overlay_mat(
                p + "Keypad", key_col, "T_i518_Keypad_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08
            ),
            "soft_l": _make_graphic_overlay_mat(
                p + "SoftL", key_col, "T_i518_SoftkeyL_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08
            ),
            "soft_r": _make_graphic_overlay_mat(
                p + "SoftR", key_col, "T_i518_SoftkeyR_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08
            ),
            "dpad_ok": _make_graphic_overlay_mat(
                p + "DpadOK", key_col, "T_i518_DpadOK_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08
            ),
            "screen": _make_screen_mat(p + "Screen", is_lit=False),
        }

    dark_gloss_col = (0.007, 0.007, 0.008) if not is_black else (0.006, 0.006, 0.007)
    mats.update(
        {
            "front_glass": _make_optical_acrylic_mat(p + "FrontGlass", ior=1.49, roughness=0.015),
            "screen_bezel": _make_pbr_mat(
                p + "ScreenBezel", (0.010, 0.010, 0.012), metallic=0.0, roughness=0.80
            ),
            "crystal_cap": _make_crystal_keycap_mat(p + "CrystalKeycap", is_black),
            "cam_cover_glass": _make_cam_cover_glass_mat(p + "CamCoverGlass"),
            "cam_deck": _make_pbr_mat(p + "CamDeck", (0.003, 0.003, 0.004), roughness=0.48, ior=1.19),
            "cam_trim": _make_pbr_mat(p + "CamTrim", (0.026, 0.026, 0.030), metallic=0.42, roughness=0.36),
            "ir_filter": _make_pbr_mat(
                p + "CamIRFilter", (0.005, 0.004, 0.008), roughness=0.24, transmission=0.18
            ),
            "acoustic_mesh": _make_perforated_mesh_mat(p + "AcousticMesh", is_black),
            "dark_gunmetal": _make_pbr_mat(
                p + "DarkGunmetal", (0.07, 0.075, 0.085), metallic=0.90, roughness=0.18
            ),
            "dark_gloss": _make_pbr_mat(p + "DarkGloss", dark_gloss_col, roughness=0.10, coat=0.9),
            "dark_matte": _make_pbr_mat(p + "DarkMatte", (0.025, 0.025, 0.028), roughness=0.55),
            "cavity_black": _make_pbr_mat(p + "CavityBlack", (0.004, 0.004, 0.005), roughness=0.85),
            "mesh_dark": _make_pbr_mat(p + "MeshDark", (0.035, 0.035, 0.038), metallic=0.4, roughness=0.65),
            "sensor": _make_pbr_mat(p + "Sensor", (0.004, 0.004, 0.006), metallic=0.12, roughness=0.48),
        }
    )
    for slot, (ior, roughness, transmission, reflection) in LENS_OPTICS.items():
        mats[slot] = _make_optical_glass_mat(
            p + slot,
            ior=ior,
            roughness=roughness,
            transp_color=transmission,
            refl_color=reflection,
            min_refl=0.012,
            max_refl=0.68,
        )
    return mats
