# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""前壳与盖板共用开孔轮廓，屏幕与听筒保留独立深度。"""

from i518.dimensions import (
    DPAD_CX,
    DPAD_CZ,
    DPAD_WELL_D_B,
    DPAD_WELL_D_W,
    EAR_CX,
    EAR_CZ,
    EAR_H,
    EAR_W,
    HALF_W,
    KP_CX,
    KP_CZ,
    KP_R,
    KP_WELL_H,
    KP_WELL_W,
    MM,
    R_CORNER,
    SCR_CX,
    SCR_CZ,
    SCR_LCD_H,
    SCR_LCD_W,
    SCR_WIN_H,
    SCR_WIN_W,
    SOFT_CZ,
    SOFT_WELL_H,
    SOFT_WELL_W,
    SOFT_X,
    Y_FRONT,
    Y_GLASS_BACK,
    Y_LCD_FRONT,
    Y_RIM_BACK,
    Y_SHELL_BACK,
    Y_SHELL_FRONT,
    Z_SHELL_BOT,
    H,
    W,
)
from i518.geometry.mesh import (
    apply_boolean_ops,
    create_mesh_obj,
    finish_mesh,
    project_planar_uv,
)
from i518.geometry.profiles import (
    circle_2d,
    custom_corner_rect_2d,
    pill_2d,
    rounded_rect_2d,
)
from i518.geometry.solids import make_prism_y_bm, make_ring_y_bm


