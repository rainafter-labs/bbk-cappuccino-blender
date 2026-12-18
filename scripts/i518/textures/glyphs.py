# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""键盘数字与笔画字形。"""

import math

import cairo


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
