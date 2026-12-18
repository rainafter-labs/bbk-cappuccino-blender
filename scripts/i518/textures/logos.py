# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""品牌标志统一按归一化轮廓绘制。"""

import math
import os

import cairo

from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png


def draw_bbk_logo(ctx: cairo.Context, cx: float, cy: float, width: float, height: float, color: tuple) -> None:
    """以给定中心绘制 BBK 分离式字标。"""
    ctx.save()
    ctx.translate(cx, cy)
    slant = 0.28
    ctx.transform(cairo.Matrix(1.0, 0.0, -slant, 1.0, 0.0, 0.0))

    r, g, b, a = color
    ctx.set_source_rgba(r, g, b, a)

    h0 = height
    w0 = width - slant * h0 * 0.5
    x_start = -w0 * 0.5
    y_top = -h0 * 0.5
    y_bot = h0 * 0.5

    gap_l = w0 * 0.055
    lw = (w0 - 2 * gap_l) / 3.0

    def draw_B(bx0: float) -> None:
        stem_w = lw * 0.30
        split = lw * 0.085
        rx0 = bx0 + stem_w + split
        rw = lw - stem_w - split
        mid_gap = h0 * 0.12
        lobe_h = (h0 - mid_gap) * 0.5
        rad = min(rw * 0.55, lobe_h * 0.48)

        ctx.rectangle(bx0, y_top, stem_w, h0)
        ctx.fill()

        for ly0 in (y_top, y_bot - lobe_h):
            ly1 = ly0 + lobe_h
            rx1 = rx0 + rw
            ctx.new_path()
            ctx.move_to(rx0, ly0)
            ctx.line_to(rx1 - rad, ly0)
            ctx.arc(rx1 - rad, ly0 + rad, rad, -math.pi / 2, 0)
            ctx.line_to(rx1, ly1 - rad)
            ctx.arc(rx1 - rad, ly1 - rad, rad, 0, math.pi / 2)
            ctx.line_to(rx0, ly1)
            ctx.close_path()
            ctx.fill()

    def draw_K(kx0: float) -> None:
        stem_w = lw * 0.30
        split = lw * 0.085
        rx0 = kx0 + stem_w + split
        rx1 = kx0 + lw
        mid_gap = h0 * 0.10
        arm_w = lw * 0.34

        ctx.rectangle(kx0, y_top, stem_w, h0)
        ctx.fill()

        ctx.new_path()
        ctx.move_to(rx0, -mid_gap * 0.5)
        ctx.line_to(rx0 + arm_w * 0.85, -mid_gap * 0.5)
        ctx.line_to(rx1, y_top)
        ctx.line_to(rx1 - arm_w, y_top)
        ctx.close_path()
        ctx.fill()

        ctx.new_path()
        ctx.move_to(rx0, mid_gap * 0.5)
        ctx.line_to(rx0 + arm_w, mid_gap * 0.5)
        ctx.line_to(rx1, y_bot)
        ctx.line_to(rx1 - arm_w, y_bot)
        ctx.close_path()
        ctx.fill()

    draw_B(x_start)
    draw_B(x_start + lw + gap_l)
    draw_K(x_start + 2 * (lw + gap_l))
    ctx.restore()


def generate_front_logo() -> None:
    """前面板字标以细节图 1 的屏幕下沿为定位参考。"""
    W, H = 1024, 2048
    px_per_mm_x = W / 47.0
    px_per_mm_y = H / 113.0
    cx = W * 0.5
    cy = (113.0 - 48.58) * px_per_mm_y
    lw = 8.38 * px_per_mm_x
    lh = 1.80 * px_per_mm_y

    for variant, color in [
        ("White", (0.48, 0.48, 0.50, 0.98)),
        ("Black", (0.50, 0.52, 0.55, 0.96)),
    ]:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        draw_bbk_logo(ctx, cx, cy, lw, lh, color)
        _surface_to_png(surf, os.path.join(TEX_DIR, f"T_i518_FrontLogo_{variant}.png"))


def draw_srs(ctx):
    """照细节图 2 描出无衬线的 srs 与双弧，局部坐标单位为毫米。"""
    ctx.save()
    ctx.set_line_width(0.208)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    for dx in (0, 1.80):
        ctx.move_to(dx + 0.87, 0.11)
        ctx.line_to(dx + 0.40, 0.11)
        ctx.curve_to(dx + 0.02, 0.11, dx + 0.02, 0.59, dx + 0.40, 0.59)
        ctx.line_to(dx + 0.56, 0.59)
        ctx.curve_to(dx + 0.98, 0.59, dx + 0.96, 1.11, dx + 0.56, 1.11)
        ctx.line_to(dx + 0.05, 1.11)
    ctx.move_to(1.23, 1.20)
    ctx.line_to(1.23, 0.48)
    ctx.curve_to(1.23, 0.18, 1.45, 0.10, 1.76, 0.10)
    ctx.stroke()

    # 两条轨迹只在尖端交叠，中心圆不跟随外部椭圆缩放。
    ctx.translate(3.95, 0.54)
    ctx.arc(0, 0, 0.39, 0, math.tau)
    ctx.fill()
    ctx.rotate(math.radians(-29))
    for _ in range(2):
        ctx.move_to(-0.59, -0.49)
        ctx.curve_to(0.16, -0.94, 1.11, -0.53, 1.06, 0.04)
        ctx.curve_to(1.03, 0.48, 0.39, 0.71, -0.21, 0.64)
        ctx.curve_to(0.92, 0.56, 0.91, -0.79, -0.59, -0.49)
        ctx.fill()
        ctx.rotate(math.pi)
    ctx.restore()
