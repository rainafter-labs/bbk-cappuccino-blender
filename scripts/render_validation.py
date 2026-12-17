#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""Render multi-angle Cycles CUDA GPU v2 views and build comparison boards against details/."""

import os
import shutil
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
VAL_DIR = BASE_DIR / "validation"
REF_DIR = BASE_DIR / "assets" / "references"
DET_DIR = REF_DIR / "details"
FONT_DIR = BASE_DIR / "assets" / "fonts"
DOCS_ASSETS_DIR = BASE_DIR / "docs" / "assets"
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
os.makedirs(VAL_DIR, exist_ok=True)


def _aim_camera(cam_obj, loc: tuple, target: tuple, lens: float = 85.0, up_hint: tuple = None):
    """Orient camera with explicit orthonormal basis and optional rolled up_hint for diagonal macro framing."""
    cam_obj.location = Vector(loc)
    cam_obj.data.lens = lens
    fwd = (Vector(target) - cam_obj.location).normalized()
    if up_hint is not None:
        uh = Vector(up_hint).normalized()
    else:
        uh = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.85 else Vector((0.0, 1.0, 0.0))
    right = fwd.cross(uh).normalized()
    up = right.cross(fwd).normalized()
    rot_mat = Matrix((right, up, -fwd)).transposed()
    cam_obj.rotation_euler = rot_mat.to_euler()


