#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate vector-grade high-resolution 2D textures for BBK i518 (White & Black).

Calibrated against studio macro photography (details/1.jpg, 2.jpg, 8.jpg, 9.jpg):
- Front BBK logo: 8.38 x 1.80 mm centered at Z = 48.58 mm
- Numeric Keypad: 37.20 x 21.90 mm (Z in [4.70..26.60]), 60 px/mm (2232x1314),
  slender italic geometric digits, Regular Italic sub-letters, filled calligraphic
  Chinese five-strokes (一 丨 丿 丶 乛), warm copper-bronze ink on White
- Softkeys: unified 6.50 x 13.05 mm crystal capsule with inlaid copper-bronze dash,
  sculpted green handset + dual waves (L), red upright power + curved handset (R)
- D-pad OK: 7.50 x 7.50 mm with 16-tick warm copper-bronze circular ring (Ø 4.36 mm)
- Back Graphic: bottom BBK 9.15 x 2.05 mm at Z = 13.85 mm; vertical strip at X = +0.25 mm
  spanning Z = [50.2..73.1] mm with copper-bronze '2.0', tracked light 'MEGAPIXEL',
  lowercase 'srs' + 'WOW HD' + authentic SRS Labs dual-crescent orbital swirl emblem.
"""

import math
import os
from pathlib import Path

# Keep Cairo's font lookup inside the repository so texture generation does not
# depend on the host machine's installed fonts.
PROJECT_DIR = Path(__file__).resolve().parent.parent
FONT_DIR = PROJECT_DIR / "assets" / "fonts"
os.environ["FONTCONFIG_FILE"] = str(FONT_DIR / "fonts.conf")

import cairo

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "textures"))
os.makedirs(OUT_DIR, exist_ok=True)


def _surface_to_png(surface: cairo.ImageSurface, path: str) -> None:
    surface.flush()
    surface.write_to_png(path)
    print(f"Wrote {path} ({surface.get_width()}x{surface.get_height()})")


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


def draw_tech_digit(ctx: cairo.Context, digit: str, cx: float, cy: float, w: float, h: float, stroke_w: float) -> None:
    """Draw BBK i518 slender squared-corner italic geometric digits matching details/8.jpg."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.transform(cairo.Matrix(1.0, 0.0, -0.18, 1.0, 0.0, 0.0))
    ctx.set_line_width(stroke_w)
    ctx.set_line_cap(cairo.LINE_CAP_SQUARE)
    ctx.set_line_join(cairo.LINE_JOIN_MITER)
    ctx.set_miter_limit(3.5)

    hw = w * 0.5
    hh = h * 0.5

    ctx.new_path()
    if digit == "1":
        # Crisp mitered short top-left serif flag + upright stem
        ctx.move_to(-w * 0.24, -hh * 0.72)
        ctx.line_to(w * 0.06, -hh)
        ctx.line_to(w * 0.06, hh)
    elif digit == "2":
        ctx.move_to(-hw, -hh)
        ctx.line_to(hw, -hh)
        ctx.line_to(hw, 0)
        ctx.line_to(-hw, 0)
        ctx.line_to(-hw, hh)
        ctx.line_to(hw, hh)
    elif digit == "3":
        ctx.move_to(-hw, -hh)
        ctx.line_to(hw, -hh)
        ctx.line_to(hw, hh)
        ctx.line_to(-hw, hh)
        ctx.move_to(-hw * 0.88, 0)
        ctx.line_to(hw, 0)
    elif digit == "4":
        ctx.move_to(-hw, -hh)
        ctx.line_to(-hw, 0)
        ctx.line_to(hw, 0)
        ctx.move_to(hw, -hh)
        ctx.line_to(hw, hh)
    elif digit == "5":
        ctx.move_to(hw, -hh)
        ctx.line_to(-hw, -hh)
        ctx.line_to(-hw, 0)
        ctx.line_to(hw, 0)
        ctx.line_to(hw, hh)
        ctx.line_to(-hw, hh)
    elif digit == "6":
        ctx.move_to(hw, -hh)
        ctx.line_to(-hw, -hh)
        ctx.line_to(-hw, hh)
        ctx.line_to(hw, hh)
        ctx.line_to(hw, 0)
        ctx.line_to(-hw, 0)
    elif digit == "7":
        ctx.move_to(-hw, -hh)
        ctx.line_to(hw, -hh)
        ctx.line_to(hw, hh)
    elif digit == "8":
        ctx.rectangle(-hw, -hh, w, h)
        ctx.move_to(-hw, 0)
        ctx.line_to(hw, 0)
    elif digit == "9":
        ctx.move_to(hw, 0)
        ctx.line_to(-hw, 0)
        ctx.line_to(-hw, -hh)
        ctx.line_to(hw, -hh)
        ctx.line_to(hw, hh)
        ctx.line_to(-hw, hh)
    elif digit == "0":
        ctx.rectangle(-hw, -hh, w, h)
    elif digit == "*":
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(stroke_w * 0.85)
        r_arm = hh * 1.15
        for k in range(3):
            ang = math.radians(30 + k * 60)
            dx = r_arm * math.cos(ang)
            dy = r_arm * math.sin(ang)
            ctx.move_to(-dx, -dy)
            ctx.line_to(dx, dy)
    elif digit == "#":
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(stroke_w * 0.88)
        sx = hw * 0.38
        sy = hh * 0.34
        ctx.move_to(-sx, -hh * 1.12)
        ctx.line_to(-sx, hh * 1.12)
        ctx.move_to(sx, -hh * 1.12)
        ctx.line_to(sx, hh * 1.12)
        ctx.move_to(-hw * 0.85, -sy)
        ctx.line_to(hw * 0.85, -sy)
        ctx.move_to(-hw * 0.85, sy)
        ctx.line_to(hw * 0.85, sy)
    ctx.stroke()
    ctx.restore()


