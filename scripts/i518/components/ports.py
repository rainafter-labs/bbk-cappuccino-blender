# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""底板、接口导入口与插座内壁。"""

import math

import bmesh

from i518.components.back import make_back_shell_master_bm, make_ubay_volume_bm
from i518.dimensions import (
    JACK_ID,
    JACK_OD,
    JACK_X,
    JACK_Y,
    LAN_H,
    LAN_W,
    LAN_X,
    LAN_Y,
    MIC_D,
    MIC_X,
    MIC_Y,
    MM,
    UBAY_HW_INNER,
    UBAY_R_INNER,
    UBAY_Y_BACK_INNER,
    USB_H,
    USB_W,
    USB_X,
    USB_Y,
    Y_BACK_BASE,
    Z_SHELL_BOT,
)
from i518.geometry.mesh import apply_boolean_ops, create_mesh_obj, finish_mesh
from i518.geometry.profiles import bottom_surface_z, circle_2d, micro_usb_2d, pill_2d, rounded_rect_2d
from i518.geometry.solids import make_prism_z_bm


def build_bottom_ports(prefix: str, col, mats: dict) -> list:
    """沿背壳原有曲面开孔，在孔内装配同色导入口和深色插座。"""
    objs = []

    # 底板与背壳使用相同采样密度。只缩小切割轮廓，避免接缝处出现高度差。
    ob_plate = create_mesh_obj(
        f"{prefix}_BottomPortPlate",
        make_back_shell_master_bm(),
        col,
        mat=mats["body"],
        sharp_deg=45.0,
        weighted_normal=False,
    )
    ubay_inner = create_mesh_obj(
        "_tmp_ubay_inner",
        make_ubay_volume_bm(
            UBAY_HW_INNER, Y_BACK_BASE - 0.50 * MM, UBAY_Y_BACK_INNER, UBAY_R_INNER, -1.0 * MM, 3.60 * MM
        ),
        col,
        weighted_normal=False,
    )
    apply_boolean_ops(ob_plate, [("INTERSECT", ubay_inner)], solver="EXACT")
    # 耳机孔的白色平面与中框底边齐平，只有后半圈需要补足背壳收弧处的厚度。
    seat = create_mesh_obj("_tmp_jack_seat", _jack_seat(), col, weighted_normal=False)
    apply_boolean_ops(ob_plate, [("UNION", seat)], solver="EXACT")


    cut_ops = [
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_mic",
                make_prism_z_bm(circle_2d(MIC_X, MIC_Y, MIC_D * 0.5, 24), -0.8 * MM, 3.5 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_usb",
                make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W, USB_H), -0.8 * MM, 3.5 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_jack",
                make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_OD * 0.5, 44), -0.8 * MM, 3.5 * MM),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_lan",
                make_prism_z_bm(pill_2d(LAN_X, LAN_Y, LAN_W, LAN_H, 0.0, 8), -0.8 * MM, 3.5 * MM),
                col,
                weighted_normal=False,
            ),
        ),
    ]
    apply_boolean_ops(ob_plate, cut_ops, solver="EXACT")
    finish_mesh(ob_plate, sharp_deg=45.0, weighted_normal=True)
    objs.append(ob_plate)

    # 封底略伸入套筒内壁，避免斜视时透光。
    for name, contour, depth in (
        ("MicCavity", circle_2d(MIC_X, MIC_Y, MIC_D / 2, 24), 1.45),
        ("LanCavity", pill_2d(LAN_X, LAN_Y, LAN_W, LAN_H, 0, 8), 1.53),
        ("USBCavity", _usb_contour(0.29), 2.05),
        ("JackCavity", circle_2d(JACK_X, JACK_Y, JACK_ID / 2 + 0.04 * MM, 44), 2.20),
    ):
        bm = make_prism_z_bm(contour, depth * MM, 2.38 * MM)
        objs.append(create_mesh_obj(f"{prefix}_{name}", bm, col, mat=mats["cavity_black"]))

    # 孔口跨越中框和弧形背壳。塑料外缘略埋进切口，内缘向下包住插座。
    for name, contour, width, surface in (
        ("MicroUSB", _usb_contour, 0.17, bottom_surface_z),
        ("AudioJack", _jack_contour, 0.37, _jack_plane),
    ):
        lip = _sleeve(
            contour,
            surface,
            [
                (-0.04, 0.04),
                (0.02, 0.06),
                (width * 0.75, 0.15),
                (width, 0.24),
                (width, 0.44),
                (-0.04, 0.44),
            ],
        )
        objs.append(create_mesh_obj(f"{prefix}_{name}_Lip", lip, col, mat=mats["body"]))

    usb = _sleeve(
        _usb_contour,
        bottom_surface_z,
        [(0.14, 0.40), (0.19, 0.36), (0.26, 0.36), (0.32, 0.40), (0.34, 0.46)],
        end_depth=2.32,
    )
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Shell", usb, col, mat=mats["dark_gunmetal"]))
    tongue = rounded_rect_2d(USB_X, USB_Y + 0.19 * MM, 4.83 * MM, 0.59 * MM, 0.13 * MM, 4)
    tongue_mesh = make_prism_z_bm(tongue, 0.94 * MM, 2.14 * MM, bevel_bot=0.075 * MM)
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Tongue", tongue_mesh, col, mat=mats["cavity_black"]))

    wall = (JACK_OD - JACK_ID) / (2 * MM)
    jack = _sleeve(
        _jack_contour,
        _jack_plane,
        [(0.34, 0.42), (0.40, 0.36), (0.51, 0.36), (0.59, 0.40), (wall, 0.58)],
        end_depth=2.32,
    )
    objs.append(create_mesh_obj(f"{prefix}_AudioJack_Ring", jack, col, mat=mats["dark_gloss"]))
    return objs


