# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""背面丝印以实机毫米排版。细节图 2 中纵向字带约占机身长度的 20.4%。"""

import math
import os

import cairo

from i518.dimensions import MM, H, W
from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png
from i518.textures.logos import draw_bbk_logo, draw_srs


def _lettering(ctx, text, x, y, width, height, tracking=0, bold=False):
    """用字形的可见包围框排版，避免字体边距改变两种机型的标识位置。"""
    ctx.save()
    ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    # 先在较大字号下生成轮廓，微型字直接按像素栅格对齐会丢失部分笔画。
    ctx.set_font_size(100)
    advance = 0
    for ch in text:
        ctx.move_to(advance, 0)
        ctx.text_path(ch)
        advance += ctx.text_extents(ch).x_advance + tracking
    x0, y0, x1, y1 = ctx.path_extents()
    outline = ctx.copy_path()
    ctx.new_path()
    ctx.translate(x, y)
    ctx.scale(width / (x1 - x0), height / (y1 - y0))
    ctx.translate(-x0, -y0)
    ctx.append_path(outline)
    ctx.fill()
    ctx.restore()


def generate_back_textures():
    for variant in ("White", "Black"):
        white = variant == "White"
        main = (0.49, 0.48, 0.45) if white else (0.68, 0.71, 0.75)
        accent = (0.60, 0.34, 0.22) if white else (0.94, 0.55, 0.26)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 2048, 4096)
        ctx = cairo.Context(surf)
        # 整张 UV 并非等比例，先分轴换算，再旋转字带，避免圆形图标被压扁。
        ctx.scale(surf.get_width() * MM / W, surf.get_height() * MM / H)
        draw_bbk_logo(ctx, W / MM / 2, H / MM - 13.85, 8.91, 2.02, (*main, 1))
        ctx.translate(W / MM / 2 - 0.32, H / MM - 50.15)
        ctx.rotate(-math.pi / 2)
        ctx.set_source_rgb(*accent)
        _lettering(ctx, "2.0", 0, -0.91, 3.27, 1.68, tracking=4)
        ctx.set_source_rgb(*main)
        _lettering(ctx, "MEGAPIXEL", 4.58, -0.67, 12.54, 1.44, tracking=7)
        ctx.translate(18.10, -0.77)
        draw_srs(ctx)
        _lettering(ctx, "WOW HD", 0.05, 1.51, 2.33, 0.40, tracking=2, bold=True)
        _surface_to_png(surf, os.path.join(TEX_DIR, f"T_i518_BackGraphic_{variant}.png"))
