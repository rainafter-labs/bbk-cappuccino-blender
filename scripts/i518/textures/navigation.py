# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""左右软键和确认键丝印。"""

import math
import os

import cairo

from i518.paths import TEX_DIR
from i518.textures.canvas import _surface_to_png


def _draw_sculpted_call_handset(ctx: cairo.Context, scale: float, slender: bool = False) -> None:
    """Draw a slender curved phone handset silhouette matching details/1.jpg & 8.jpg (concave faces +X)."""
    s = scale
    w_mid = -0.05 * s if slender else -0.08 * s
    w_back = -0.20 * s if slender else -0.25 * s
    tip_r = 0.22 * s if slender else 0.28 * s
    tip_x = 0.14 * s if slender else 0.16 * s
    ctx.new_path()
    ctx.move_to(tip_x, -0.96 * s)
    ctx.curve_to(tip_x + tip_r, -0.84 * s, tip_x + tip_r, -0.56 * s, 0.10 * s, -0.46 * s)
    ctx.curve_to(w_mid, -0.22 * s, w_mid, 0.22 * s, 0.10 * s, 0.46 * s)
    ctx.curve_to(tip_x + tip_r, 0.56 * s, tip_x + tip_r, 0.84 * s, tip_x, 0.96 * s)
    ctx.curve_to(w_back, 0.78 * s, w_back - 0.10 * s, 0.00 * s, w_back, -0.78 * s)
    ctx.curve_to(-0.14 * s, -0.92 * s, -0.01 * s, -0.99 * s, tip_x, -0.96 * s)
    ctx.close_path()
    ctx.fill()


def generate_nav_textures() -> None:
    """Generate unified Softkey L/R textures (6.50x13.05 mm) and D-pad OK (7.50x7.50 mm)."""
    SW_MM, SH_MM = 6.50, 13.05
    ppm = 80.0
    W, H = round(SW_MM * ppm), round(SH_MM * ppm)  # 520 x 1044

    for variant in ("White", "Black"):
        ink = (0.42, 0.22, 0.12, 0.99) if variant == "White" else (0.85, 0.87, 0.89, 0.99)
        green = (0.04, 0.52, 0.23, 0.99) if variant == "White" else (0.12, 0.74, 0.34, 0.99)
        red = (0.72, 0.14, 0.11, 0.99) if variant == "White" else (0.90, 0.22, 0.15, 0.99)

        # Left Softkey: top copper-bronze '-' dash + lower green call handset (+42 deg) + twin waves
        surf_l = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf_l)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()

        ctx.set_source_rgba(*ink)
        ctx.set_line_width(0.34 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        ctx.move_to(W * 0.5 - 0.925 * ppm, H * 0.25)
        ctx.line_to(W * 0.5 + 0.925 * ppm, H * 0.25)
        ctx.stroke()

        ctx.save()
        ctx.translate(W * 0.42, H * 0.77)
        ctx.rotate(math.radians(42.0))
        ctx.set_source_rgba(*green)
        _draw_sculpted_call_handset(ctx, 1.06 * ppm, slender=False)
        ctx.set_line_width(0.15 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.new_path()
        ctx.arc(0.18 * ppm, 0.02 * ppm, 0.44 * ppm, math.radians(-46), math.radians(46))
        ctx.stroke()
        ctx.new_path()
        ctx.arc(0.18 * ppm, 0.02 * ppm, 0.76 * ppm, math.radians(-42), math.radians(42))
        ctx.stroke()
        ctx.restore()
        _surface_to_png(surf_l, os.path.join(TEX_DIR, f"T_i518_SoftkeyL_{variant}.png"))

        # Right Softkey: top copper-bronze '-' dash + lower red angled power & slender curved handset
        surf_r = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf_r)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()

        ctx.set_source_rgba(*ink)
        ctx.set_line_width(0.34 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        ctx.move_to(W * 0.5 - 0.925 * ppm, H * 0.25)
        ctx.line_to(W * 0.5 + 0.925 * ppm, H * 0.25)
        ctx.stroke()

        ctx.save()
        ctx.translate(W * 0.49, H * 0.77)
        ctx.set_source_rgba(*red)
        # Open power circle rotated +45 deg clockwise (gap + bar point upper-right 1:30 direction)
        ctx.save()
        ctx.translate(-0.18 * ppm, 0.16 * ppm)
        ctx.rotate(math.radians(45.0))
        ctx.set_line_width(0.18 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.new_path()
        ctx.arc(0.0, 0.0, 0.49 * ppm, math.radians(-48), math.radians(228))
        ctx.stroke()
        ctx.move_to(0.0, -0.54 * ppm)
        ctx.line_to(0.0, -0.04 * ppm)
        ctx.stroke()
        ctx.restore()

        # Slender curved hangup handset hovering cleanly around upper-right outer arc with clear gap
        ctx.save()
        ctx.translate(0.41 * ppm, -0.41 * ppm)
        ctx.rotate(math.radians(135.0))
        _draw_sculpted_call_handset(ctx, 0.86 * ppm, slender=True)
        ctx.restore()
        ctx.restore()
        _surface_to_png(surf_r, os.path.join(TEX_DIR, f"T_i518_SoftkeyR_{variant}.png"))

    # D-pad OK 16-dash circular ring (1024 x 1024 covering 7.50 x 7.50 mm)
    S = 1024
    ppm_ok = S / 7.50
    for variant, col in [
        ("White", (0.46, 0.27, 0.16, 0.97)),   # Warm copper-bronze matching details/8.jpg
        ("Black", (0.94, 0.46, 0.08, 0.98)),
    ]:
        surf_ok = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
        ctx = cairo.Context(surf_ok)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.set_source_rgba(*col)
        rad = 2.18 * ppm_ok
        n_dashes = 16
        dash_len = 0.40 * ppm_ok
        dash_thick = 0.24 * ppm_ok
        for i in range(n_dashes):
            ang = 2 * math.pi * i / n_dashes
            ctx.save()
            ctx.translate(S * 0.5 + rad * math.cos(ang), S * 0.5 + rad * math.sin(ang))
            ctx.rotate(ang + math.pi * 0.5)
            ctx.rectangle(-dash_len * 0.5, -dash_thick * 0.5, dash_len, dash_thick)
            ctx.fill()
            ctx.restore()
        _surface_to_png(surf_ok, os.path.join(TEX_DIR, f"T_i518_DpadOK_{variant}.png"))
