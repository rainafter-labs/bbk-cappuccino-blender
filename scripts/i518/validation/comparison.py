# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""按相同视角组织实机对照板与文档预览。"""

from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont
from pathlib import Path
import os
import shutil

from i518.paths import DOCS_ASSETS_DIR, FONT_DIR, REF_DIR, VAL_DIR


DET_DIR = REF_DIR / "details"
README_PREVIEW_IMAGES = [
    "hero_dual_front.png",
    "hero_dual_back.png",
    "white_front.png",
    "black_front.png",
    "white_keypad_macro.png",
    "black_keypad_macro.png",
    "white_bottom.png",
    "dual_back_bottom_check.png",
]
def _fit_panel(img: Image.Image, target_w: int, target_h: int, bg=(24, 25, 28)) -> Image.Image:
    im = img.convert("RGB")
    scale = min(target_w / im.width, target_h / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), bg)
    canvas.paste(im_r, ((target_w - nw) // 2, (target_h - nh) // 2))
    return canvas


def _load_font(size: int):
    for fp in [FONT_DIR / "NotoSansSC-Bold.otf", FONT_DIR / "LiberationSans-Bold.ttf"]:
        if fp.exists():
            try:
                return ImageFont.truetype(str(fp), size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_comparison_sheet(panels: list, cols: int, out_name: str, cell_w: int = 520, cell_h: int = 680, title: str = ""):
    """Compose labeled side-by-side comparison board."""
    missing = [p for _, p, _ in panels if not Path(p).exists()]
    if missing:
        print(f"Skipping {out_name}: missing {len(missing)} input image(s)")
        return
    rows = (len(panels) + cols - 1) // cols
    hdr_h = 48 if title else 12
    lbl_h = 34
    pad = 14
    W = cols * cell_w + (cols + 1) * pad
    H = hdr_h + rows * (cell_h + lbl_h + pad) + pad
    board = Image.new("RGB", (W, H), (22, 23, 27))
    draw = ImageDraw.Draw(board)
    f_title = _load_font(22)
    f_lbl = _load_font(16)

    if title:
        draw.text((pad, 12), title, fill=(235, 237, 240), font=f_title)

    for idx, (label, path, rot_deg) in enumerate(panels):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + r * (cell_h + lbl_h + pad)
        im = Image.open(path)
        if rot_deg != 0:
            im = im.rotate(rot_deg, expand=True)
        panel = _fit_panel(im, cell_w, cell_h)
        board.paste(panel, (x0, y0))
        draw.rectangle([x0, y0 + cell_h, x0 + cell_w, y0 + cell_h + lbl_h], fill=(35, 37, 43))
        draw.text((x0 + 10, y0 + cell_h + 7), label, fill=(220, 224, 230), font=f_lbl)

    out_path = os.path.join(VAL_DIR, out_name)
    board.save(out_path)
    print(f"Saved comparison sheet: {out_path}")


def compose_all_sheets():
    build_comparison_sheet(
        [
            ("REF White Front (details/1.jpg)", str(DET_DIR / "1.jpg"), 0),
            ("RENDER White Front (85mm)", str(VAL_DIR / "white_front.png"), 0),
            ("REF Black Front (black/11.webp)", str(REF_DIR / "black" / "11.webp"), 0),
            ("RENDER Black Front (85mm)", str(VAL_DIR / "black_front.png"), 0),
        ],
        cols=4,
        out_name="compare_front_detail.png",
        cell_w=460,
        cell_h=640,
        title="BBK i518 v2 Front Proportions (Screen > Keypad): Reference vs Cycles Renders",
    )

    build_comparison_sheet(
        [
            ("REF White Back (details/2.jpg)", str(DET_DIR / "2.jpg"), 0),
            ("RENDER White Back (85mm)", str(VAL_DIR / "white_back.png"), 0),
            ("REF Black Back (black/2.webp)", str(REF_DIR / "black" / "2.webp"), 0),
            ("RENDER Black Back (85mm)", str(VAL_DIR / "black_back.png"), 0),
        ],
        cols=4,
        out_name="compare_back_detail.png",
        cell_w=460,
        cell_h=640,
        title="BBK i518 v2 Rear Validation (Cam/Speaker/2.0/SRS Swirl): Reference vs Cycles",
    )

    build_comparison_sheet(
        [
            ("REF Crystal Keypad & Unified Softkeys (details/8.jpg)", str(DET_DIR / "8.jpg"), 0),
            ("RENDER White Crystal Keypad Macro", str(VAL_DIR / "white_keypad_macro.png"), 0),
            ("RENDER Black Crystal Keypad Macro", str(VAL_DIR / "black_keypad_macro.png"), 0),
        ],
        cols=3,
        out_name="compare_keypad_macro.png",
        cell_w=580,
        cell_h=450,
        title="BBK i518 v2 Crystal Keycaps, Unified Softkeys & Ink Typography Validation",
    )

    build_comparison_sheet(
        [
            ("REF Side Protruding Keys (details/3.jpg)", str(DET_DIR / "3.jpg"), 0),
            ("RENDER White Left Profile (-X Tight Seams)", str(VAL_DIR / "white_left_profile.png"), 0),
            ("REF Non-Laminated Screen (white/18.webp)", str(REF_DIR / "white" / "18.webp"), 0),
            ("RENDER White Non-Laminated Screen", str(VAL_DIR / "white_screen_angle.png"), 0),
        ],
        cols=4,
        out_name="compare_screen_side.png",
        cell_w=460,
        cell_h=540,
        title="BBK i518 v3 Side Key Relief, Tight Seams & Non-Laminated Recessed Screen",
    )

    build_comparison_sheet(
        [
            ("REF White Bottom (white/8.webp)", str(REF_DIR / "white" / "8.webp"), -90),
            ("RENDER White Straight Bottom (Z=0)", str(VAL_DIR / "white_bottom.png"), 0),
            ("REF Black Bottom (black/6.webp)", str(REF_DIR / "black" / "6.webp"), 0),
            ("RENDER Black Straight Bottom (Z=0)", str(VAL_DIR / "black_bottom.png"), 0),
            ("REF Bottom Port Profile (details/5.jpg)", str(DET_DIR / "5.jpg"), 0),
            ("RENDER White Bottom 3/4 Front", str(VAL_DIR / "white_bottom_front34.png"), 0),
            ("REF Rear Bottom U-Bay (details/9.jpg)", str(DET_DIR / "9.jpg"), 0),
            ("RENDER White Rear-Bottom 3/4", str(VAL_DIR / "white_back_bottom34.png"), 0),
        ],
        cols=4,
        out_name="compare_bottom_detail.png",
        cell_w=460,
        cell_h=380,
        title="BBK i518 v3 Bottom Charging, Conformal 3.5mm Arch & Midframe Notches",
    )

    build_comparison_sheet(
        [
            ("REF White Camera (details/9.jpg)", str(DET_DIR / "9.jpg"), 0),
            ("RENDER White Camera Oblique Macro", str(VAL_DIR / "white_camera_macro.png"), 0),
            ("REF Black Camera (black/2.webp)", str(REF_DIR / "black" / "2.webp"), 0),
            ("RENDER Black Camera Oblique Macro", str(VAL_DIR / "black_camera_macro.png"), 0),
        ],
        cols=4,
        out_name="compare_camera_macro.png",
        cell_w=460,
        cell_h=450,
        title="BBK i518 Rear Camera Protrusion, Cover Glass & Deep Lens Stack Validation",
    )

    build_comparison_sheet(
        [
            ("Dual Hero 3/4 Front (White + Black)", os.path.join(VAL_DIR, "hero_dual_front.png"), 0),
            ("Dual Hero 3/4 Rear (White + Black)", os.path.join(VAL_DIR, "hero_dual_back.png"), 0),
        ],
        cols=2,
        out_name="hero_showcase.png",
        cell_w=820,
        cell_h=620,
        title="BBK i518 v2 Dual Colorway Studio Showcase (Cycles GPU)",
    )


def sync_docs_assets():
    """Copy the README preview renders into docs/assets/."""
    DOCS_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for filename in README_PREVIEW_IMAGES:
        src = VAL_DIR / filename
        if src.exists():
            shutil.copy2(src, DOCS_ASSETS_DIR / filename)
    print(f"Synced {len(README_PREVIEW_IMAGES)} preview images to {DOCS_ASSETS_DIR}")
