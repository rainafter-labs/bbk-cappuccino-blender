#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""导出桌面端使用的 GLB 与资源清单。"""

import sys
from pathlib import Path

# Blender 后台执行脚本时不会自动加入脚本所在目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

from i518.export.pipeline import main

if __name__ == "__main__":
    main()
