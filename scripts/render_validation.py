#!/usr/bin/env python3
"""Render multi-angle Cycles CUDA GPU views and build side-by-side validation sheets."""

import os
import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VAL_DIR = os.path.join(BASE_DIR, "validation")
REF_DIR = "/home/IceTeacher/Downloads/Temp/BBK-i518/图片素材"
os.makedirs(VAL_DIR, exist_ok=True)


def _aim_camera(cam_obj, loc: tuple, target: tuple, lens: float = 85.0):
    """Orient camera with explicit orthonormal basis so horizontal shots keep +Z up and top/bottom keep +Y up."""
    cam_obj.location = Vector(loc)
    cam_obj.data.lens = lens
    fwd = (Vector(target) - cam_obj.location).normalized()
    up_hint = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.85 else Vector((0.0, 1.0, 0.0))
    right = fwd.cross(up_hint).normalized()
    up = right.cross(fwd).normalized()
    # Camera local axes in columns: X=right, Y=up, Z=-fwd
    rot_mat = Matrix((right, up, -fwd)).transposed()
    cam_obj.rotation_euler = rot_mat.to_euler()


def render_validation_views(samples: int = 64):
    scene = bpy.context.scene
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

    # Temporary camera and bottom fill light
    cam_data = bpy.data.cameras.new("_ValCam")
    cam_data.clip_start = 0.005
    cam_data.clip_end = 5.0
    cam = bpy.data.objects.new("_ValCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    bot_light_data = bpy.data.lights.new("_ValBotFill", "AREA")
    bot_light_data.shape = "RECTANGLE"
    bot_light_data.size = 0.30
    bot_light_data.size_y = 0.30
    bot_light_data.energy = 2.0
    bot_light = bpy.data.objects.new("_ValBotFill", bot_light_data)
    bot_light.location = (-0.20, -0.22, -0.18)
    bot_light.rotation_euler = (Vector((0.034, 0.0, 0.0)) - bot_light.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(bot_light)
    bot_light.hide_render = True

    col_w = bpy.data.collections["BBK_i518_White"]
    col_b = bpy.data.collections["BBK_i518_Black"]
    floor = bpy.data.objects.get("Studio_Backdrop")

    def render_shot(filename: str, res: tuple, loc: tuple, target: tuple, lens: float = 85.0,
                    show_w: bool = True, show_b: bool = True, show_floor: bool = True, bot_fill: bool = False):
        col_w.hide_render = not show_w
        col_b.hide_render = not show_b
        if floor:
            floor.hide_render = not show_floor
        bot_light.hide_render = not bot_fill
        scene.render.resolution_x, scene.render.resolution_y = res
        _aim_camera(cam, loc, target, lens=lens)
        # For pure top/bottom views, orient Z-rotation cleanly so phone long axis or width reads horizontally/vertically
        if abs(loc[2] - target[2]) > 0.12 and abs(loc[0] - target[0]) < 0.01 and abs(loc[1] - target[1]) < 0.01:
            pass
        scene.render.filepath = os.path.join(VAL_DIR, filename)
        bpy.ops.render.render(write_still=True)

    # Single phone shots (White centered at X=0.0, Black centered at X=0.068)
    for variant, ox, sw, sb in [("white", 0.0, True, False), ("black", 0.068, False, True)]:
        render_shot(f"{variant}_front.png", (760, 1080), (ox, -0.31, 0.0565), (ox, 0.0, 0.0565), 85.0, sw, sb, True, False)
        render_shot(f"{variant}_back.png", (760, 1080), (ox, +0.31, 0.0565), (ox, 0.0, 0.0565), 85.0, sw, sb, True, False)
        render_shot(f"{variant}_right.png", (620, 1080), (ox + 0.30, 0.0, 0.0565), (ox, 0.0, 0.0565), 85.0, sw, sb, True, False)
        # Top view slightly angled from front (-Y) so top edge + back pebble shoulder read cleanly
        render_shot(f"{variant}_top.png", (840, 630), (ox, -0.025, 0.235), (ox, 0.001, 0.110), 95.0, sw, sb, True, False)
        # Bottom port closeup slightly angled from back (+Y) to avoid front-glass glare and match 17.webp / 6.webp
        render_shot(f"{variant}_bottom.png", (960, 680), (ox, +0.022, -0.140), (ox, 0.0, 0.0), 100.0, sw, sb, False, True)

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
    for fp in [
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/TTF/LiberationSans-Bold.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_comparison_sheet(panels: list, cols: int, out_name: str, cell_w: int = 520, cell_h: int = 680, title: str = ""):
    """Compose labeled side-by-side comparison board."""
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
            ("REF White Front (2.webp)", os.path.join(REF_DIR, "白色", "2.webp"), 0),
            ("RENDER White Front (85mm)", os.path.join(VAL_DIR, "white_front.png"), 0),
            ("REF Black Front (11.webp)", os.path.join(REF_DIR, "黑色", "11.webp"), 0),
            ("RENDER Black Front (85mm)", os.path.join(VAL_DIR, "black_front.png"), 0),
        ],
        cols=4,
        out_name="compare_front.png",
        cell_w=460,
        cell_h=640,
        title="BBK i518 Front Validation: Reference Photos vs Cycles Renders",
    )

    build_comparison_sheet(
        [
            ("REF White Back (3.webp)", os.path.join(REF_DIR, "白色", "3.webp"), 0),
            ("RENDER White Back (85mm)", os.path.join(VAL_DIR, "white_back.png"), 0),
            ("REF Black Back (2.webp)", os.path.join(REF_DIR, "黑色", "2.webp"), 0),
            ("RENDER Black Back (85mm)", os.path.join(VAL_DIR, "black_back.png"), 0),
        ],
        cols=4,
        out_name="compare_back.png",
        cell_w=460,
        cell_h=640,
        title="BBK i518 Rear Validation: Reference Photos vs Cycles Renders",
    )

    build_comparison_sheet(
        [
            ("REF White Side (7.webp)", os.path.join(REF_DIR, "白色", "7.webp"), 0),
            ("RENDER White Side (+X)", os.path.join(VAL_DIR, "white_right.png"), 0),
            ("REF White Top (6.webp)", os.path.join(REF_DIR, "白色", "6.webp"), 0),
            ("RENDER White Top (+Z)", os.path.join(VAL_DIR, "white_top.png"), 0),
            ("REF Black Side (3.webp)", os.path.join(REF_DIR, "黑色", "3.webp"), 0),
            ("RENDER Black Side (+X)", os.path.join(VAL_DIR, "black_right.png"), 0),
            ("REF Black Top (5.webp)", os.path.join(REF_DIR, "黑色", "5.webp"), 0),
            ("RENDER Black Top (+Z)", os.path.join(VAL_DIR, "black_top.png"), 0),
        ],
        cols=4,
        out_name="compare_profiles.png",
        cell_w=440,
        cell_h=520,
        title="BBK i518 Side & Top Sandwich Profile Validation",
    )

    build_comparison_sheet(
        [
            ("REF White Bottom (17.webp)", os.path.join(REF_DIR, "白色", "17.webp"), 0),
            ("RENDER White Bottom (Z=0)", os.path.join(VAL_DIR, "white_bottom.png"), 0),
            ("REF Black Bottom (6.webp)", os.path.join(REF_DIR, "黑色", "6.webp"), 0),
            ("RENDER Black Bottom (Z=0)", os.path.join(VAL_DIR, "black_bottom.png"), 0),
        ],
        cols=2,
        out_name="compare_bottom.png",
        cell_w=640,
        cell_h=460,
        title="BBK i518 Bottom Ports Validation (Mic | Micro-USB | 3.5mm | Lanyard)",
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
        title="BBK i518 Dual Colorway Studio Showcase (Cycles GPU)",
    )


if __name__ == "__main__":
    render_validation_views(samples=64)
    compose_all_sheets()