def _usb_contour(inset):
    return micro_usb_2d(USB_X, USB_Y, USB_W - 2 * inset * MM, USB_H - 2 * inset * MM)


def _jack_contour(inset):
    return circle_2d(JACK_X, JACK_Y, JACK_OD / 2 - inset * MM, 44)


def _jack_plane(x, y):
    return Z_SHELL_BOT


def _jack_seat():
    """保留孔口外侧的窄平面，向背壳方向以圆角收边，前缘截在中框接缝内。"""
    bm = bmesh.new()
    rings = []
    # 各截面由距孔口的径向距离和相对底面的高度组成，单位毫米。
    for offset, height in (
        (0.16, 0.00),
        (0.31, 0.02),
        (0.44, 0.09),
        (0.54, 0.22),
        (0.60, 0.42),
        (0.66, 0.78),
        (0.75, 1.26),
        (0.91, 1.86),
        (0.96, 2.55),
    ):
        radius = JACK_OD / 2 + offset * MM
        start = math.asin((Y_BACK_BASE + 0.05 * MM - JACK_Y) / radius)
        ring = []
        for i in range(41):
            angle = start + (math.pi - 2 * start) * i / 40
            x = JACK_X + radius * math.cos(angle)
            y = JACK_Y + radius * math.sin(angle)
            ring.append(bm.verts.new((x, y, Z_SHELL_BOT + height * MM)))
        rings.append(ring)
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _sleeve(contour, surface, profile, end_depth=None):
    """截面以毫米表示径向内缩量和相对壳面的深度。插座尾端收在同一平面。"""
    bm = bmesh.new()
    rings = []
    for inset, depth in profile:
        rings.append([bm.verts.new((x, y, surface(x, y) + depth * MM)) for x, y in contour(inset)])
    if end_depth is not None:
        for inset in (profile[-1][0], profile[0][0]):
            rings.append([bm.verts.new((x, y, end_depth * MM)) for x, y in contour(inset)])
    for outer, inner in zip(rings, rings[1:] + rings[:1]):
        for i in range(len(outer)):
            bm.faces.new((outer[i - 1], outer[i], inner[i], inner[i - 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
