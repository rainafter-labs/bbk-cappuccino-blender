#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""渲染并同步外观验证图。"""

import sys
from pathlib import Path

# Blender 后台执行脚本时不会自动加入脚本所在目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import os

from i518.paths import VAL_DIR
from i518.validation.comparison import compose_all_sheets, sync_docs_assets
from i518.validation.views import render_validation_views

if __name__ == "__main__":
    VAL_DIR.mkdir(exist_ok=True)
    samples = int(os.environ.get("BBK_VALIDATION_SAMPLES", "64"))
    render_validation_views(samples=samples)
    compose_all_sheets()
    sync_docs_assets()
