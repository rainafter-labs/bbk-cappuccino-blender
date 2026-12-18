# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""生成白色机型的待机画面。"""

import os

import cairo

from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png


def generate_screen_textures() -> None:
    """Generate 480x640 (2x native 240x320 QVGA) clock standby screen matching white/2.webp."""
    W, H = 480, 640
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)

    ctx.set_source_rgb(0.050, 0.053, 0.064)
    ctx.paint()

    pat_bg = cairo.RadialGradient(W * 0.5, H * 0.45, 40, W * 0.5, H * 0.5, H * 0.7)
    pat_bg.add_color_stop_rgba(0.0, 0.085, 0.090, 0.102, 1.0)
    pat_bg.add_color_stop_rgba(1.0, 0.038, 0.040, 0.048, 1.0)
    ctx.set_source(pat_bg)
    ctx.paint()

    ctx.select_font_face("Noto Sans SC", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(27)
    date_txt = "2010/07/01  星期四"
    ext_d = ctx.text_extents(date_txt)
    dx = (W - ext_d.width) * 0.5 - ext_d.x_bearing
    dy = 228
    ctx.set_source_rgb(0.0, 0.0, 0.0)
    for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        ctx.move_to(dx + ox, dy + oy)
        ctx.show_text(date_txt)
    ctx.set_source_rgb(0.42, 0.72, 0.98)
    ctx.move_to(dx, dy)
    ctx.show_text(date_txt)

    ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(128)
    time_txt = "00:08"
    ext_t = ctx.text_extents(time_txt)
    tx = (W - ext_t.width) * 0.5 - ext_t.x_bearing
    ty = 352

    grad = cairo.LinearGradient(0, ty - 100, 0, ty + 5)
    grad.add_color_stop_rgb(0.0, 0.74, 0.85, 0.28)
    grad.add_color_stop_rgb(0.5, 0.84, 0.68, 0.25)
    grad.add_color_stop_rgb(1.0, 0.86, 0.49, 0.18)
    ctx.set_source(grad)
    ctx.move_to(tx, ty)
    ctx.show_text(time_txt)

    _surface_to_png(surf, os.path.join(TEX_DIR, "T_i518_Screen_Clock.png"))
