# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""品牌标志统一按归一化轮廓绘制。"""

import math
import os

import cairo

from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png


def draw_bbk_logo(ctx: cairo.Context, cx: float, cy: float, width: float, height: float, color: tuple) -> None:
    """Draw the iconic italicized split-stem BBK logo centered at (cx, cy)."""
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
    """Generate front BBK faceplate graphic matching details/1.jpg (8.38 x 1.80 mm at Z=48.58 mm)."""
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


def _draw_srs_vortex_emblem(ctx: cairo.Context, cx: float, cy: float, r_mm: float, ppm: float) -> None:
    """Draw the authentic SRS Labs orbital vortex emblem: tilted solid oval core +
    two opposing tapered crescent wave swooshes tilted +32 deg matching details/2.jpg."""
    ctx.save()
    ctx.translate(cx, cy)
    R = r_mm * ppm

    ctx.scale(1.12, 0.86)
    ctx.rotate(math.radians(32.0))

    # 1. Central tilted solid oval core
    ctx.save()
    ctx.scale(0.30 * R, 0.40 * R)
    ctx.arc(0.0, 0.0, 1.0, 0.0, 2.0 * math.pi)
    ctx.fill()
    ctx.restore()

    # 2. Upper-right tapered crescent wave
    ctx.new_path()
    ctx.move_to(-0.74 * R, -0.60 * R)
    ctx.curve_to(-0.18 * R, -1.12 * R, 0.92 * R, -0.98 * R, 0.96 * R, 0.06 * R)
    ctx.curve_to(0.94 * R, 0.40 * R, 0.78 * R, 0.64 * R, 0.54 * R, 0.80 * R)
    ctx.curve_to(0.75 * R, 0.42 * R, 0.74 * R, -0.08 * R, 0.48 * R, -0.48 * R)
    ctx.curve_to(0.16 * R, -0.84 * R, -0.36 * R, -0.84 * R, -0.74 * R, -0.60 * R)
    ctx.close_path()
    ctx.fill()

    # 3. Opposing lower-left tapered crescent wave (180-deg symmetric partner)
    ctx.save()
    ctx.rotate(math.pi)
    ctx.new_path()
    ctx.move_to(-0.74 * R, -0.60 * R)
    ctx.curve_to(-0.18 * R, -1.12 * R, 0.92 * R, -0.98 * R, 0.96 * R, 0.06 * R)
    ctx.curve_to(0.94 * R, 0.40 * R, 0.78 * R, 0.64 * R, 0.54 * R, 0.80 * R)
    ctx.curve_to(0.75 * R, 0.42 * R, 0.74 * R, -0.08 * R, 0.48 * R, -0.48 * R)
    ctx.curve_to(0.16 * R, -0.84 * R, -0.36 * R, -0.84 * R, -0.74 * R, -0.60 * R)
    ctx.close_path()
    ctx.fill()
    ctx.restore()

    ctx.restore()
