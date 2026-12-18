# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""保持部件名称和父子关系稳定，桌面端依赖这些名称定位交互对象。"""

import bpy

from i518.components.back import build_back_c_ring, build_back_cover_mesh
from i518.components.camera import build_camera_module
from i518.components.frame import build_frame
from i518.components.front import build_front
from i518.components.keypad import build_controls
from i518.components.ports import build_bottom_ports
from i518.dimensions import (
    MM,
    PIN_CX,
    PIN_CZ,
    PIN_D,
    SPK_CX,
    SPK_CZ,
    SPK_L,
    SPK_TILT_RAD,
    SPK_W,
    Y_BACK_BASE,
    H,
)
from i518.geometry.mesh import create_mesh_obj, ensure_collection, link_obj
from i518.geometry.profiles import back_surface_y, circle_2d, pill_2d, rounded_rect_2d
from i518.geometry.solids import make_prism_y_bm
from i518.materials.variants import create_colorway_materials
from i518.paths import BLEND_FILE
from i518.studio import setup_studio_and_cameras


def build_phone(variant: str, offset_x: float):
    is_black = (variant == "Black")
    col_name = f"BBK_i518_{variant}"
    prefix = f"i518_{variant}"
    col = ensure_collection(col_name)
    mats = create_colorway_materials(variant)

    root = bpy.data.objects.new(f"Root_{col_name}", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.015
    link_obj(root, col)

    objs = build_front(prefix, col, mats, is_black)
    objs.extend(build_controls(prefix, col, mats, is_black))
    objs.append(build_frame(prefix, col, mats))

    # 7. BackCover + C-Ring + Camera + Acoustic Pinhole & Speaker Mesh
    objs.append(build_back_cover_mesh(f"{prefix}_BackCover", col, mats["back_shell"]))
    objs.append(build_back_c_ring(f"{prefix}_BackCamCRing", col, mats["accent"]))
    objs.extend(build_camera_module(prefix, col, mats))

    bm_pin_m = make_prism_y_bm(circle_2d(PIN_CX, PIN_CZ, PIN_D * 0.48, 28), Y_BACK_BASE + 2.0 * MM, back_surface_y(PIN_CX, PIN_CZ) - 0.30 * MM)
    objs.append(create_mesh_obj(f"{prefix}_BackPinMesh", bm_pin_m, col, mat=mats["acoustic_mesh"], sharp_deg=35.0))
    bm_spk_m = make_prism_y_bm(pill_2d(SPK_CX, SPK_CZ, SPK_L - 0.08 * MM, SPK_W - 0.08 * MM, SPK_TILT_RAD, 12), Y_BACK_BASE + 2.0 * MM, back_surface_y(SPK_CX, SPK_CZ) - 0.30 * MM)
    objs.append(create_mesh_obj(f"{prefix}_BackSpeakerMesh", bm_spk_m, col, mat=mats["acoustic_mesh"], sharp_deg=35.0))

    # 8. BottomPortPlate + 3.5mm Boss + Ports
    objs.extend(build_bottom_ports(prefix, col, mats))

    # 9. InnerChassis (light-blocking dark core clearing all optical/button cavities)
    bm_core = make_prism_y_bm(rounded_rect_2d(0.0, H * 0.5 + 1.0 * MM, 43.2 * MM, 106.5 * MM, 2.2 * MM, 10), -4.35 * MM, 2.60 * MM)
    objs.append(create_mesh_obj(f"{prefix}_InnerChassis", bm_core, col, mat=mats["dark_matte"], sharp_deg=35.0))

    for ob in objs:
        ob.parent = root
    root.location = (offset_x, 0.0, 0.0)
    return root, objs


def clear_managed_scene():
    """Remove starter placeholders and previously built BBK/Studio collections."""
    for name in ("Cube", "Light", "Camera", "Studio_Backdrop"):
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    for col_name in ("BBK_i518_White", "BBK_i518_Black", "Studio_Lookdev"):
        if col_name in bpy.data.collections:
            col = bpy.data.collections[col_name]
            for ob in list(col.objects):
                bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.collections.remove(col)
    for img in list(bpy.data.images):
        if img.name.startswith("T_i518_"):
            bpy.data.images.remove(img)
    bpy.data.orphans_purge(do_recursive=True)


def build_all():
    clear_managed_scene()
    w_root, w_objs = build_phone("White", offset_x=0.0)
    b_root, b_objs = build_phone("Black", offset_x=0.068)
    setup_studio_and_cameras(w_root, b_root)
    bpy.context.view_layer.update()

    bpy.ops.file.pack_all()
    blend_path = str(BLEND_FILE)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Built BBK i518 v2 White ({len(w_objs)} parts) & Black ({len(b_objs)} parts). Saved to {blend_path}")
