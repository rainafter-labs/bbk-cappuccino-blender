# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""固定机位的 Cycles 渲染。"""

import bpy
from mathutils import Matrix, Vector

from i518.cycles import configure_sampling, select_device
from i518.paths import VAL_DIR


def _aim_camera(cam_obj, loc: tuple, target: tuple, lens: float = 85.0, up_hint: tuple | None = None):
    """用观察方向和画面上方向构造正交基，斜拍时可单独控制相机滚转角。"""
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


def render_validation_views(samples: int = 64, *, shots: set[str] | None = None):
    scene = bpy.context.scene
    select_device(scene, ("OPTIX", "CUDA"))
    orig_cam = scene.camera
    orig_rx = scene.render.resolution_x
    orig_ry = scene.render.resolution_y
    orig_samples = scene.cycles.samples
    orig_denoise = scene.cycles.use_denoising

    configure_sampling(scene, samples)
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
    bot_light.rotation_euler = (
        (Vector((0.034, 0.002, 0.0)) - bot_light.location).to_track_quat("-Z", "Y").to_euler()
    )
    scene.collection.objects.link(bot_light)
    bot_light.hide_render = True

    col_w = bpy.data.collections["BBK_i518_White"]
    col_b = bpy.data.collections["BBK_i518_Black"]
    floor = bpy.data.objects.get("Studio_Backdrop")

    def render_shot(
        filename: str,
        res: tuple,
        loc: tuple,
        target: tuple,
        lens: float = 85.0,
        show_w: bool = True,
        show_b: bool = True,
        show_floor: bool = True,
        bot_fill: bool = False,
        up_hint: tuple | None = None,
        dark_bg: bool = False,
    ):
        if shots is not None and filename not in shots:
            return
        col_w.hide_render = not show_w
        col_b.hide_render = not show_b
        if floor:
            floor.hide_render = not show_floor
        bot_light.hide_render = not bot_fill
        bg_node = (
            next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
            if scene.world
            else None
        )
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

    # 单机固定视角，白色和黑色共用机位参数。
    for variant, ox, sw, sb in [("white", 0.0, True, False), ("black", 0.068, False, True)]:
        render_shot(
            f"{variant}_front.png",
            (760, 1080),
            (ox, -0.31, 0.0565),
            (ox, 0.0, 0.0565),
            85.0,
            sw,
            sb,
            True,
            False,
        )
        render_shot(
            f"{variant}_back.png",
            (760, 1080),
            (ox, +0.31, 0.0565),
            (ox, 0.0, 0.0565),
            85.0,
            sw,
            sb,
            True,
            False,
        )
        render_shot(
            f"{variant}_right.png",
            (620, 1080),
            (ox + 0.30, 0.0, 0.0565),
            (ox, 0.0, 0.0565),
            85.0,
            sw,
            sb,
            True,
            False,
        )
        render_shot(
            f"{variant}_bottom.png",
            (960, 680),
            (ox, +0.010, -0.118),
            (ox, 0.000, 0.0),
            100.0,
            sw,
            sb,
            False,
            True,
        )
        # 保留底排功能符号和左右两列，避免微距镜头只拍到键盘中央。
        render_shot(
            f"{variant}_keypad_macro.png",
            (900, 675),
            (ox - 0.023, -0.133, 0.005),
            (ox, -0.0068, 0.022),
            lens=70.0,
            show_w=sw,
            show_b=sb,
            show_floor=False,
            up_hint=(0.43, 0, 0.90),
        )
        # 机身 +Z 在画面中指向右侧，可直接检查字距、SRS 负空间和微型副标。
        render_shot(
            f"{variant}_back_print.png",
            (1200, 360),
            (ox, 0.087, 0.0617),
            (ox, 0.0068, 0.0617),
            lens=100.0,
            show_w=sw,
            show_b=sb,
            show_floor=False,
            up_hint=(1, 0, 0),
        )
        # 正视核对内环与镜筒比例，斜视检查三片镜组的遮挡和视差。
        render_shot(
            f"{variant}_camera_front_macro.png",
            (900, 675),
            (ox + 0.00125, +0.060, 0.08795),
            (ox + 0.00125, +0.0068, 0.08795),
            lens=90.0,
            show_w=sw,
            show_b=sb,
            show_floor=False,
            bot_fill=False,
        )
        render_shot(
            f"{variant}_camera_macro.png",
            (900, 675),
            (ox + 0.026, +0.056, 0.095),
            (ox + 0.00125, +0.0068, 0.08795),
            lens=90.0,
            show_w=sw,
            show_b=sb,
            show_floor=False,
            bot_fill=False,
        )
        render_shot(
            f"{variant}_camera_side_macro.png",
            (900, 675),
            (ox - 0.045, +0.036, 0.093),
            (ox + 0.00125, +0.0068, 0.08795),
            lens=90.0,
            show_w=sw,
            show_b=sb,
            show_floor=False,
            bot_fill=False,
        )

    # 低角度观察底板接缝和耳机孔拱起，检查是否有意外台阶。
    render_shot(
        "dual_back_bottom_check.png",
        (1200, 720),
        (0.034, +0.105, +0.014),
        (0.034, +0.003, +0.008),
        lens=85.0,
        show_w=True,
        show_b=True,
        show_floor=True,
        bot_fill=True,
    )

    # 深色背景便于与细节图 3 对齐外轮廓。
    render_shot(
        "white_left_profile.png",
        (760, 1080),
        (-0.30, 0.0, 0.0565),
        (0.0, 0.0, 0.0565),
        lens=85.0,
        show_w=True,
        show_b=False,
        show_floor=False,
        bot_fill=False,
        dark_bg=True,
    )

    # 白色机型的斜视图对应细节图 4、5 和 9。
    render_shot(
        "white_screen_angle.png",
        (900, 675),
        (-0.095, -0.155, -0.025),
        (0.000, 0.0, 0.056),
        lens=68.0,
        show_w=True,
        show_b=False,
        show_floor=False,
        bot_fill=True,
        up_hint=(0.52, 0.35, 0.78),
    )
    render_shot(
        "white_bottom_front34.png",
        (840, 630),
        (-0.043, -0.056, -0.088),
        (0.0, 0.0, 0.008),
        lens=75.0,
        show_w=True,
        show_b=False,
        show_floor=False,
        bot_fill=True,
        up_hint=(-0.14, 0.45, 0.95),
    )
    render_shot(
        "white_back_bottom34.png",
        (900, 675),
        (-0.055, +0.091, -0.088),
        (0.000, +0.002, 0.012),
        lens=78.0,
        show_w=True,
        show_b=False,
        show_floor=False,
        bot_fill=True,
        up_hint=(0.28, 0.12, 0.87),
    )

    # 双机正面与背面展示。
    render_shot(
        "hero_dual_front.png",
        (1200, 900),
        (0.145, -0.29, 0.110),
        (0.034, 0.0, 0.056),
        85.0,
        True,
        True,
        True,
        False,
    )
    render_shot(
        "hero_dual_back.png",
        (1200, 900),
        (-0.075, +0.29, 0.110),
        (0.034, 0.0, 0.056),
        85.0,
        True,
        True,
        True,
        False,
    )

    # 恢复原始摄影棚配置，避免下次渲染继承验证机位。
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
