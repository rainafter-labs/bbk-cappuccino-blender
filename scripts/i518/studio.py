# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""固定灯光与相机，保证两款机型的外观可对照。"""

import bpy
from mathutils import Vector

from i518.geometry.mesh import ensure_collection, link_obj
from i518.materials.surfaces import _make_pbr_mat


def setup_studio_and_cameras(white_root, black_root):
    col = ensure_collection("Studio_Lookdev")
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.0

    # High bounce budget so 2-layer crystal keycaps + FrontGlass never terminate dark
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.transmission_bounces = 12
    scene.cycles.transparent_max_bounces = 12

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

    # Clean studio world so glossy acrylic reflects soft bright studio gradients without washing Black obsidian
    world = scene.world or bpy.data.worlds.new("Studio_World")
    scene.world = world
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.24, 0.245, 0.255, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0.034, 0.0, -0.0001))
    ground = bpy.context.active_object
    ground.name = "Studio_Backdrop"
    link_obj(ground, col)
    ground.data.materials.append(_make_pbr_mat("M_Studio_Floor", (0.14, 0.145, 0.155), roughness=0.76))

    def add_area(name, loc, target, energy, size_x, size_y, color=(1.0, 0.99, 0.98)):
        ldata = bpy.data.lights.new(name, "AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.energy = energy
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_obj(lobj, col)
        return lobj

    center = (0.034, 0.0, 0.056)
    add_area("Light_Key_FrontL", (-0.36, -0.32, 0.24), center, 5.8, 0.34, 0.58, (1.0, 0.98, 0.96))
    add_area("Light_Fill_FrontR", (0.40, -0.28, 0.14), center, 3.6, 0.42, 0.52, (0.95, 0.97, 1.0))
    add_area("Light_Spec_Crystal", (-0.12, -0.36, 0.32), center, 4.2, 0.55, 0.35, (1.0, 0.99, 0.98))
    add_area("Light_Rim_BackR", (0.38, 0.34, 0.22), center, 5.5, 0.28, 0.55, (0.98, 0.98, 1.0))
    add_area("Light_Rim_BackL", (-0.34, 0.32, 0.18), center, 3.8, 0.38, 0.52, (0.96, 0.97, 1.0))
    add_area("Light_Top_Bounce", (0.03, -0.02, 0.52), center, 4.2, 0.55, 0.35, (1.0, 1.0, 1.0))

    cam_data = bpy.data.cameras.new("Camera_Hero")
    cam_data.lens = 85.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 10.0
    cam = bpy.data.objects.new("Camera_Hero", cam_data)
    cam.location = (0.145, -0.34, 0.125)
    direction = Vector((0.034, 0.0, 0.056)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_obj(cam, col)
    scene.camera = cam