def build_front(prefix, col, mats, is_black):
    objs = []
    body_h = H - Z_SHELL_BOT
    body_cz = Z_SHELL_BOT + body_h * 0.5
    dpad_well_d = DPAD_WELL_D_B if is_black else DPAD_WELL_D_W

    # 前饰边与壳体共用轮廓中心，底边随底板起点调整。
    rim_outer = rounded_rect_2d(0.0, body_cz, W, body_h, R_CORNER, 12)
    rim_inner = rounded_rect_2d(0.0, body_cz, 45.65 * MM, body_h - 1.35 * MM, 2.75 * MM, 12)
    bm_rim = make_ring_y_bm(rim_outer, rim_inner, Y_FRONT, Y_RIM_BACK, bevel_front=0.18 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_FrontTrimRim", bm_rim, col, mat=mats["trim_rim"], sharp_deg=35.0))

    # 整片亚克力盖板与饰边之间留出装配间隙。
    gl_pts = rounded_rect_2d(0.0, body_cz, 45.55 * MM, body_h - 1.45 * MM, 2.70 * MM, 12)
    bm_gl = make_prism_y_bm(gl_pts, Y_FRONT, Y_GLASS_BACK, bevel_front=0.08 * MM, segs=2)
    ob_gl = create_mesh_obj(
        f"{prefix}_FrontGlass", bm_gl, col, mat=mats["front_glass"], sharp_deg=35.0, weighted_normal=False
    )
    soft_l_well = custom_corner_rect_2d(
        -SOFT_X - SOFT_WELL_W * 0.5,
        -SOFT_X + SOFT_WELL_W * 0.5,
        SOFT_CZ - SOFT_WELL_H * 0.5,
        SOFT_CZ + SOFT_WELL_H * 0.5,
        2.10 * MM,
        0.62 * MM,
        2.10 * MM,
        0.62 * MM,
    )
    soft_r_well = custom_corner_rect_2d(
        +SOFT_X - SOFT_WELL_W * 0.5,
        +SOFT_X + SOFT_WELL_W * 0.5,
        SOFT_CZ - SOFT_WELL_H * 0.5,
        SOFT_CZ + SOFT_WELL_H * 0.5,
        0.62 * MM,
        2.10 * MM,
        0.62 * MM,
        2.10 * MM,
    )
    glass_cuts = [
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_g_ear",
                make_prism_y_bm(
                    pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.62 * MM, EAR_H + 0.62 * MM, 0.0, 10),
                    Y_FRONT - 0.5 * MM,
                    Y_GLASS_BACK + 0.5 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_g_dpad",
                make_prism_y_bm(
                    circle_2d(DPAD_CX, DPAD_CZ, dpad_well_d * 0.5, 56),
                    Y_FRONT - 0.5 * MM,
                    Y_GLASS_BACK + 0.5 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_g_softL",
                make_prism_y_bm(soft_l_well, Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_g_softR",
                make_prism_y_bm(soft_r_well, Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_g_kp",
                make_prism_y_bm(
                    rounded_rect_2d(KP_CX, KP_CZ, KP_WELL_W, KP_WELL_H, KP_R, 10),
                    Y_FRONT - 0.5 * MM,
                    Y_GLASS_BACK + 0.5 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
    ]
    apply_boolean_ops(ob_gl, glass_cuts, solver="EXACT")
    finish_mesh(ob_gl, sharp_deg=35.0, weighted_normal=True)
    ob_gl.visible_shadow = False
    objs.append(ob_gl)

    # 前壳与盖板厚度不同，分别切孔以保留按键孔内壁。
    bm_sh = make_prism_y_bm(
        rounded_rect_2d(0.0, body_cz, W, body_h, R_CORNER, 12),
        Y_SHELL_FRONT,
        Y_SHELL_BACK,
        bevel_front=0.10 * MM,
        bevel_back=0.10 * MM,
        segs=2,
    )
    ob_sh = create_mesh_obj(
        f"{prefix}_FrontShell", bm_sh, col, mat=mats["front_face"], sharp_deg=35.0, weighted_normal=False
    )
    shell_cuts = [
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_s_scr",
                make_prism_y_bm(
                    rounded_rect_2d(SCR_CX, SCR_CZ, SCR_WIN_W, SCR_WIN_H, 0.25 * MM, 4),
                    Y_SHELL_FRONT - 0.5 * MM,
                    -5.15 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_s_ear",
                make_prism_y_bm(
                    pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.64 * MM, EAR_H + 0.64 * MM, 0.0, 10),
                    Y_SHELL_FRONT - 0.5 * MM,
                    -5.20 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_s_dpad",
                make_prism_y_bm(
                    circle_2d(DPAD_CX, DPAD_CZ, dpad_well_d * 0.5, 56), Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_s_softL",
                make_prism_y_bm(soft_l_well, Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_s_softR",
                make_prism_y_bm(soft_r_well, Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_s_kp",
                make_prism_y_bm(
                    rounded_rect_2d(KP_CX, KP_CZ, KP_WELL_W, KP_WELL_H, KP_R, 10),
                    Y_SHELL_FRONT - 0.5 * MM,
                    -5.55 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
    ]
    apply_boolean_ops(ob_sh, shell_cuts, solver="EXACT")
    finish_mesh(ob_sh, sharp_deg=35.0, weighted_normal=True)
    project_planar_uv(ob_sh, "-Y", -HALF_W, HALF_W, 0.0, H, flip_x=False)
    objs.append(ob_sh)

    # 显示区与听筒均位于表面盖板下方。
    # 非全贴合屏幕的盖板与 LCD 之间有空气层，斜视时靠黑色内壁遮住壳体内部。
    bezel_outer = rounded_rect_2d(SCR_CX, SCR_CZ, SCR_WIN_W - 0.02 * MM, SCR_WIN_H - 0.02 * MM, 0.22 * MM, 4)
    bezel_inner = rounded_rect_2d(SCR_CX, SCR_CZ, SCR_LCD_W, SCR_LCD_H, 0.08 * MM, 4)
    bm_bezel = make_ring_y_bm(bezel_outer, bezel_inner, -6.36 * MM, -5.18 * MM)
    ob_bezel = create_mesh_obj(
        f"{prefix}_ScreenInnerBezel", bm_bezel, col, mat=mats["screen_bezel"], sharp_deg=35.0
    )
    ob_bezel.visible_shadow = False
    objs.append(ob_bezel)

    # 液晶面略宽于开窗，防止斜视时出现漏光边缘。
    bm_scr = make_prism_y_bm(
        rounded_rect_2d(SCR_CX, SCR_CZ, SCR_LCD_W + 0.16 * MM, SCR_LCD_H + 0.16 * MM, 0.05 * MM, 3),
        Y_LCD_FRONT,
        -5.20 * MM,
    )
    ob_scr = create_mesh_obj(f"{prefix}_ScreenLCD", bm_scr, col, mat=mats["screen"], sharp_deg=35.0)
    project_planar_uv(
        ob_scr,
        "-Y",
        SCR_CX - SCR_LCD_W * 0.5,
        SCR_CX + SCR_LCD_W * 0.5,
        SCR_CZ - SCR_LCD_H * 0.5,
        SCR_CZ + SCR_LCD_H * 0.5,
        flip_x=False,
    )
    objs.append(ob_scr)

    # 听筒网面后移，保留护圈的侧壁厚度。
    ear_o = pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.58 * MM, EAR_H + 0.58 * MM, 0.0, 10)
    ear_i = pill_2d(EAR_CX, EAR_CZ, EAR_W, EAR_H, 0.0, 10)
    bm_ear_rim = make_ring_y_bm(ear_o, ear_i, -6.48 * MM, -5.92 * MM, bevel_front=0.14 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_EarpieceCollar", bm_ear_rim, col, mat=mats["body"], sharp_deg=35.0))
    bm_ear = make_prism_y_bm(
        pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.44 * MM, EAR_H + 0.44 * MM, 0.0, 10), -5.88 * MM, -5.42 * MM
    )
    objs.append(create_mesh_obj(f"{prefix}_EarpieceMesh", bm_ear, col, mat=mats["mesh_dark"], sharp_deg=35.0))

    return objs
