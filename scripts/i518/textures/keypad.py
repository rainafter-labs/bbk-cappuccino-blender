# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""按键帽坐标排版，局部坐标原点为每颗键的中心，向下为正。"""

import math
from pathlib import Path

import cairo

from i518.dimensions import KEY_COLUMNS, KEY_ROWS, KP_CZ, KP_H, KP_W, MM
from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png
from i518.textures.glyphs import draw_digit, draw_letters

# 每组小字单独确定左右边界，给 2～5 上的输入法笔画留白。
LEGENDS = {
    "2": ("ABC", 0.00, 2.94),
    "3": ("DEF", 0.09, 2.96),
    "4": ("GHI", 0.00, 2.22),
    "5": ("JKL", 0.02, 2.75),
    "6": ("MNO", 0.04, 3.39),
    "7": ("PQRS", -0.42, 3.99),
    "8": ("TUV", 0.00, 3.04),
    "9": ("WXYZ", -0.10, 4.29),
}
INK = {"White": (0.43, 0.248, 0.15), "Black": (0.89, 0.90, 0.92)}


def draw_input_stroke(ctx, key):
    """沿墨迹外廓画横、竖、撇、点、折，保留起收笔的顿挫和撇尖。"""
    if key == "1":
        ctx.move_to(0.86, 0.01)
        ctx.curve_to(1.05, 0.10, 1.53, 0.06, 1.93, 0.02)
        ctx.line_to(2.10, -0.03)
        ctx.curve_to(2.21, 0.00, 2.34, 0.12, 2.23, 0.17)
        ctx.curve_to(1.95, 0.15, 1.32, 0.17, 1.03, 0.23)
        ctx.curve_to(0.95, 0.23, 0.87, 0.11, 0.86, 0.01)
    elif key == "2":
        ctx.move_to(3.72, -0.43)
        ctx.curve_to(3.80, -0.46, 3.97, -0.39, 4.00, -0.31)
        ctx.curve_to(3.95, -0.14, 4.02, 0.34, 4.03, 0.57)
        ctx.curve_to(4.04, 0.72, 4.00, 0.82, 3.96, 0.86)
        ctx.curve_to(3.87, 0.79, 3.85, 0.68, 3.86, 0.56)
        ctx.line_to(3.81, -0.21)
        ctx.curve_to(3.80, -0.31, 3.77, -0.37, 3.72, -0.43)
    elif key == "3":
        ctx.move_to(4.30, -0.39)
        ctx.curve_to(4.41, -0.36, 4.55, -0.23, 4.52, -0.13)
        ctx.line_to(4.43, -0.02)
        ctx.curve_to(4.24, 0.33, 3.93, 0.55, 3.63, 0.63)
        ctx.curve_to(3.98, 0.38, 4.36, -0.09, 4.30, -0.39)
    elif key == "4":
        ctx.move_to(2.99, -0.32)
        ctx.curve_to(3.33, -0.22, 3.80, 0.03, 3.79, 0.34)
        ctx.curve_to(3.78, 0.54, 3.62, 0.53, 3.54, 0.38)
        ctx.curve_to(3.40, 0.09, 3.20, -0.10, 2.99, -0.32)
    elif key == "5":
        ctx.move_to(3.21, -0.26)
        ctx.curve_to(3.35, -0.18, 3.87, -0.26, 4.18, -0.30)
        ctx.line_to(4.33, -0.38)
        ctx.curve_to(4.44, -0.35, 4.63, -0.17, 4.62, -0.10)
        ctx.curve_to(4.50, -0.03, 4.37, 0.16, 4.21, 0.32)
        ctx.line_to(4.31, -0.14)
        ctx.curve_to(4.05, -0.14, 3.61, -0.07, 3.38, -0.02)
        ctx.curve_to(3.30, -0.02, 3.22, -0.16, 3.21, -0.26)
    ctx.close_path()
    ctx.fill()


def draw_mark(ctx, key):
    if key in "12345":
        draw_input_stroke(ctx, key)
        return

    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if key == "*":
        ctx.set_line_width(0.20)
        ctx.move_to(0.54, 0.03)
        ctx.line_to(1.64, 0.03)
        ctx.move_to(1.09, -0.54)
        ctx.line_to(1.09, 0.60)
    elif key == "0":
        ctx.set_line_width(0.132)
        # 左上方框较大，同排底边对齐，同列中心对齐。
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for cx, bottom, side in (
            (1.09, -0.07, 0.70),
            (1.99, -0.07, 0.51),
            (1.09, 0.74, 0.51),
            (1.99, 0.74, 0.51),
        ):
            ctx.rectangle(cx - side / 2, bottom - side, side, side)
    elif key == "#":
        ctx.set_line_width(0.108)
        ctx.move_to(0.34, -0.93)
        for point in ((0.72, -0.14), (0.62, 0.32), (0.06, 0.32), (-0.04, -0.14)):
            ctx.line_to(*point)
        ctx.close_path()
        ctx.rectangle(0, 0.32, 0.68, 0.43)
        ctx.move_to(0.34, -0.88)
        ctx.line_to(0.34, -0.19)
        ctx.new_sub_path()
        ctx.arc(0.34, -0.08, 0.11, 0, math.tau)
        ctx.stroke()
        ctx.set_line_width(0.15)
        for x in (1.98, 2.49):
            ctx.move_to(x, -0.57)
            for i in range(3):
                y = -0.57 + i * 0.41
                ctx.curve_to(x + 0.33, y + 0.16, x - 0.24, y + 0.25, x, y + 0.41)
    ctx.stroke()


def generate_keypad_textures():
    ppm = 60
    for variant, ink in INK.items():
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(KP_W / MM * ppm), round(KP_H / MM * ppm))
        ctx = cairo.Context(surf)
        ctx.scale(ppm, ppm)
        ctx.set_source_rgb(*ink)
        for row, (z0, z1) in zip(("123", "456", "789", "*0#"), KEY_ROWS, strict=True):
            for key, (x0, x1) in zip(row, KEY_COLUMNS, strict=True):
                ctx.save()
                ctx.translate((KP_W + x0 + x1) / (2 * MM), (KP_CZ + (KP_H - z0 - z1) / 2) / MM)
                draw_digit(ctx, key)
                if key in LEGENDS:
                    draw_letters(ctx, *LEGENDS[key])
                draw_mark(ctx, key)
                ctx.restore()
        _surface_to_png(surf, str(Path(TEX_DIR) / f"T_i518_Keypad_{variant}.png"))
