#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""后台构建两款 i518 并打包纹理。"""

import sys
from pathlib import Path

# Blender 后台执行脚本时不会自动加入脚本所在目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

from i518.assembly import build_all

if __name__ == "__main__":
    build_all()