def _configure_render_device(scene) -> None:
    """根据运行环境选择可用的 Cycles 计算设备（无兼容 GPU 或设了 CUDA_VISIBLE_DEVICES="" 时自动切回 CPU）。"""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if os.environ.get("CUDA_VISIBLE_DEVICES", None) == "":
        scene.cycles.device = "CPU"
        return
    for dev_type in ("OPTIX", "CUDA", "NONE"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type != "CPU" for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                scene.cycles.device = "GPU"
                return
        except Exception:
            continue
    scene.cycles.device = "CPU"


def render_validation_views(samples: int = 64, *, shots: set[str] | None = None):
    scene = bpy.context.scene
    _configure_render_device(scene)
    orig_cam = scene.camera
    orig_rx = scene.render.resolution_x
    orig_ry = scene.render.resolution_y
    orig_samples = scene.cycles.samples
    orig_denoise = scene.cycles.use_denoising

    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.new("_ValCam")
    cam_data.clip_start = 0.004
    cam_data.clip_end = 5.0
    cam = bpy.data.objects.new("_ValCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    bot_light_data = bpy.data.lights.new("_ValBotFill", "AREA")
    bot_light_data.shape = "RECTANGLE"
    bot_light_data.size = 0.35
    bot_light_data.size_y = 0.35
    bot_light_data.energy = 3.2
    bot_light = bpy.data.objects.new("_ValBotFill", bot_light_data)
    bot_light.location = (-0.12, 0.14, -0.22)
    bot_light.rotation_euler = (Vector((0.034, 0.002, 0.0)) - bot_light.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(bot_light)
    bot_light.hide_render = True

    col_w = bpy.data.collections["BBK_i518_White"]
    col_b = bpy.data.collections["BBK_i518_Black"]
    floor = bpy.data.objects.get("Studio_Backdrop")

    def render_shot(filename: str, res: tuple, loc: tuple, target: tuple, lens: float = 85.0,
                    show_w: bool = True, show_b: bool = True, show_floor: bool = True,
                    bot_fill: bool = False, up_hint: tuple = None, dark_bg: bool = False):
        if shots is not None and filename not in shots:
            return
        col_w.hide_render = not show_w
        col_b.hide_render = not show_b
        if floor:
            floor.hide_render = not show_floor
        bot_light.hide_render = not bot_fill
        bg_node = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None) if scene.world else None
        orig_bg_col = tuple(bg_node.inputs["Color"].default_value) if bg_node else None
        orig_bg_str = bg_node.inputs["Strength"].default_value if bg_node else None
        if dark_bg and bg_node:
            bg_node.inputs["Color"].default_value = (0.01, 0.01, 0.01, 1.0)
            bg_node.inputs["Strength"].default_value = 0.25
        scene.render.resolution_x, scene.render.resolution_y = res
        _aim_camera(cam, loc, target, lens=lens, up_hint=up_hint)
        scene.render.filepath = str(VAL_DIR / filename)
        bpy.ops.render.render(write_still=True)
        if dark_bg and bg_node:
            bg_node.inputs["Color"].default_value = orig_bg_col
            bg_node.inputs["Strength"].default_value = orig_bg_str

    # Orthographic / studio single colorway shots
    for variant, ox, sw, sb in [("white", 0.0, True, False), ("black", 0.068, False, True)]:
        render_shot(f"{variant}_front.png", (760, 1080), (ox, -0.31, 0.0565), (ox, 0.0, 0.0565), 85.0, sw, sb, True, False)
        render_shot(f"{variant}_back.png", (760, 1080), (ox, +0.31, 0.0565), (ox, 0.0, 0.0565), 85.0, sw, sb, True, False)
        render_shot(f"{variant}_right.png", (620, 1080), (ox + 0.30, 0.0, 0.0565), (ox, 0.0, 0.0565), 85.0, sw, sb, True, False)
        render_shot(f"{variant}_bottom.png", (960, 680), (ox, +0.010, -0.118), (ox, 0.000, 0.0), 100.0, sw, sb, False, True)
        # Oblique keypad + unified softkey crystal cap macro matching details/8.jpg!
        render_shot(
            f"{variant}_keypad_macro.png", (900, 675),
            (ox - 0.036, -0.072, -0.002), (ox + 0.001, -0.0068, 0.0245),
            lens=72.0, show_w=sw, show_b=sb, show_floor=False, bot_fill=True,
            up_hint=(-0.48, 0.20, 0.85),
        )
        # 正视核对内环与镜筒比例，斜视检查三片镜组的遮挡和视差。
        render_shot(
            f"{variant}_camera_front_macro.png", (900, 675),
            (ox + 0.00125, +0.060, 0.08795), (ox + 0.00125, +0.0068, 0.08795),
            lens=90.0, show_w=sw, show_b=sb, show_floor=False, bot_fill=False,
        )
        render_shot(
            f"{variant}_camera_macro.png", (900, 675),
            (ox + 0.026, +0.056, 0.095), (ox + 0.00125, +0.0068, 0.08795),
            lens=90.0, show_w=sw, show_b=sb, show_floor=False, bot_fill=False,
        )
        render_shot(
            f"{variant}_camera_side_macro.png", (900, 675),
            (ox - 0.045, +0.036, 0.093), (ox + 0.00125, +0.0068, 0.08795),
            lens=90.0, show_w=sw, show_b=sb, show_floor=False, bot_fill=False,
        )

    # Low-angle dual rear bottom closeup verifying flush conformal U-bay & smooth 3.5mm arch
    render_shot(
        "dual_back_bottom_check.png", (1200, 720),
        (0.034, +0.105, +0.014), (0.034, +0.003, +0.008),
        lens=85.0, show_w=True, show_b=True, show_floor=True, bot_fill=True,
    )

    # White left (-X) dark-backdrop side profile matching details/3.jpg!
    render_shot(
        "white_left_profile.png", (760, 1080),
        (-0.30, 0.0, 0.0565), (0.0, 0.0, 0.0565),
        lens=85.0, show_w=True, show_b=False, show_floor=False, bot_fill=False, dark_bg=True,
    )

    # Detail angle shots for White matching details/4.jpg, 5.jpg, 9.jpg!
    render_shot(
        "white_screen_angle.png", (900, 675),
        (-0.095, -0.155, -0.025), (0.000, 0.0, 0.056),
        lens=68.0, show_w=True, show_b=False, show_floor=False, bot_fill=True,
        up_hint=(0.52, 0.35, 0.78),
    )
    render_shot(
        "white_bottom_front34.png", (840, 630),
        (-0.055, -0.055, -0.072), (0.001, 0.0, 0.012),
        lens=75.0, show_w=True, show_b=False, show_floor=False, bot_fill=True,
        up_hint=(-0.18, 0.25, 0.95),
    )
    render_shot(
        "white_back_bottom34.png", (900, 675),
        (-0.095, +0.165, -0.095), (0.000, +0.002, 0.050),
        lens=78.0, show_w=True, show_b=False, show_floor=False, bot_fill=True,
        up_hint=(0.48, 0.12, 0.87),
    )

    # Dual hero 3/4 renders (front & back)
    render_shot("hero_dual_front.png", (1200, 900), (0.145, -0.29, 0.110), (0.034, 0.0, 0.056), 85.0, True, True, True, False)
    render_shot("hero_dual_back.png", (1200, 900), (-0.075, +0.29, 0.110), (0.034, 0.0, 0.056), 85.0, True, True, True, False)

    # Restore scene state
    col_w.hide_render = False
    col_b.hide_render = False
    if floor:
        floor.hide_render = False
    scene.camera = orig_cam
    scene.render.resolution_x = orig_rx
    scene.render.resolution_y = orig_ry
    scene.cycles.samples = orig_samples
    scene.cycles.use_denoising = orig_denoise
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.objects.remove(bot_light, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    bpy.data.lights.remove(bot_light_data)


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


if __name__ == "__main__":
    samples = int(os.environ.get("BBK_VALIDATION_SAMPLES", "64"))
    render_validation_views(samples=samples)
    compose_all_sheets()
    sync_docs_assets()
