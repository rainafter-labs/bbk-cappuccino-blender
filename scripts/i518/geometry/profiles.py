# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""共享的平面轮廓和背壳高度函数，保持纯数学计算以便独立测试。"""

import math

from i518.dimensions import (
    BACK_CROWN,
    END_ROLL,
    HALF_W,
    MM,
    R_CORNER,
    SIDE_ROLL,
    Y_BACK_BASE,
    Y_BACK_CREST,
    Z_SHELL_BOT,
    H,
)


def rounded_rect_2d(cx: float, cz: float, w: float, h: float, r: float, segs: int = 10) -> list:
    """返回逆时针排列的圆角矩形轮廓，连接处不重复采样。"""
    hw, hh = w * 0.5, h * 0.5
    r = min(r, hw, hh)
    pts = []
    corners = [
        (cx + hw - r, cz + hh - r, 0.0, math.pi * 0.5),
        (cx - hw + r, cz + hh - r, math.pi * 0.5, math.pi),
        (cx - hw + r, cz - hh + r, math.pi, math.pi * 1.5),
        (cx + hw - r, cz - hh + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for ox, oz, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            px, pz = ox + r * math.cos(a), oz + r * math.sin(a)
            if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
                pts.append((px, pz))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    return pts


def custom_corner_rect_2d(
    x0: float, x1: float, z0: float, z1: float, r_tl: float, r_tr: float, r_bl: float, r_br: float
) -> list:
    """为内外圆角不同的按键分别指定四角半径。"""
    pts = []
    specs = [
        (x1 - r_tr, z1 - r_tr, r_tr, 0.0, math.pi * 0.5),
        (x0 + r_tl, z1 - r_tl, r_tl, math.pi * 0.5, math.pi),
        (x0 + r_bl, z0 + r_bl, r_bl, math.pi, math.pi * 1.5),
        (x1 - r_br, z0 + r_br, r_br, math.pi * 1.5, math.pi * 2.0),
    ]
    for ox, oz, rad, a0, a1 in specs:
        nseg = 8 if rad > 0.6 * MM else 3
        for k in range(nseg + 1):
            a = a0 + (a1 - a0) * (k / nseg)
            px, pz = ox + rad * math.cos(a), oz + rad * math.sin(a)
            if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
                pts.append((px, pz))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    return pts


def circle_2d(cx: float, cz: float, r: float, segs: int = 48) -> list:
    return [
        (cx + r * math.cos(2 * math.pi * i / segs), cz + r * math.sin(2 * math.pi * i / segs))
        for i in range(segs)
    ]


def pill_2d(cx: float, cz: float, length: float, width: float, angle: float = 0.0, segs: int = 12) -> list:
    """沿两段半圆生成长圆孔，连接处避免产生零长度边。"""
    r = width * 0.5
    dx_flat = max(0.0, length * 0.5 - r)
    pts = []
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        px, pz = dx_flat + r * math.cos(a), r * math.sin(a)
        if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
            pts.append((px, pz))
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        px, pz = -dx_flat + r * math.cos(a), r * math.sin(a)
        if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
            pts.append((px, pz))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    ca, sa = math.cos(angle), math.sin(angle)
    return [(cx + x * ca - z * sa, cz + x * sa + z * ca) for x, z in pts]


def micro_usb_2d(cx: float, cy: float, w: float, h: float) -> list:
    """插座背侧为圆角，朝向中框的两角以斜边收窄。切槽和套筒共用此轮廓。"""
    a, b = w / 2, h / 2
    corners = [(-a, b), (-a, -0.16 * b), (-0.69 * a, -b), (0.69 * a, -b), (a, -0.16 * b), (a, b)]
    # 相邻轮廓的每个圆角取相同点数，套筒倒角才能对应连接，避免扭曲。
    points = []

    def tangent(x, y, other, trim):
        dx, dy = other[0] - x, other[1] - y
        scale = trim / math.hypot(dx, dy)
        return scale * dx, scale * dy

    for i, (x, y) in enumerate(corners):
        trim = h * (0.365 if i in (0, 5) else 0.125)
        px, py = tangent(x, y, corners[i - 1], trim)
        nx, ny = tangent(x, y, corners[(i + 1) % len(corners)], trim)
        for j in range(6):
            t = j / 5
            points.append((cx + x + (1 - t) ** 2 * px + t * t * nx, cy + y + (1 - t) ** 2 * py + t * t * ny))
    return points


def bottom_surface_z(x: float, y: float) -> float:
    """在底板范围反求背壳弧面的高度，中框一侧沿用平直底面。"""
    if y <= Y_BACK_BASE:
        return Z_SHELL_BOT
    low, high = Z_SHELL_BOT, Z_SHELL_BOT + END_ROLL
    for _ in range(16):
        mid = (low + high) / 2
        if back_surface_y(x, mid) < y:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def _corner_depth(side: float, end: float) -> float:
    """从中框圆弧过渡到背壳内侧的平滑等高线，避免等距圆弧在圆心缩成尖点。"""
    gap = abs(side - end)
    width = 1.5 * R_CORNER
    if gap >= width:
        return min(side, end)

    # 沿角平分线方向求与中框轮廓的交点，保持外缘与中框的圆角半径一致。
    mid = (side + end) / 2
    outer = min(side, end)
    if gap < R_CORNER:
        outer = mid - R_CORNER + math.sqrt(2 * R_CORNER**2 - gap**2) / 2
    # 偶四次多项式在过渡区两端与直边的值、斜率、二阶导数一致。
    q = gap / width
    inner = mid - width * (3 + 6 * q**2 - q**4) / 16
    t = min(1, max(0, outer / (0.5 * R_CORNER)))
    return outer + (inner - outer) * t**2 * (3 - 2 * t)


def back_surface_y(x: float, z: float) -> float:
    """背盖高度。侧边与端部使用不同收弧宽度，四角连续混合。"""
    half_h = (H - Z_SHELL_BOT) / 2
    dz = abs(z - Z_SHELL_BOT - half_h)
    side, end = HALF_W - abs(x), half_h - dz
    depth = _corner_depth(side, end)
    blend = min(1, max(0, 0.5 + (side - end) / (3 * R_CORNER)))
    span = SIDE_ROLL + (END_ROLL - SIDE_ROLL) * blend**2 * (3 - 2 * blend)
    t = min(1, max(0, depth / span))
    # 椭圆截面在中框处接近竖直，进入背盖中央时切线变平。
    rise = math.sqrt(t * (2 - t))
    crown = BACK_CROWN * (1 - (x / HALF_W) ** 2) * (1 - (dz / half_h) ** 2)
    return Y_BACK_BASE + (Y_BACK_CREST - Y_BACK_BASE - BACK_CROWN + crown) * rise
