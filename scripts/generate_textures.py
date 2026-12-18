#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""重新绘制整套机身纹理。"""

import sys
from pathlib import Path

# Blender 后台执行脚本时不会自动加入脚本所在目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import os

from i518.paths import FONT_DIR

# 在首次加载 Cairo 前指定字体目录，防止不同主机回退到其他字体。
os.environ["FONTCONFIG_FILE"] = str(FONT_DIR / "fonts.conf")

from i518.paths import TEX_DIR
from i518.textures.back import generate_back_textures
from i518.textures.keypad import generate_keypad_textures
from i518.textures.logos import generate_front_logo
from i518.textures.navigation import generate_nav_textures
from i518.textures.screen import generate_screen_textures

if __name__ == "__main__":
    os.makedirs(TEX_DIR, exist_ok=True)
    generate_front_logo()
    generate_keypad_textures()
    generate_nav_textures()
    generate_back_textures()
    generate_screen_textures()
    print("All textures generated successfully.")
