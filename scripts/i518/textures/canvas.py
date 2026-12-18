# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""使用项目自带字体，避免主机字体回退改变字印的宽度。"""

import cairo


def _surface_to_png(surface: cairo.ImageSurface, path: str) -> None:
    surface.flush()
    surface.write_to_png(path)
    print(f"Wrote {path} ({surface.get_width()}x{surface.get_height()})")
