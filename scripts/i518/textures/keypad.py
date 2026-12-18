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


def draw_mark(ctx, key):
    """按实机顺序绘制横、竖、撇、点、折与底排功能符号。"""
    ctx.set_line_width(0.155)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if key == "1":
        ctx.move_to(0.95, 0.14)
        ctx.line_to(2.20, 0.10)
    elif key == "2":
        ctx.move_to(3.87, -0.35)
        ctx.line_to(3.99, 0.74)
    elif key == "3":
        ctx.move_to(4.42, -0.28)
        ctx.curve_to(4.34, 0.07, 4.08, 0.42, 3.78, 0.59)
    elif key == "4":
        ctx.move_to(3.04, -0.26)
        ctx.curve_to(3.48, -0.13, 3.84, 0.24, 3.69, 0.46)
        ctx.close_path()
        ctx.fill()
    elif key == "5":
        ctx.move_to(3.32, -0.15)
        ctx.line_to(4.35, -0.24)
        ctx.line_to(4.54, -0.10)
        ctx.line_to(4.33, 0.26)
    elif key == "*":
        ctx.set_line_width(0.20)
        ctx.move_to(0.54, 0.03)
        ctx.line_to(1.64, 0.03)
        ctx.move_to(1.09, -0.54)
        ctx.line_to(1.09, 0.60)
    elif key == "0":
        ctx.set_line_width(0.132)
        for x in (0.84, 1.71):
            for y in (-0.73, 0.16):
                ctx.rectangle(x, y, 0.57, 0.57)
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
