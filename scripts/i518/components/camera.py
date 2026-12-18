# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""镜组、保护玻璃与光圈的旋转体建模。"""

import math

import bmesh

from i518.dimensions import CAM_COVER_GLASS_Y, CAM_CX, CAM_CZ, MM
from i518.geometry.mesh import create_mesh_obj
from i518.geometry.profiles import circle_2d, rounded_rect_2d
from i518.geometry.solids import make_prism_y_bm


def make_revolved_y_bm(cx: float, cz: float, profile_ry: list, segs: int = 56) -> bmesh.types.BMesh:
    """Create a closed manifold solid of revolution around the Y optical axis (cx, *, cz)."""
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new((cx + rad * math.cos(2 * math.pi * k / segs), yy, cz + rad * math.sin(2 * math.pi * k / segs)))
            for k in range(segs)
        ]
        for rad, yy in profile_ry
    ]
    n_p = len(rings)
    for p in range(n_p):
        p2 = (p + 1) % n_p
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new([rings[p][k], rings[p][k2], rings[p2][k2], rings[p2][k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_convex_lens_y_bm(cx: float, cz: float, radius: float, y_back: float, y_edge: float, y_apex: float,
                          segs: int = 48, dome_rings: int = 6) -> bmesh.types.BMesh:
    """Create a closed manifold plano-convex optical lens element facing +Y with smooth spherical dome."""
    bm = bmesh.new()
    sag = y_apex - y_edge
    # Compute exact sphere radius R_s = (r^2 + sag^2) / (2 * sag) for true spherical optical curvature
    r_sphere = (radius * radius + sag * sag) / max(2.0 * sag, 1e-9)
    y_center = y_apex - r_sphere

    rings = []
    # Back flat perimeter + cylindrical lens edge
    rings.append([
        bm.verts.new((cx + radius * math.cos(2 * math.pi * k / segs), y_back, cz + radius * math.sin(2 * math.pi * k / segs)))
        for k in range(segs)
    ])
    for step in range(dome_rings):
        frac = step / dome_rings
        rad = radius * math.cos(frac * math.pi * 0.45)
        yy = y_center + math.sqrt(max(0.0, r_sphere * r_sphere - rad * rad))
        rings.append([
            bm.verts.new((cx + rad * math.cos(2 * math.pi * k / segs), yy, cz + rad * math.sin(2 * math.pi * k / segs)))
            for k in range(segs)
        ])

    for p in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new([rings[p][k], rings[p][k2], rings[p + 1][k2], rings[p + 1][k]])

    # Back flat cap & smooth front pole vertex
    bm.faces.new(list(reversed(rings[0])))
    v_apex = bm.verts.new((cx, y_apex, cz))
    for k in range(segs):
        k2 = (k + 1) % segs
        bm.faces.new([rings[-1][k], rings[-1][k2], v_apex])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_camera_module(prefix: str, col, mats: dict) -> list:
    """后置相机沿 +Y 朝外，剖面坐标依次为半径和轴向位置。"""
    objs = []

    # 1. Dark obsidian transition collar seated right inside BackCover's r=5.28 mm seamless inner aperture wall
    #    creating the crisp black separation band between the body-colored raised lip and inner metallic wall.
    collar_prof = [
        (5.25 * MM, 5.70 * MM),
        (5.25 * MM, 6.96 * MM),
        (5.00 * MM, 6.96 * MM),
        (4.95 * MM, 6.92 * MM),
        (4.94 * MM, 6.84 * MM),
        (4.94 * MM, 5.70 * MM),
    ]
    objs.append(
        create_mesh_obj(
            f"{prefix}_CamOuterDarkCollar",
            make_revolved_y_bm(CAM_CX, CAM_CZ, collar_prof, segs=64),
            col,
            mat=mats["dark_gloss"],
            sharp_deg=42.0,
        )
    )

    # 金属只沿孔壁向下翻边，正视可见宽度为 0.24 mm。
    metal_wall_prof = [
        (4.92 * MM, 5.70 * MM),
        (4.92 * MM, 6.88 * MM),
        (4.88 * MM, 6.85 * MM),
        (4.86 * MM, 6.72 * MM),
        (4.83 * MM, 6.58 * MM),
        (4.78 * MM, 6.51 * MM),
        (4.68 * MM, 6.48 * MM),
        (4.68 * MM, 5.70 * MM),
    ]
    objs.append(
        create_mesh_obj(
            f"{prefix}_CamInnerMetalRing",
            make_revolved_y_bm(CAM_CX, CAM_CZ, metal_wall_prof, segs=64),
            col,
            mat=mats["cam_bezel"],
            sharp_deg=45.0,
        )
    )

    # 宽黑镜座略向中心下沉，与压圈之间留装配间隙。
    dark_frame_prof = [
        (5.24 * MM, 4.40 * MM),
        (5.24 * MM, 5.68 * MM),
        (4.66 * MM, 5.68 * MM),
        (4.66 * MM, 6.46 * MM),
        (4.56 * MM, 6.47 * MM),
        (2.38 * MM, 6.40 * MM),
        (2.27 * MM, 6.35 * MM),
        (2.27 * MM, 4.40 * MM),
    ]
    objs.append(
        create_mesh_obj(
            f"{prefix}_CamDarkFrame",
            make_revolved_y_bm(CAM_CX, CAM_CZ, dark_frame_prof, segs=64),
            col,
            mat=mats["cam_deck"],
            sharp_deg=42.0,
        )
    )

    # 深灰压圈向前镜片收口，外径 4.50 mm。
    trim_prof = [
        (2.25 * MM, 5.95 * MM),
        (2.25 * MM, 6.35 * MM),
        (2.19 * MM, 6.40 * MM),
        (2.05 * MM, 6.39 * MM),
        (1.78 * MM, 6.26 * MM),
        (1.74 * MM, 6.20 * MM),
        (1.74 * MM, 5.95 * MM),
    ]
    objs.append(
        create_mesh_obj(
            f"{prefix}_CamInnerTrim",
            make_revolved_y_bm(CAM_CX, CAM_CZ, trim_prof, segs=64),
            col,
            mat=mats["cam_trim"],
            sharp_deg=40.0,
        )
    )

    # 台阶分别承托前、中、后镜片，底部扩孔容纳滤光片和感光芯片。
    barrel_prof = [
        (2.23 * MM, 3.80 * MM),
        (2.23 * MM, 5.93 * MM),
        (1.72 * MM, 5.93 * MM),
        (1.72 * MM, 6.20 * MM),
        (1.54 * MM, 6.12 * MM),
        (1.54 * MM, 5.84 * MM),
        (1.30 * MM, 5.78 * MM),
        (1.30 * MM, 5.16 * MM),
        (1.16 * MM, 5.11 * MM),
        (1.16 * MM, 4.93 * MM),
        (0.96 * MM, 4.88 * MM),
        (0.96 * MM, 4.38 * MM),
        (1.16 * MM, 4.32 * MM),
        (1.16 * MM, 3.80 * MM),
    ]
    objs.append(
        create_mesh_obj(
            f"{prefix}_CamInnerBarrel",
            make_revolved_y_bm(CAM_CX, CAM_CZ, barrel_prof, segs=56),
            col,
            mat=mats["cavity_black"],
            sharp_deg=35.0,
        )
    )

    # 中、后镜片之间保留直径 1.12 mm 的通光孔。
    aperture_prof = [
        (1.14 * MM, 4.96 * MM),
        (1.14 * MM, 5.08 * MM),
        (0.60 * MM, 5.08 * MM),
        (0.56 * MM, 5.04 * MM),
        (0.56 * MM, 5.00 * MM),
        (0.60 * MM, 4.96 * MM),
    ]
    ob_ap = create_mesh_obj(
        f"{prefix}_CamApertureStop",
        make_revolved_y_bm(CAM_CX, CAM_CZ, aperture_prof, segs=48),
        col,
        mat=mats["cavity_black"],
        sharp_deg=35.0,
    )
    ob_ap.visible_shadow = False
    objs.append(ob_ap)

    # 7. Deeply recessed CMOS sensor ceramic package base (Y=3.40..3.78 mm, cleanly above BackCover cavity floor at 3.20 mm)
    bm_sen_base = make_prism_y_bm(circle_2d(CAM_CX, CAM_CZ, 2.40 * MM, 48), 3.40 * MM, 3.78 * MM)
    objs.append(create_mesh_obj(f"{prefix}_CamSensorBase", bm_sen_base, col, mat=mats["cavity_black"], sharp_deg=35.0))

    # 传感器和独立的红外截止滤光片。
    bm_sen = make_prism_y_bm(
        rounded_rect_2d(CAM_CX, CAM_CZ, 1.68 * MM, 1.26 * MM, 0.10 * MM, 4),
        3.80 * MM,
        4.02 * MM,
        bevel_back=0.04 * MM,
        segs=2,
    )
    objs.append(create_mesh_obj(f"{prefix}_CamSensor", bm_sen, col, mat=mats["sensor"], sharp_deg=40.0))

    ir_filter = make_prism_y_bm(circle_2d(CAM_CX, CAM_CZ, 1.12 * MM, 48), 4.08 * MM, 4.25 * MM)
    objs.append(create_mesh_obj(f"{prefix}_CamIRFilter", ir_filter, col, mat=mats["ir_filter"]))

    # 从感光面向外排列。半径、背面、边缘、顶点均以毫米计。
    for role, slot, radius, back, edge, apex in (
        ("Rear", "RearLensGlass", 0.92, 4.40, 4.55, 4.87),
        ("Middle", "MiddleLensGlass", 1.26, 5.18, 5.32, 5.69),
        ("Front", "LensGlass", 1.50, 5.86, 6.01, 6.35),
    ):
        lens = make_convex_lens_y_bm(CAM_CX, CAM_CZ, radius * MM, back * MM, edge * MM, apex * MM)
        obj = create_mesh_obj(f"{prefix}_CamLensGlass_{role}", lens, col, mat=mats[slot], sharp_deg=55.0)
        obj.visible_shadow = False
        objs.append(obj)

    # 11. Full-aperture outer protective cover glass spanning the Ø 10.50 mm integral camera opening
    bm_cover = make_prism_y_bm(
        circle_2d(CAM_CX, CAM_CZ, 5.25 * MM, 64),
        6.99 * MM,
        CAM_COVER_GLASS_Y,
        bevel_back=0.04 * MM,
        segs=2,
    )
    ob_cover = create_mesh_obj(f"{prefix}_CamLensGlass_Cover", bm_cover, col, mat=mats["cam_cover_glass"], sharp_deg=45.0)
    ob_cover.visible_shadow = False
    objs.append(ob_cover)

    return objs
