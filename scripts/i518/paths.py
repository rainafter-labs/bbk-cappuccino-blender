# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""统一解析仓库资源路径，后台运行时工作目录可能位于其他仓库。"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TEX_DIR = str(REPO_ROOT / "textures")
FONT_DIR = REPO_ROOT / "assets" / "fonts"
REF_DIR = REPO_ROOT / "assets" / "references"
VAL_DIR = REPO_ROOT / "validation"
DOCS_ASSETS_DIR = REPO_ROOT / "docs" / "assets"
BLEND_FILE = REPO_ROOT / "i518.blend"
