# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""键位排版以整块键盘的 UV 区域为基准。"""

import math
import os

import cairo

from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png
from i518.textures.glyphs import draw_stroke_symbol, draw_tech_digit


def generate_keypad_textures() -> None:
    """Generate high-DPI keypad texture covering 37.20 x 21.90 mm (60 px/mm = 2232x1314 px)."""
    KP_W_MM = 37.20
    KP_H_MM = 21.90
    ppm = 60.0
    W, H = round(KP_W_MM * ppm), round(KP_H_MM * ppm)  # 2232 x 1314

    # Exact column and row centers (in mm from top-left of 37.20 x 21.90 mm keypad box)
    # Z span [4.70 .. 26.60] -> y_mm = 26.60 - Z_mid
    col_x = [6.165, 18.600, 31.035]
    row_y = [2.70, 8.21, 13.70, 19.21]

    layout = [
        [("1", "", "stroke"), ("2", "ABC", "stroke"), ("3", "DEF", "stroke")],
        [("4", "GHI", "stroke"), ("5", "JKL", "stroke"), ("6", "MNO", "")],
        [("7", "PQRS", ""), ("8", "TUV", ""), ("9", "WXYZ", "")],
        [("*", "", "plus"), ("0", "", "grid4"), ("#", "", "pen_vib")],
    ]

    for variant, ink in [
        ("White", (0.42, 0.22, 0.12, 0.99)),   # Deepened caramel copper-bronze matching details/8.jpg
        ("Black", (0.86, 0.88, 0.90, 0.99)),
    ]:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.set_source_rgba(*ink)

        for r_idx, row in enumerate(layout):
            for c_idx, (num, letters, extra) in enumerate(row):
                kx = col_x[c_idx] * ppm
                ky = row_y[r_idx] * ppm

                if num == "1":
                    dx_off = -2.35 * ppm
                    digit_w = 1.62 * ppm
                elif num in ("*", "#"):
                    dx_off = -2.75 * ppm
                    digit_w = 2.70 * ppm
                else:
                    dx_off = -3.12 * ppm
                    digit_w = 3.65 * ppm

                digit_h = 2.22 * ppm
                draw_tech_digit(ctx, num, kx + dx_off, ky, digit_w, digit_h, stroke_w=0.35 * ppm)

                if letters:
                    ctx.save()
                    lx = kx + (-0.18 * ppm if len(letters) >= 4 else 0.10 * ppm)
                    ly = ky + 0.80 * ppm
                    ctx.translate(lx, ly)
                    ctx.transform(cairo.Matrix(1.0, 0.0, -0.14, 1.0, 0.0, 0.0))
                    ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                    ctx.set_font_size(1.36 * ppm)
                    ctx.move_to(0.0, 0.0)
                    ctx.show_text(letters)
                    ctx.restore()

                if extra == "stroke":
                    sx = kx + (1.05 * ppm if num == "1" else 4.15 * ppm)
                    draw_stroke_symbol(ctx, num, sx, ky + 0.12 * ppm, 1.42 * ppm)
                elif extra == "plus":
                    px = kx + 1.05 * ppm
                    py = ky + 0.05 * ppm
                    arm = 0.68 * ppm
                    ctx.save()
                    ctx.set_line_width(0.22 * ppm)
                    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    ctx.move_to(px - arm, py)
                    ctx.line_to(px + arm, py)
                    ctx.move_to(px, py - arm)
                    ctx.line_to(px, py + arm)
                    ctx.stroke()
                    ctx.restore()
                elif extra == "grid4":
                    gx = kx + 1.35 * ppm
                    gy = ky - 0.82 * ppm
                    sq = 0.68 * ppm
                    sp = 0.98 * ppm
                    ctx.save()
                    ctx.set_line_width(0.19 * ppm)
                    for ix in range(2):
                        for iy in range(2):
                            ctx.rectangle(gx + ix * sp, gy + iy * sp, sq, sq)
                    ctx.stroke()
                    ctx.restore()
                elif extra == "pen_vib":
                    nx = kx + 0.55 * ppm
                    ny = ky + 0.02 * ppm
                    ctx.save()
                    ctx.set_line_width(0.18 * ppm)
                    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    # Fountain pen nib contour + slit + hole + base band
                    ctx.new_path()
                    ctx.move_to(nx, ny - 0.98 * ppm)
                    ctx.line_to(nx + 0.50 * ppm, ny - 0.06 * ppm)
                    ctx.line_to(nx + 0.50 * ppm, ny + 0.88 * ppm)
                    ctx.line_to(nx - 0.50 * ppm, ny + 0.88 * ppm)
                    ctx.line_to(nx - 0.50 * ppm, ny - 0.06 * ppm)
                    ctx.close_path()
                    ctx.stroke()
                    ctx.move_to(nx - 0.48 * ppm, ny + 0.52 * ppm)
                    ctx.line_to(nx + 0.48 * ppm, ny + 0.52 * ppm)
                    ctx.move_to(nx, ny - 0.98 * ppm)
                    ctx.line_to(nx, ny - 0.24 * ppm)
                    ctx.stroke()
                    ctx.arc(nx, ny - 0.10 * ppm, 0.16 * ppm, 0, 2 * math.pi)
                    ctx.stroke()

                    # Twin wavy vibrate lines
                    for vx in (kx + 2.35 * ppm, kx + 3.05 * ppm):
                        ctx.new_path()
                        ctx.move_to(vx, ky - 0.88 * ppm)
                        for s_i in range(4):
                            y0 = ky - 0.88 * ppm + s_i * 0.44 * ppm
                            dx = 0.22 * ppm if s_i % 2 == 0 else -0.22 * ppm
                            ctx.curve_to(vx + dx, y0 + 0.14 * ppm, vx + dx, y0 + 0.30 * ppm, vx, y0 + 0.44 * ppm)
                        ctx.stroke()
                    ctx.restore()

        _surface_to_png(surf, os.path.join(TEX_DIR, f"T_i518_Keypad_{variant}.png"))
