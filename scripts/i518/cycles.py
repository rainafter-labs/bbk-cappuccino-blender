# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""集中管理建模、烘焙和验证使用的 Cycles 设备。"""

import os

import bpy


def select_device(scene, backends=("CUDA", "OPTIX")):
    scene.cycles.device = "CPU"
    if os.environ.get("CUDA_VISIBLE_DEVICES") == "":
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in backends:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except (TypeError, RuntimeError) as exc:
            print(f"Cycles {backend} unavailable: {exc}")
            continue
        # 设备列表可能保留其他后端上次枚举的结果，只接受当前后端的设备。
        if any(device.type == backend for device in prefs.devices):
            for device in prefs.devices:
                device.use = device.type in (backend, "CPU")
            scene.cycles.device = "GPU"
            return


def configure_sampling(scene, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except (TypeError, RuntimeError) as exc:
        print(f"Using default Cycles denoiser: {exc}")
