# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""底板、耳机孔拱起与接口内壁。"""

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
)
from i518.geometry.mesh import apply_boolean_ops, create_mesh_obj, finish_mesh
from i518.geometry.profiles import circle_2d, micro_usb_2d, pill_2d, rounded_rect_2d
from i518.geometry.solids import make_prism_z_bm


def build_bottom_ports(prefix: str, col, mats: dict) -> list:
    """从背壳分出底板，再并入耳机孔的拱起，最后贯穿开孔。"""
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

    # 拱起只出现在耳机口周围，保留其余底板的平整部分。
    ob_boss = create_mesh_obj("_tmp_jack_boss", make_jack_boss_bm(), col, weighted_normal=False)
    apply_boolean_ops(ob_plate, [("UNION", ob_boss)], solver="EXACT")

    # 先合并拱起再切孔，否则插座内壁会残留封口面。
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

    # 插座卷边绕至内壁，形成随观察角度而变化的窄亮边。
    usb = _sleeve(
        _usb_contour,
        [
            (0.03, 2.32),
            (0.03, 0.27),
            (0.07, 0.19),
            (0.14, 0.16),
            (0.24, 0.16),
            (0.30, 0.22),
            (0.34, 0.32),
            (0.34, 2.32),
        ],
    )
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Shell", usb, col, mat=mats["dark_gunmetal"]))
    tongue = rounded_rect_2d(USB_X, USB_Y + 0.19 * MM, 4.83 * MM, 0.59 * MM, 0.13 * MM, 4)
    tongue_mesh = make_prism_z_bm(tongue, 0.94 * MM, 2.14 * MM, bevel_bot=0.075 * MM)
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Tongue", tongue_mesh, col, mat=mats["cavity_black"]))

    wall = (JACK_OD - JACK_ID) / (2 * MM)
    jack = _sleeve(
        _jack_contour,
        [
            (0.025, 2.32),
            (0.025, 0.22),
            (0.07, 0.13),
            (0.16, 0.085),
            (0.33, 0.085),
            (0.44, 0.12),
            (wall, 0.46),
            (wall, 2.32),
        ],
    )
    objs.append(create_mesh_obj(f"{prefix}_AudioJack_Ring", jack, col, mat=mats["dark_gloss"]))
    return objs


def _usb_contour(inset):
    return micro_usb_2d(USB_X, USB_Y, USB_W - 2 * inset * MM, USB_H - 2 * inset * MM)


def _jack_contour(inset):
    return circle_2d(JACK_X, JACK_Y, JACK_OD / 2 - inset * MM, 44)


def _sleeve(contour, profile):
    """沿截面连接外壁、端面和内壁。每项为向内偏移和距机底深度，单位毫米。"""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z * MM)) for x, y in contour(inset)] for inset, z in profile]
    for outer, inner in zip(rings, rings[1:] + rings[:1]):
        for i in range(len(outer)):
            bm.faces.new((outer[i - 1], outer[i], inner[i], inner[i - 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _clipped_circle_xy(cx: float, cy: float, r: float, y_clip: float, segs: int = 44) -> list:
    """截平耳机孔拱起的前缘，保持每层轮廓点数相同。"""
    sin_a = max(-0.98, min(0.98, (y_clip - cy) / r))
    a0 = math.asin(sin_a)
    a1 = math.pi - a0
    pts = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / segs)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    x_left, y_left = pts[-1]
    x_right, y_right = pts[0]
    for m in (1, 2, 3):
        t = m / 4.0
        pts.append((x_left + (x_right - x_left) * t, y_left + (y_right - y_left) * t))
    return pts


def make_jack_boss_bm() -> bmesh.types.BMesh:
    """靠近底板时逐渐展宽，朝中框一侧截平，参见白色机型第 8 张照片。"""
    y_clip = Y_BACK_BASE + 0.005 * MM
    boss_profile = [
        (0.00 * MM, 2.63 * MM),
        (0.02 * MM, 2.78 * MM),
        (0.07 * MM, 2.93 * MM),
        (0.14 * MM, 3.06 * MM),
        (0.21 * MM, 3.24 * MM),
        (0.26 * MM, 3.46 * MM),
        (0.34 * MM, 3.62 * MM),
        (0.55 * MM, 3.68 * MM),
        (0.88 * MM, 3.56 * MM),
        (1.32 * MM, 3.18 * MM),
        (1.76 * MM, 2.84 * MM),
    ]
    bm = bmesh.new()
    loops = []
    for zz, rad in boss_profile:
        pts_xy = _clipped_circle_xy(JACK_X, JACK_Y, rad, y_clip, segs=44)
        loops.append([bm.verts.new((px, py, zz)) for px, py in pts_xy])

    n = len(loops[0])
    for r_i in range(len(loops) - 1):
        l0, l1 = loops[r_i], loops[r_i + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([l0[i], l0[j], l1[j], l1[i]])
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
