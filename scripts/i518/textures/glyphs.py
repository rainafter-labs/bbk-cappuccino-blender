# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""以毫米绘制 i518 键盘丝印，轮廓取自细节图 1、8 和黑色 1。"""

import cairo

# 笔画中心线以 10 × 10 为单位。保留 1 的短斜肩、4 的出头和 7 的平顶。
DIGITS = {
    "1": "3,1.4 7,0 7,10",
    "2": "0,0 10,0 10,5 0,5 0,10 10,10",
    "3": "0,0 10,0 10,10 0,10;0,5 10,5",
    "4": "0,0 0,5 10,5;10,0 10,10",
    "5": "10,0 0,0 0,5 10,5 10,10 0,10",
    "6": "10,0 0,0 0,10 10,10 10,5 0,5",
    "7": "0,0 10,0 10,10",
    "8": "0,0 10,0 10,10 0,10 Z;0,5 10,5",
    "9": "0,10 10,10 10,0 0,0 0,5 10,5",
    "0": "0,0 10,0 10,10 0,10 Z",
    "*": "5,0 5,10;0,2.5 10,7.5;0,7.5 10,2.5",
    "#": "4,0 1.7,10;8.3,0 6,10;0,3.3 10,3.3;0,6.7 10,6.7",
}

# 小字中的 O、D、Q 都保留方形内孔，窄字 I 单独设定字宽。
LETTERS = {
    "A": "0,10 4.5,0 5.5,0 10,10;2,6 8,6",
    "B": "0,0 9,0 10,1 10,4 9,5 0,5 9,5 10,6 10,9 9,10 0,10 Z",
    "C": "10,2 10,0 0,0 0,10 10,10 10,8",
    "D": "0,0 8,0 10,2 10,8 8,10 0,10 Z",
    "E": "10,0 0,0 0,10 10,10;0,5 8,5",
    "F": "10,0 0,0 0,10;0,5 8,5",
    "G": "10,2 10,0 0,0 0,10 10,10 10,5 6,5",
    "H": "0,0 0,10;10,0 10,10;0,5 10,5",
    "I": "0,0 0,10",
    "J": "10,0 10,10 0,10 0,7",
    "K": "0,0 0,10;10,0 0,6;4,4 10,10",
    "L": "0,0 0,10 10,10",
    "M": "0,10 0,0 5,6 10,0 10,10",
    "N": "0,10 0,0 10,10 10,0",
    "O": "0,0 10,0 10,10 0,10 Z",
    "P": "0,10 0,0 10,0 10,5.5 0,5.5",
    "Q": "0,0 10,0 10,10 0,10 Z;6,7 9,13",
    "R": "0,10 0,0 10,0 10,5 0,5;5,5 10,10",
    "S": "10,0 0,0 0,5 10,5 10,10 0,10",
    "T": "0,0 10,0;5,0 5,10",
    "U": "0,0 0,10 10,10 10,0",
    "V": "0,0 5,10 10,0",
    "W": "0,0 2,10 5,4 8,10 10,0",
    "X": "0,0 10,10;0,10 10,0",
    "Y": "0,0 5,5 10,0;5,5 5,10",
    "Z": "0,0 10,0 0,10 10,10",
}


def _stroke(ctx, paths, width, height, weight, slant):
    # 只变换坐标，保留毫米线宽。对 Cairo 画布做非等比缩放会让竖笔变粗。
    ctx.set_line_width(weight)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_SQUARE)
    for path in paths.split(";"):
        for i, point in enumerate(path.split()):
            if point == "Z":
                ctx.close_path()
                continue
            x, y = map(float, point.split(","))
            (ctx.line_to if i else ctx.move_to)(
                width * x / 10 + slant * height * (1 - y / 10), height * y / 10
            )
    ctx.stroke()


def draw_digit(ctx, digit):
    # 主数字比右侧字母高，底边也略高。斜切后仍须留出键帽边缘的折射区。
    width = {"1": 0.70, "*": 1.84, "#": 1.82, "0": 2.39}.get(digit, 2.57)
    height = 2.02 if digit in "*#" else 1.54
    ctx.save()
    ctx.translate(-2.78 - width / 2, -height / 2 - 0.13)
    _stroke(ctx, DIGITS[digit], width, height, 0.32 if digit != "#" else 0.37,
            0.08 if digit in "*#" else 0.225)
    ctx.restore()


def draw_letters(ctx, text, left, span):
    widths = [0 if ch == "I" else 1.23 if ch in "MW" else 1 for ch in text]
    gap = 0.37
    unit = (span - gap * (len(text) - 1)) / sum(widths)
    ctx.save()
    ctx.translate(left, -0.28)
    for ch, width in zip(text, widths):
        _stroke(ctx, LETTERS[ch], unit * width, 0.93, 0.168, 0.21)
        ctx.translate(unit * width + gap, 0)
    ctx.restore()
