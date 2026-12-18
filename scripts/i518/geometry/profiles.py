# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""共享的平面轮廓和背壳高度函数，保持纯数学计算以便独立测试。"""

import math

from i518.dimensions import HALF_W, MM, R_CORNER, Y_BACK_BASE, Z_SHELL_BOT, H, W


def rounded_rect_2d(cx: float, cz: float, w: float, h: float, r: float, segs: int = 10) -> list:
    """Return CCW 2D (x, z) points for a rounded rectangle centered at (cx, cz), deduplicated."""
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


def custom_corner_rect_2d(x0: float, x1: float, z0: float, z1: float,
                          r_tl: float, r_tr: float, r_bl: float, r_br: float) -> list:
    """Return CCW rounded rectangle outline with independent corner radii."""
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
    return [(cx + r * math.cos(2 * math.pi * i / segs), cz + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]


def pill_2d(cx: float, cz: float, length: float, width: float, angle: float = 0.0, segs: int = 12) -> list:
    """Return clean CCW capsule/pill points without degenerate pole edges."""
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
    """Trapezoidal Micro-USB profile in XY: wider back (+Y), tapered front (-Y)."""
    hw_back = w * 0.5
    hw_front = w * 0.37
    hy = h * 0.5
    return [
        (cx - hw_back, cy + hy),
        (cx - hw_back, cy + hy * 0.15),
        (cx - hw_front, cy - hy),
        (cx + hw_front, cy - hy),
        (cx + hw_back, cy + hy * 0.15),
        (cx + hw_back, cy + hy),
    ]


def signed_dist_rounded_rect(x: float, z: float, cx: float, cz: float, w: float, h: float, r: float) -> float:
    """Positive inside the rounded rect, 0 on boundary."""
    qx = abs(x - cx) - (w * 0.5 - r)
    qz = abs(z - cz) - (h * 0.5 - r)
    outside = math.hypot(max(qx, 0.0), max(qz, 0.0))
    inside = min(max(qx, qz), 0.0)
    return r - (outside + inside)


def back_surface_y(x: float, z: float) -> float:
    """Smooth pebble back cover profile rising from Y_BACK_BASE (+0.30mm) to Y_BACK_CREST (+6.80mm)."""
    body_h = H - Z_SHELL_BOT
    body_cz = Z_SHELL_BOT + body_h * 0.5
    d = signed_dist_rounded_rect(x, z, 0.0, body_cz, W, body_h, R_CORNER)
    d = max(0.0, d)
    r_sh = 6.8 * MM
    if d < r_sh:
        t = d / r_sh
        rise = (6.08 * MM) * math.sqrt(max(0.0, 1.0 - (1.0 - t) ** 2.0))
    else:
        rise = 6.08 * MM
    nx = x / HALF_W
    nz = (z - body_cz) / (body_h * 0.5)
    crown = (0.42 * MM) * max(0.0, 1.0 - nx * nx * 0.85) * max(0.0, 1.0 - nz * nz * 0.75)
    return Y_BACK_BASE + rise + crown
