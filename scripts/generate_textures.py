#!/usr/bin/env python3
"""Generate vector-grade high-resolution 2D textures for BBK i518 (White & Black)."""

import math
import os
import cairo
from PIL import Image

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
    # BBK logo is slanted right (~17 deg), width ~ 3.65 * height
    slant = 0.30
    ctx.transform(cairo.Matrix(1.0, 0.0, -slant, 1.0, 0.0, 0.0))

    r, g, b, a = color
    ctx.set_source_rgba(r, g, b, a)

    # Local unslanted box centered at (0, 0): total width w0, height h0
    h0 = height
    w0 = width - slant * h0 * 0.5
    x_start = -w0 * 0.5
    y_top = -h0 * 0.5
    y_bot = h0 * 0.5

    # 3 letters + 2 inter-letter gaps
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

        # Left vertical stem
        ctx.rectangle(bx0, y_top, stem_w, h0)
        ctx.fill()

        # Upper and lower D-lobes (flat left, rounded right corners)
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

        # Left vertical stem
        ctx.rectangle(kx0, y_top, stem_w, h0)
        ctx.fill()

        # Upper arm (parallelogram leaning outward from middle to top-right)
        ctx.new_path()
        ctx.move_to(rx0, -mid_gap * 0.5)
        ctx.line_to(rx0 + arm_w * 0.85, -mid_gap * 0.5)
        ctx.line_to(rx1, y_top)
        ctx.line_to(rx1 - arm_w, y_top)
        ctx.close_path()
        ctx.fill()

        # Lower leg (parallelogram going from middle down-right)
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
    """Draw BBK i518 custom wide square-cornered italic sci-fi keypad digits."""
    ctx.save()
    ctx.translate(cx, cy)
    # Slight forward italic slant (~10 deg)
    ctx.transform(cairo.Matrix(1.0, 0.0, -0.18, 1.0, 0.0, 0.0))
    ctx.set_line_width(stroke_w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    hw = w * 0.5
    hh = h * 0.5

    ctx.new_path()
    if digit == "1":
        # Tall vertical bar with tiny top-left serif tick
        ctx.move_to(-w * 0.14, -hh + stroke_w * 0.45)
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
        ctx.move_to(-hw * 0.85, 0)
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
        # 6-spoke star asterisk
        r_arm = hh * 1.15
        for k in range(3):
            ang = math.radians(30 + k * 60)
            dx = r_arm * math.cos(ang)
            dy = r_arm * math.sin(ang)
            ctx.move_to(-dx, -dy)
            ctx.line_to(dx, dy)
    elif digit == "#":
        # Italic hash #
        sx = hw * 0.36
        sy = hh * 0.34
        ctx.move_to(-sx, -hh * 1.15)
        ctx.line_to(-sx, hh * 1.15)
        ctx.move_to(sx, -hh * 1.15)
        ctx.line_to(sx, hh * 1.15)
        ctx.move_to(-hw * 0.85, -sy)
        ctx.line_to(hw * 0.85, -sy)
        ctx.move_to(-hw * 0.85, sy)
        ctx.line_to(hw * 0.85, sy)
    ctx.stroke()
    ctx.restore()


def draw_stroke_symbol(ctx: cairo.Context, key: str, x: float, y: float, size: float, sw: float) -> None:
    """Draw the Chinese five-stroke (五笔/笔画) mark on keys 1-5."""
    ctx.save()
    ctx.set_line_width(sw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.new_path()
    if key == "1":  # 一 (horizontal)
        ctx.move_to(x - size * 0.65, y)
        ctx.line_to(x + size * 0.65, y)
    elif key == "2":  # 丨 (vertical)
        ctx.move_to(x, y - size * 0.55)
        ctx.line_to(x, y + size * 0.55)
    elif key == "3":  # 丿 (falling left)
        ctx.move_to(x + size * 0.35, y - size * 0.45)
        ctx.curve_to(x + size * 0.25, y, x - size * 0.05, y + size * 0.3, x - size * 0.4, y + size * 0.55)
    elif key == "4":  # 丶 (dot)
        ctx.move_to(x - size * 0.35, y - size * 0.35)
        ctx.line_to(x + size * 0.35, y + size * 0.35)
    elif key == "5":  # 乛 (hook/turning)
        ctx.move_to(x - size * 0.65, y - size * 0.20)
        ctx.line_to(x + size * 0.50, y - size * 0.20)
        ctx.line_to(x + size * 0.20, y + size * 0.30)
    ctx.stroke()
    ctx.restore()


def generate_front_logo() -> None:
    # 1024 x 2048 covers full front faceplate [47.0 x 113.0 mm]
    W, H = 1024, 2048
    px_per_mm_x = W / 47.0
    px_per_mm_y = H / 113.0
    # Center (X=0 -> W/2, Z=51.3mm -> Y_from_top = 61.7mm)
    cx = W * 0.5
    cy = 61.7 * px_per_mm_y
    lw = 10.2 * px_per_mm_x
    lh = 2.75 * px_per_mm_y

    for variant, color in [
        ("White", (0.56, 0.55, 0.53, 0.96)),
        ("Black", (0.48, 0.50, 0.53, 0.96)),
    ]:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        draw_bbk_logo(ctx, cx, cy, lw, lh, color)
        _surface_to_png(surf, os.path.join(OUT_DIR, f"T_i518_FrontLogo_{variant}.png"))


def generate_keypad_textures() -> None:
    # Covers keypad area: 40.8 x 24.0 mm -> 2040 x 1200 px (50 px/mm!)
    W, H = 2040, 1200
    ppm = 50.0  # exact 50 px per mm!

    # Key cell centers in mm inside the 40.8 x 24.0 mm keypad box (X: [-20.4..+20.4], Y_down: [0..24.0])
    # 3 columns: [-13.6, 0.0, +13.6] (each 13.3 mm wide), 4 rows: [3.0, 9.0, 15.0, 21.0] (each ~5.6 mm high)
    col_x = [6.8, 20.4, 34.0]  # mm from left of keypad area
    row_y = [3.0, 9.0, 15.0, 21.0]  # mm from top of keypad area

    layout = [
        [("1", "", "stroke"), ("2", "ABC", "stroke"), ("3", "DEF", "stroke")],
        [("4", "GHI", "stroke"), ("5", "JKL", "stroke"), ("6", "MNO", "")],
        [("7", "PQRS", ""), ("8", "TUV", ""), ("9", "WXYZ", "")],
        [("*", "", "plus"), ("0", "", "grid4"), ("#", "", "pen_vib")],
    ]

    for variant, ink in [
        ("White", (0.28, 0.24, 0.21, 0.96)),
        ("Black", (0.82, 0.84, 0.86, 0.98)),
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

                # Digit position (left of key center, except '1' which is slightly nearer center-left)
                dx_off = -3.4 * ppm if num != "1" else -2.6 * ppm
                if num in ("*", "#"):
                    dx_off = -3.2 * ppm
                digit_w = 4.2 * ppm if num not in ("1", "*", "#") else 3.2 * ppm
                digit_h = 2.45 * ppm
                if num == "1":
                    digit_w = 1.6 * ppm
                draw_tech_digit(ctx, num, kx + dx_off, ky, digit_w, digit_h, stroke_w=0.44 * ppm)

                # Letters (italic clean sans)
                if letters:
                    ctx.save()
                    ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
                    ctx.set_font_size(1.65 * ppm)
                    lx = kx + (0.05 * ppm if len(letters) >= 4 else 0.35 * ppm)
                    ly = ky + 0.72 * ppm
                    ctx.move_to(lx, ly)
                    ctx.show_text(letters)
                    ctx.restore()

                # Extra symbols
                if extra == "stroke":
                    sx = kx + (1.45 * ppm if num == "1" else 4.35 * ppm)
                    draw_stroke_symbol(ctx, num, sx, ky + 0.1 * ppm, 1.35 * ppm, 0.28 * ppm)
                elif extra == "plus":
                    # Clean italic-matched '+' symbol
                    px = kx + 1.55 * ppm
                    py = ky + 0.05 * ppm
                    arm = 0.78 * ppm
                    ctx.save()
                    ctx.set_line_width(0.28 * ppm)
                    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    ctx.move_to(px - arm, py); ctx.line_to(px + arm, py)
                    ctx.move_to(px, py - arm); ctx.line_to(px, py + arm)
                    ctx.stroke()
                    ctx.restore()
                elif extra == "grid4":
                    # 2x2 small squares next to 0
                    gx = kx + 1.7 * ppm
                    gy = ky - 0.9 * ppm
                    sq = 0.78 * ppm
                    sp = 1.15 * ppm
                    ctx.save()
                    ctx.set_line_width(0.24 * ppm)
                    for ix in range(2):
                        for iy in range(2):
                            ctx.rectangle(gx + ix * sp, gy + iy * sp, sq, sq)
                    ctx.stroke()
                    ctx.restore()
                elif extra == "pen_vib":
                    # Pen nib icon + two vertical wavy vibrate lines
                    nx = kx + 0.85 * ppm
                    ny = ky + 0.05 * ppm
                    ctx.save()
                    ctx.set_line_width(0.24 * ppm)
                    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                    # Pen nib outline
                    ctx.new_path()
                    ctx.move_to(nx, ny - 1.05 * ppm)
                    ctx.line_to(nx + 0.55 * ppm, ny - 0.05 * ppm)
                    ctx.line_to(nx + 0.55 * ppm, ny + 0.95 * ppm)
                    ctx.line_to(nx - 0.55 * ppm, ny + 0.95 * ppm)
                    ctx.line_to(nx - 0.55 * ppm, ny - 0.05 * ppm)
                    ctx.close_path()
                    ctx.stroke()
                    # Collar line + center slit dot
                    ctx.move_to(nx - 0.52 * ppm, ny + 0.55 * ppm)
                    ctx.line_to(nx + 0.52 * ppm, ny + 0.55 * ppm)
                    ctx.move_to(nx, ny - 1.05 * ppm)
                    ctx.line_to(nx, ny - 0.25 * ppm)
                    ctx.stroke()
                    ctx.arc(nx, ny - 0.12 * ppm, 0.18 * ppm, 0, 2 * math.pi)
                    ctx.stroke()

                    # Two vertical wavy lines to the right
                    for vx in (kx + 2.85 * ppm, kx + 3.65 * ppm):
                        ctx.new_path()
                        ctx.move_to(vx, ky - 0.95 * ppm)
                        for s in range(4):
                            y0 = ky - 0.95 * ppm + s * 0.48 * ppm
                            dx = 0.24 * ppm if s % 2 == 0 else -0.24 * ppm
                            ctx.curve_to(vx + dx, y0 + 0.16 * ppm, vx + dx, y0 + 0.32 * ppm, vx, y0 + 0.48 * ppm)
                        ctx.stroke()
                    ctx.restore()

        _surface_to_png(surf, os.path.join(OUT_DIR, f"T_i518_Keypad_{variant}.png"))


def generate_nav_textures() -> None:
    # 1. Left & Right Softkey Capsule Textures (each 512 x 1024 covering 7.0 x 14.0 mm)
    W, H = 512, 1024
    ppm = W / 7.0

    for variant in ("White", "Black"):
        ink = (0.28, 0.24, 0.21, 0.96) if variant == "White" else (0.78, 0.80, 0.82, 0.98)
        green = (0.12, 0.52, 0.24, 0.98) if variant == "White" else (0.16, 0.68, 0.32, 0.98)
        red = (0.62, 0.18, 0.16, 0.98) if variant == "White" else (0.82, 0.24, 0.18, 0.98)

        # Left softkey: top dash '-', bottom green handset + waves
        surf_l = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf_l)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        # Top dash '-'
        ctx.set_source_rgba(*ink)
        ctx.set_line_width(0.36 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(W * 0.5 - 0.95 * ppm, H * 0.26)
        ctx.line_to(W * 0.5 + 0.95 * ppm, H * 0.26)
        ctx.stroke()
        # Bottom green handset (tilted 45 deg)
        ctx.save()
        ctx.translate(W * 0.46, H * 0.75)
        ctx.rotate(math.radians(-42))
        ctx.set_source_rgba(*green)
        ctx.set_line_width(0.36 * ppm)
        ctx.new_path()
        ctx.move_to(-1.0 * ppm, 0.25 * ppm)
        ctx.curve_to(-0.9 * ppm, -0.35 * ppm, 0.9 * ppm, -0.35 * ppm, 1.0 * ppm, 0.25 * ppm)
        ctx.stroke()
        ctx.arc(-0.92 * ppm, 0.25 * ppm, 0.22 * ppm, 0, 2 * math.pi); ctx.fill()
        ctx.arc(0.92 * ppm, 0.25 * ppm, 0.22 * ppm, 0, 2 * math.pi); ctx.fill()
        # Two tiny sound waves
        ctx.set_line_width(0.22 * ppm)
        ctx.arc(0, 0.35 * ppm, 0.65 * ppm, math.radians(40), math.radians(140)); ctx.stroke()
        ctx.arc(0, 0.35 * ppm, 1.15 * ppm, math.radians(45), math.radians(135)); ctx.stroke()
        ctx.restore()
        _surface_to_png(surf_l, os.path.join(OUT_DIR, f"T_i518_SoftkeyL_{variant}.png"))

        # Right softkey: top dash '-', bottom red handset + power circle
        surf_r = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf_r)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.set_source_rgba(*ink)
        ctx.set_line_width(0.36 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(W * 0.5 - 0.95 * ppm, H * 0.26)
        ctx.line_to(W * 0.5 + 0.95 * ppm, H * 0.26)
        ctx.stroke()
        # Bottom red power/end-call symbol (upright power icon + sleek handset arc above-right)
        ctx.save()
        ctx.translate(W * 0.48, H * 0.76)
        ctx.set_source_rgba(*red)
        ctx.set_line_width(0.24 * ppm)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        # Power circle + top vertical bar
        ctx.arc(-0.18 * ppm, 0.24 * ppm, 0.62 * ppm, math.radians(-50), math.radians(230))
        ctx.stroke()
        ctx.move_to(-0.18 * ppm, -0.58 * ppm)
        ctx.line_to(-0.18 * ppm, 0.05 * ppm)
        ctx.stroke()
        # Small curved handset tucked neatly at upper-right without touching power bar
        ctx.save()
        ctx.translate(0.62 * ppm, -0.42 * ppm)
        ctx.rotate(math.radians(45))
        ctx.set_line_width(0.26 * ppm)
        ctx.new_path()
        ctx.move_to(-0.56 * ppm, 0.16 * ppm)
        ctx.curve_to(-0.44 * ppm, -0.22 * ppm, 0.44 * ppm, -0.22 * ppm, 0.56 * ppm, 0.16 * ppm)
        ctx.stroke()
        ctx.arc(-0.54 * ppm, 0.16 * ppm, 0.14 * ppm, 0, 2 * math.pi); ctx.fill()
        ctx.arc(0.54 * ppm, 0.16 * ppm, 0.14 * ppm, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        ctx.restore()
        _surface_to_png(surf_r, os.path.join(OUT_DIR, f"T_i518_SoftkeyR_{variant}.png"))

    # 2. Central D-pad OK button 16-dash circular ring (1024 x 1024 covering 9.2 x 9.2 mm)
    S = 1024
    ppm_ok = S / 9.2
    for variant, col in [
        ("White", (0.28, 0.23, 0.20, 0.96)),
        ("Black", (0.94, 0.46, 0.08, 0.98)),
    ]:
        surf_ok = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
        ctx = cairo.Context(surf_ok)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.set_source_rgba(*col)
        rad = 2.65 * ppm_ok
        n_dashes = 16
        dash_len = 0.58 * ppm_ok
        dash_thick = 0.44 * ppm_ok
        for i in range(n_dashes):
            ang = 2 * math.pi * i / n_dashes
            ctx.save()
            ctx.translate(S * 0.5 + rad * math.cos(ang), S * 0.5 + rad * math.sin(ang))
            ctx.rotate(ang + math.pi * 0.5)
            ctx.rectangle(-dash_len * 0.5, -dash_thick * 0.5, dash_len, dash_thick)
            ctx.fill()
            ctx.restore()
        _surface_to_png(surf_ok, os.path.join(OUT_DIR, f"T_i518_DpadOK_{variant}.png"))


def generate_back_textures() -> None:
    # 2048 x 4096 covering full back shell [47.0 x 113.0 mm], looking at back (+Y side):
    # U in [0..1] maps back-left (+X=+23.5mm) to back-right (-X=-23.5mm)
    # V in [0..1] maps bottom (Z=0) to top (Z=113.0) -> Cairo y = (113.0 - Z) * ppm_y
    W, H = 2048, 4096
    ppm_x = W / 47.0
    ppm_y = H / 113.0

    # Camera & vertical text aligned at world X = +1.5mm -> back-view left-of-center by 1.5mm
    # In back-view image: left edge is +23.5mm, right edge is -23.5mm -> X_world=+1.5mm is at (23.5 - 1.5) = 22.0mm from left!
    x_text = (23.5 - 1.5) * ppm_x
    z_text_center = 68.5  # Z in [56.5..80.5] mm
    y_text_center = (113.0 - z_text_center) * ppm_y

    # Bottom BBK centered at X=0.0 -> 23.5mm from left, Z=15.5mm -> Y=(113-15.5)*ppm_y
    x_bbk = 23.5 * ppm_x
    y_bbk = (113.0 - 15.5) * ppm_y

    for variant in ("White", "Black"):
        col_main = (0.48, 0.45, 0.43, 0.95) if variant == "White" else (0.74, 0.76, 0.78, 0.96)
        col_20 = col_main if variant == "White" else (0.94, 0.47, 0.08, 0.98)

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()

        # 1. Bottom BBK logo (10.2 x 3.2 mm)
        draw_bbk_logo(ctx, x_bbk, y_bbk, 10.2 * ppm_x, 3.1 * ppm_y, col_main)

        # 2. Vertical "2.0  MEGAPIXEL  SRS [swirl]" reading bottom-to-top (-90 deg)
        # Spans Z in [54.2 .. 77.8] mm, cleanly below the Ø18.8mm C-ring (bottom at Z=82.1mm)
        ctx.save()
        ctx.translate(x_text, (113.0 - 54.2) * ppm_y)
        ctx.rotate(-math.pi * 0.5)  # +X now goes UP the back cover (towards camera)
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(2.00 * ppm_x)
        ctx.set_source_rgba(*col_20)
        ctx.move_to(0, 0.70 * ppm_x)
        ctx.show_text("2.0")

        ext20 = ctx.text_extents("2.0")
        pos_x = ext20.x_advance + 1.45 * ppm_x
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(1.92 * ppm_x)
        ctx.set_source_rgba(*col_main)
        ctx.move_to(pos_x, 0.70 * ppm_x)
        ctx.show_text("MEGAPIXEL")

        ext_mp = ctx.text_extents("MEGAPIXEL")
        pos_srs = pos_x + ext_mp.x_advance + 1.35 * ppm_x

        # 'srs' bold lowercase + concentric swirl mark + tiny 'WOW HD' below
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(1.88 * ppm_x)
        ctx.move_to(pos_srs, 0.36 * ppm_x)
        ctx.show_text("srs")
        ext_srs = ctx.text_extents("srs")

        # Tiny 'WOW HD' underneath 'srs'
        ctx.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(0.52 * ppm_x)
        ctx.move_to(pos_srs + 0.08 * ppm_x, 1.05 * ppm_x)
        ctx.show_text("WOW HD")

        # SRS concentric acoustic ring emblem cleanly to the right of 'srs' & 'WOW HD'
        scx = pos_srs + max(ext_srs.x_advance, 2.5 * ppm_x) + 1.25 * ppm_x
        scy = 0.08 * ppm_x
        ctx.set_line_width(0.20 * ppm_x)
        ctx.new_path()
        ctx.arc(scx, scy, 0.78 * ppm_x, math.radians(-145), math.radians(145))
        ctx.stroke()
        ctx.new_path()
        ctx.arc(scx, scy, 0.44 * ppm_x, math.radians(35), math.radians(325))
        ctx.stroke()
        ctx.new_path()
        ctx.arc(scx, scy, 0.18 * ppm_x, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()

        _surface_to_png(surf, os.path.join(OUT_DIR, f"T_i518_BackGraphic_{variant}.png"))


def generate_screen_textures() -> None:
    # 480 x 640 (2x native 240x320 QVGA) clock standby screen matching 白色/2.webp
    W, H = 480, 640
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)

    # Deep TFT black background
    ctx.set_source_rgb(0.055, 0.058, 0.068)
    ctx.paint()

    # Subtle edge vignette
    pat_bg = cairo.RadialGradient(W * 0.5, H * 0.45, 40, W * 0.5, H * 0.5, H * 0.7)
    pat_bg.add_color_stop_rgba(0.0, 0.09, 0.095, 0.105, 1.0)
    pat_bg.add_color_stop_rgba(1.0, 0.04, 0.042, 0.05, 1.0)
    ctx.set_source(pat_bg)
    ctx.paint()

    # Date line: "2010/07/01  星期四" in bright sky blue (#6BB5FF)
    ctx.select_font_face("Microsoft YaHei", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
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

    # Big time "00:08" with yellow-green top -> warm golden-orange bottom gradient
    ctx.select_font_face("FreeSans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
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
