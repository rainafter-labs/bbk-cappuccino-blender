# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""中框预留接口缺口，正面保持连续的装饰边。"""

from i518.dimensions import (
    JACK_OD,
    JACK_X,
    JACK_Y,
    MM,
    R_CORNER,
    USB_H,
    USB_W,
    USB_X,
    USB_Y,
    Y_MID_BACK,
    Y_MID_FRONT,
    Z_SHELL_BOT,
    H,
    W,
)
from i518.geometry.mesh import apply_boolean_ops, create_mesh_obj, finish_mesh
from i518.geometry.profiles import circle_2d, micro_usb_2d, rounded_rect_2d
from i518.geometry.solids import make_prism_z_bm, make_ring_y_bm


def build_frame(prefix, col, mats):
    body_h = H - Z_SHELL_BOT
    body_cz = Z_SHELL_BOT + body_h * 0.5
    # 金属中框与前后壳之间保留装配缝。
    mid_outer = rounded_rect_2d(0.0, body_cz, W, body_h, R_CORNER, 12)
    mid_inner = rounded_rect_2d(0.0, body_cz, 44.2 * MM, body_h - 2.8 * MM, 2.10 * MM, 12)
    bm_mid = make_ring_y_bm(
        mid_outer, mid_inner, Y_MID_FRONT, Y_MID_BACK, bevel_front=0.10 * MM, bevel_back=0.10 * MM, segs=2
    )
    ob_mid = create_mesh_obj(
        f"{prefix}_MidFrameBand", bm_mid, col, mat=mats["mid_band"], sharp_deg=35.0, weighted_normal=False
    )
    # 插座与耳机孔跨过接缝，切割体略宽于套筒，保留靠近正面的连续金属边。
    mid_cuts = [
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_m_jack",
                make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_OD * 0.5 + 0.03 * MM, 44), -0.5 * MM, 2.50 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_m_usb",
                make_prism_z_bm(
                    micro_usb_2d(USB_X, USB_Y, USB_W + 0.06 * MM, USB_H + 0.06 * MM), -0.5 * MM, 2.50 * MM
                ),
                col,
                weighted_normal=False,
            ),
        ),
    ]
    apply_boolean_ops(ob_mid, mid_cuts, solver="EXACT")
    finish_mesh(ob_mid, sharp_deg=35.0, weighted_normal=True)
    return ob_mid
