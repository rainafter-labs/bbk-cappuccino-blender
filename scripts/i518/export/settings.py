# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""导出契约与烘焙设备。"""

import bpy

KEY_IDS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "STAR", "0", "HASH"]
VARIANTS = ("White", "Black")

# 排除在整机缝隙 AO 烘焙之外的部件关键字或后缀（透明覆盖件、发光屏幕、传感器、光圈与内腔遮罩）
AO_EXCLUDED_SUFFIXES = (
    "_FrontGlass",
    "_CrystalCap",
    "_CamLensGlass",
    "_CamIRFilter",
    "_CamApertureStop",
    "_CamInnerBarrel",
    "_ScreenLCD",
    "_ScreenInnerBezel",
    "_InnerChassis",
    "_CamSensor",
    "Cavity",
)

# 不挂接 AO 贴图的材质后缀
NO_AO_MATERIAL_SUFFIXES = (
    "_FrontGlass",
    "_CrystalKeycap",
    "_CamCoverGlass",
    "_LensGlass",
    "_MiddleLensGlass",
    "_RearLensGlass",
    "_CamIRFilter",
    "_Screen",
    "_ScreenBezel",
    "_DarkMatte",
    "_Sensor",
    "_CavityBlack",
)


def configure_cycles_bake(samples: int = 32) -> None:
    """配置 Cycles 烘焙引擎与可用设备（优先 GPU，回退 CPU）。"""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("CUDA", "OPTIX", "NONE"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type != "CPU" for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
