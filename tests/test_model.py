# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""不依赖 Blender，检查曲面边界、接口轮廓和最终 PNG 的实际覆盖范围。"""

import math
import sys
import unittest
from itertools import pairwise
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from i518 import dimensions as d
from i518.geometry.profiles import back_surface_y, micro_usb_2d
from i518.paths import TEX_DIR


class ShellTest(unittest.TestCase):
    def test_envelope_and_rolloff(self):
        center = (d.H + d.Z_SHELL_BOT) / 2
        self.assertAlmostEqual(back_surface_y(0, center), d.Y_BACK_CREST)
        for x, dz in [(d.HALF_W, 0), (0, center - d.Z_SHELL_BOT)]:
            section = [back_surface_y(t * x / 256, center + t * dz / 256) for t in range(257)]
            self.assertAlmostEqual(section[-1], d.Y_BACK_BASE, delta=1e-9)
            self.assertTrue(all(a >= b for a, b in pairwise(section)))
            self.assertGreater(section[128], d.Y_BACK_CREST - 0.15 * d.MM)

    def test_round_corners_meet_frame(self):
        for i in range(91):
            angle = math.radians(i)
            x = d.HALF_W - d.R_CORNER * (1 - math.cos(angle))
            z = d.Z_SHELL_BOT + d.R_CORNER * (1 - math.sin(angle))
            for px in (x, -x):
                for pz in (z, d.H + d.Z_SHELL_BOT - z):
                    self.assertAlmostEqual(back_surface_y(px, pz), d.Y_BACK_BASE, delta=1e-9)

    def test_corner_slope_through_arc_center(self):
        # 沿多个方向穿过圆角的圆心，检查两侧的切线，避免角平分线处出现折痕。
        step = 0.01 * d.MM
        for sx in (-1, 1):
            for sz in (-1, 1):
                x = sx * (d.HALF_W - d.R_CORNER)
                z = d.H - d.R_CORNER if sz > 0 else d.Z_SHELL_BOT + d.R_CORNER
                center = back_surface_y(x, z)
                for angle in range(0, 180, 15):
                    dx = step * math.cos(math.radians(angle))
                    dz = step * math.sin(math.radians(angle))
                    left = (center - back_surface_y(x - dx, z - dz)) / step
                    right = (back_surface_y(x + dx, z + dz) - center) / step
                    self.assertAlmostEqual(left, right, delta=0.01)

    def test_usb_sleeve_inside_frame_cut(self):
        def profile(clearance):
            return micro_usb_2d(d.USB_X, d.USB_Y, d.USB_W + clearance, d.USB_H + clearance)

        cut = profile(0.06 * d.MM)
        for contour in (cut, profile(0), profile(-0.68 * d.MM)):
            self.assertEqual(len(contour), len(cut))
            # 逆时针的凸轮廓才能逐环连接，底侧还要为金属中框留出连续的窄边。
            self.assertGreater(min(y for x, y in contour), d.Y_MID_FRONT + d.MM)
            for i, (x, y) in enumerate(contour):
                x0, y0 = contour[i - 1]
                x1, y1 = contour[(i + 1) % len(contour)]
                self.assertGreater((x - x0) * (y1 - y) - (y - y0) * (x1 - x), 0)
        for x, y in profile(0):
            for i, (x1, y1) in enumerate(cut):
                x0, y0 = cut[i - 1]
                self.assertGreater((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0), 0)


def mask(name, variant):
    with Image.open(Path(TEX_DIR) / f"T_i518_{name}_{variant}.png") as image:
        return image.getchannel("A")


class PrintTest(unittest.TestCase):
    def test_input_strokes_and_zero_icon(self):
        image = mask("Keypad", "White")
        ppm = image.width / (d.KP_W / d.MM)

        def mark(row, column, left, top, right, bottom):
            cx = image.width / 2 + sum(d.KEY_COLUMNS[column]) / (2 * d.MM) * ppm
            cy = image.height / 2 + (d.KP_CZ - sum(d.KEY_ROWS[row]) / 2) / d.MM * ppm
            return image.crop((cx + left * ppm, cy + top * ppm, cx + right * ppm, cy + bottom * ppm))

        # 横的收笔比中段粗，撇的末端收尖。直接检查打包前的像素覆盖宽度。
        horizontal = mark(0, 0, 0.7, -0.5, 2.5, 0.5)
        falling = mark(0, 2, 3.5, -0.5, 4.7, 0.8)
        def ink_at(glyph, fraction):
            x = round(glyph.width * fraction)
            return sum(glyph.getpixel((x, y)) for y in range(glyph.height))

        for glyph, thick, thin in ((horizontal, 0.90, 0.50), (falling.rotate(90, expand=True), 0.21, 0.86)):
            glyph = glyph.crop(glyph.getbbox())
            self.assertGreater(ink_at(glyph, thin), 0)
            self.assertGreater(ink_at(glyph, thick), 1.35 * ink_at(glyph, thin))

        sizes = []
        for y in (-0.9, 0.05):
            for x in (0.55, 1.54):
                square = mark(3, 1, x, y, x + 0.98, y + 0.94)
                self.assertIsNotNone(square.getbbox())
                box = square.crop(square.getbbox())
                self.assertAlmostEqual(box.width, box.height, delta=1)
                self.assertEqual(box.getpixel((box.width // 2, box.height // 2)), 0)
                sizes.append(box.width)
        self.assertGreater(sizes[0], 1.2 * max(sizes[1:]))
        self.assertLessEqual(max(sizes[1:]) - min(sizes[1:]), 1)

    def test_key_faces_have_clear_margins(self):
        image = mask("Keypad", "White")
        self.assertIsNone(ImageChops.difference(image, mask("Keypad", "Black")).getbbox())
        for z0, z1 in d.KEY_ROWS:
            for x0, x1 in d.KEY_COLUMNS:
                left, right = [round((0.5 + x / d.KP_W) * image.width) for x in (x0, x1)]
                top, bottom = [round((0.5 + (d.KP_CZ - z) / d.KP_H) * image.height) for z in (z1, z0)]
                tile = image.crop((left, top, right, bottom))
                # 主数字和右侧辅助字印都要有内容，且不能伸进横向饰条的切槽。
                for a, b in ((0, tile.width // 2), (tile.width // 2, tile.width)):
                    self.assertIsNotNone(tile.crop((a, 0, b, tile.height)).getbbox())
                _, y0, _, y1 = tile.getbbox()
                self.assertGreater(min(y0, tile.height - y1), tile.height * 0.15)

    def test_rear_print_physical_extent(self):
        for variant in ("White", "Black"):
            image = mask("BackGraphic", variant)
            lettering = image.crop((0, 0, image.width, image.height * 3 // 4))
            x0, y0, x1, y1 = lettering.getbbox()
            self.assertAlmostEqual((y1 - y0) / image.height, 0.204, delta=0.003)
            self.assertAlmostEqual((x0 + x1) / (2 * image.width), 0.495, delta=0.005)


if __name__ == "__main__":
    unittest.main()
