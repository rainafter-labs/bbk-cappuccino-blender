# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""沿机身长轴排布背部印刷。"""

import math
import os

import cairo

from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png
from i518.textures.logos import _draw_srs_vortex_emblem, draw_bbk_logo


def _draw_tracked_text(ctx: cairo.Context, text: str, x0: float, y: float, tracking: float) -> float:
    """Draw character-by-character text with fixed extra advance tracking; returns end x."""
    x = x0
    for ch in text:
        ctx.move_to(x, y)
        ctx.show_text(ch)
        x += ctx.text_extents(ch).x_advance + tracking
    return x


def generate_back_textures() -> None:
    """Generate 2048x4096 back graphic covering 47.0x113.0 mm matching details/2.jpg & 9.jpg."""
    W, H = 2048, 4096
    ppm_x = W / 47.0
    ppm_y = H / 113.0

    # Vertical text strip centered at X_world = +0.25 mm -> (23.5 - 0.25) mm from left of back-view UV
    x_text = (23.5 - 0.25) * ppm_x
    x_bbk = 23.5 * ppm_x
    y_bbk = (113.0 - 13.85) * ppm_y

    for variant in ("White", "Black"):
        col_main = (0.44, 0.44, 0.46, 0.98) if variant == "White" else (0.76, 0.78, 0.80, 0.98)
        col_20 = (0.62, 0.32, 0.16, 0.99) if variant == "White" else (0.94, 0.47, 0.08, 0.99)

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()

        # 1. Bottom BBK logo (9.15 x 2.05 mm centered at Z=13.85 mm)
        draw_bbk_logo(ctx, x_bbk, y_bbk, 9.15 * ppm_x, 2.05 * ppm_y, col_main)

        # 2. Vertical strip reading bottom-to-top strictly within Z = [50.22 .. 73.08] mm
        ctx.save()
        ctx.translate(x_text, (113.0 - 50.22) * ppm_y)
        ctx.rotate(-math.pi * 0.5)  # +X goes UP (+Z)

        # Copper-bronze '2.0'
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(2.10 * ppm_x)
        ctx.set_source_rgba(*col_20)
        end_20 = _draw_tracked_text(ctx, "2.0", 0.0, 0.62 * ppm_x, 0.04 * ppm_x)

        # Light airy tracked 'MEGAPIXEL' starting at 4.05 mm
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(1.56 * ppm_x)
        ctx.set_source_rgba(*col_main)
        x_mp_start = max(end_20 + 0.90 * ppm_x, 4.05 * ppm_x)
        end_mp = _draw_tracked_text(ctx, "MEGAPIXEL", x_mp_start, 0.62 * ppm_x, 0.10 * ppm_x)

        # 'srs' lowercase bold geometric + 'WOW HD' aligned strictly to 'srs' width + orbital vortex emblem
        pos_srs = end_mp + 0.85 * ppm_x
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(1.38 * ppm_x)
        end_srs = _draw_tracked_text(ctx, "srs", pos_srs, 0.18 * ppm_x, 0.01 * ppm_x)
        srs_w = end_srs - pos_srs

        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(0.42 * ppm_x)
        # Compute tracking so 'WOW HD' spans srs_w cleanly
        raw_wow_w = sum(ctx.text_extents(ch).x_advance for ch in "WOW HD")
        wow_track = max(0.0, (srs_w - raw_wow_w) / 5.0)
        _draw_tracked_text(ctx, "WOW HD", pos_srs, 0.80 * ppm_x, wow_track)

        # Authentic SRS Labs orbital swirl right beside 'srs' (completing cleanly <= Z=73.1 mm)
        scx = end_srs + 0.90 * ppm_x
        scy = 0.04 * ppm_x
        _draw_srs_vortex_emblem(ctx, scx, scy, 0.85, ppm_x)
        ctx.restore()

        _surface_to_png(surf, os.path.join(TEX_DIR, f"T_i518_BackGraphic_{variant}.png"))