def draw_stroke_symbol(ctx: cairo.Context, key: str, x: float, y: float, size: float) -> None:
    """Draw authentic calligraphic Chinese five-stroke (笔画) shapes matching details/8.jpg."""
    ctx.save()
    ctx.translate(x, y)
    s = size
    ctx.new_path()
    if key == "1":  # 一 (gently upward-tilted slender brush horizontal)
        ctx.move_to(-s * 0.62, s * 0.04)
        ctx.curve_to(-s * 0.15, -s * 0.01, s * 0.25, -s * 0.07, s * 0.56, -s * 0.14)
        ctx.curve_to(s * 0.63, -s * 0.15, s * 0.65, -s * 0.07, s * 0.57, -s * 0.04)
        ctx.curve_to(s * 0.22, s * 0.03, -s * 0.18, s * 0.07, -s * 0.58, s * 0.10)
        ctx.curve_to(-s * 0.64, s * 0.10, -s * 0.65, s * 0.05, -s * 0.62, s * 0.04)
        ctx.close_path()
    elif key == "2":  # 丨 (slender vertical tilted -6 deg clockwise matching details/8.jpg)
        ctx.save()
        ctx.rotate(math.radians(-6.0))
        ctx.move_to(-s * 0.06, -s * 0.52)
        ctx.curve_to(-s * 0.01, -s * 0.57, s * 0.08, -s * 0.54, s * 0.07, -s * 0.42)
        ctx.line_to(s * 0.04, s * 0.44)
        ctx.curve_to(s * 0.03, s * 0.54, -s * 0.04, s * 0.54, -s * 0.05, s * 0.44)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
        ctx.restore()
        return
    elif key == "3":  # 丿 (falling-left calligraphic sweep from top-right to fine lower-left tip)
        ctx.move_to(s * 0.18, -s * 0.46)
        ctx.curve_to(s * 0.26, -s * 0.50, s * 0.34, -s * 0.44, s * 0.28, -s * 0.32)
        ctx.curve_to(s * 0.14, -s * 0.06, -s * 0.04, s * 0.22, -s * 0.34, s * 0.46)
        ctx.curve_to(-s * 0.38, s * 0.48, -s * 0.39, s * 0.44, -s * 0.33, s * 0.38)
        ctx.curve_to(-s * 0.08, s * 0.14, s * 0.08, -s * 0.12, s * 0.18, -s * 0.46)
        ctx.close_path()
    elif key == "4":  # 丶 (delicate teardrop dot swelling smoothly toward lower-right)
        ctx.move_to(-s * 0.30, -s * 0.28)
        ctx.curve_to(-s * 0.08, -s * 0.22, s * 0.16, -s * 0.04, s * 0.26, s * 0.14)
        ctx.curve_to(s * 0.31, s * 0.24, s * 0.21, s * 0.32, s * 0.10, s * 0.23)
        ctx.curve_to(-s * 0.04, s * 0.10, -s * 0.20, -s * 0.10, -s * 0.32, -s * 0.22)
        ctx.close_path()
    elif key == "5":  # 乛 (slender rising horizontal breaking cleanly into delicate left-down hook)
        ctx.move_to(-s * 0.58, -s * 0.04)
        ctx.line_to(s * 0.44, -s * 0.20)
        ctx.curve_to(s * 0.55, -s * 0.22, s * 0.58, -s * 0.14, s * 0.48, -s * 0.04)
        ctx.curve_to(s * 0.34, s * 0.10, s * 0.16, s * 0.26, s * 0.04, s * 0.32)
        ctx.curve_to(s * 0.00, s * 0.32, s * 0.01, s * 0.26, s * 0.07, s * 0.19)
        ctx.line_to(s * 0.34, -s * 0.09)
        ctx.line_to(-s * 0.54, s * 0.04)
        ctx.curve_to(-s * 0.60, s * 0.04, -s * 0.61, -s * 0.02, -s * 0.58, -s * 0.04)
        ctx.close_path()
    ctx.fill()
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
        _surface_to_png(surf, os.path.join(OUT_DIR, f"T_i518_FrontLogo_{variant}.png"))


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

        _surface_to_png(surf, os.path.join(OUT_DIR, f"T_i518_Keypad_{variant}.png"))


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
        _surface_to_png(surf_l, os.path.join(OUT_DIR, f"T_i518_SoftkeyL_{variant}.png"))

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
        _surface_to_png(surf_r, os.path.join(OUT_DIR, f"T_i518_SoftkeyR_{variant}.png"))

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
        _surface_to_png(surf_ok, os.path.join(OUT_DIR, f"T_i518_DpadOK_{variant}.png"))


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

        _surface_to_png(surf, os.path.join(OUT_DIR, f"T_i518_BackGraphic_{variant}.png"))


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

    _surface_to_png(surf, os.path.join(OUT_DIR, "T_i518_Screen_Clock.png"))


if __name__ == "__main__":
    generate_front_logo()
    generate_keypad_textures()
    generate_nav_textures()
    generate_back_textures()
    generate_screen_textures()
    print("All textures generated successfully.")
