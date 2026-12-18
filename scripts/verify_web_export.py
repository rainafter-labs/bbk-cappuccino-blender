#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""校验 Web 资源包。"""

import sys
from pathlib import Path

# Blender 后台执行脚本时不会自动加入脚本所在目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse

from i518.validation.contract import verify_export


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify BBK i518 web export GLB, manifest, and zip")
    parser.add_argument("--dir", default="dist/web", help="Exported bundle directory")
    parser.add_argument("--zip", default=None, help="Exported zip archive path")
    parser.add_argument("--sums", default=None, help="SHA256SUMS path")
    parser.add_argument("--blend", default="i518.blend", help="Source i518.blend path for hash verification")
    args = parser.parse_args()

    out_dir = Path(args.dir)
    zip_path = Path(args.zip) if args.zip else None
    sums_path = Path(args.sums) if args.sums else None
    blend_path = Path(args.blend) if args.blend else None
    verify_export(out_dir, zip_path, sums_path, blend_path)


if __name__ == "__main__":
    main()
