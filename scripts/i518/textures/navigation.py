# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""软键以毫米定位。接听、挂断的听筒共用轮廓，朝向与附加图标分别绘制。"""

import math
import os

import cairo

from i518.dimensions import DPAD_OK_D, MM, SOFT_KEY_H, SOFT_KEY_W
from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png
from i518.textures.keypad import INK


def _handset(ctx):
    # 听筒两端略宽，内弧留空，缩小后仍能分辨声波和电源符号。
    ctx.move_to(0.18, -1.32)
    ctx.curve_to(0.43, -1.31, 0.36, -0.79, 0.21, -0.75)
    ctx.curve_to(-0.03, -0.72, -0.03, 0.72, 0.21, 0.75)
    ctx.curve_to(0.36, 0.79, 0.43, 1.31, 0.18, 1.32)
    ctx.curve_to(-0.43, 1.28, -0.43, -1.28, 0.18, -1.32)
    ctx.fill()


def _call(ctx):
    ctx.translate(-0.35, -0.22)
    ctx.rotate(math.radians(43))
    _handset(ctx)
    ctx.set_line_width(0.16)
    for radius in (1.11, 1.51):
        ctx.arc(-0.38, 0, radius, -0.50, 0.50)
        ctx.stroke()


def _end(ctx):
    ctx.rotate(math.radians(45))
    ctx.translate(0, 0.46)
    ctx.set_line_width(0.19)
    ctx.arc(0, 0, 0.66, -0.94, math.pi + 0.94)
    ctx.move_to(0, -0.73)
    ctx.line_to(0, -0.28)
    ctx.stroke()
    ctx.translate(0, -1.05)
    ctx.rotate(math.pi / 2)
    ctx.scale(0.87, 0.96)
    _handset(ctx)


def generate_nav_textures():
    ppm = 80
    width, height = SOFT_KEY_W / MM, SOFT_KEY_H / MM
    for variant, ink in INK.items():
        white = variant == "White"
        colors = {
            "L": (0.02, 0.46, 0.23) if white else (0.11, 0.76, 0.31),
            "R": (0.66, 0.10, 0.07) if white else (0.95, 0.32, 0.16),
        }
        for side, color in colors.items():
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(width * ppm), round(height * ppm))
            ctx = cairo.Context(surf)
            ctx.scale(ppm, ppm)
            ctx.translate(width / 2, height / 2)
            ctx.set_source_rgb(*ink)
            ctx.rectangle(-1.13, -2.95, 2.26, 0.41)
            ctx.fill()
            ctx.translate(0, 3.76)
            ctx.set_source_rgb(*color)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            (_call if side == "L" else _end)(ctx)
            _surface_to_png(surf, os.path.join(TEX_DIR, f"T_i518_Softkey{side}_{variant}.png"))

        # 确认键的虚线位于透明盖下方。按键直径与 UV 共用，避免改尺寸后圆环变形。
        size = 1024
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        ctx = cairo.Context(surf)
        ctx.translate(size / 2, size / 2)
        ctx.scale(size * MM / DPAD_OK_D, size * MM / DPAD_OK_D)
        ctx.set_source_rgb(*((0.45, 0.28, 0.19) if white else (0.99, 0.53, 0.16)))
        for i in range(12):
            ctx.rotate(math.tau / 12)
            ctx.rectangle(-0.24, -2.06, 0.48, 0.26)
            ctx.fill()
        _surface_to_png(surf, os.path.join(TEX_DIR, f"T_i518_DpadOK_{variant}.png"))
