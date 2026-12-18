# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""底板、耳机孔拱起与接口内壁。"""

import math

import bmesh

from i518.components.back import make_back_shell_master_bm, make_ubay_volume_bm
from i518.dimensions import (
    JACK_ID,
    JACK_OD,
    JACK_X,
    JACK_Y,
    LAN_H,
    LAN_W,
    LAN_X,
    LAN_Y,
    MIC_D,
    MIC_X,
    MIC_Y,
    MM,
    UBAY_HW_INNER,
    UBAY_R_INNER,
    UBAY_Y_BACK_INNER,
    USB_H,
    USB_W,
    USB_X,
    USB_Y,
    Y_BACK_BASE,
)
from i518.geometry.mesh import apply_boolean_ops, create_mesh_obj, finish_mesh
from i518.geometry.profiles import circle_2d, micro_usb_2d, pill_2d
from i518.geometry.solids import make_prism_z_bm


def build_bottom_ports(prefix: str, col, mats: dict) -> list:
    """Build conformal BottomPortPlate sliced from master back shell + smooth 3.5mm arch boss + 4 ports."""
    objs = []

    # 1. Slice BottomPortPlate directly from the master pebble back-shell mesh via U-bay INTERSECT
    #    so surface curvature, bottom Z=0.25mm flush line, and corner radii match BackCover seamlessly
    #    with a uniform 0.09 mm hairline seam around all sides and rounded corners.
    ob_plate = create_mesh_obj(f"{prefix}_BottomPortPlate", make_back_shell_master_bm(), col, mat=mats["body"], sharp_deg=45.0, weighted_normal=False)
    ubay_inner = create_mesh_obj(
        "_tmp_ubay_inner",
        make_ubay_volume_bm(UBAY_HW_INNER, Y_BACK_BASE - 0.50 * MM, UBAY_Y_BACK_INNER, UBAY_R_INNER, -1.0 * MM, 3.60 * MM),
        col,
        weighted_normal=False,
    )
    apply_boolean_ops(ob_plate, [("INTERSECT", ubay_inner)], solver="EXACT")

    # 2. Union smooth organic semicircular 3.5mm audio arch boss behind Y_BACK_BASE (+0.305 mm)
    ob_boss = create_mesh_obj("_tmp_jack_boss", make_jack_boss_bm(), col, weighted_normal=False)
    apply_boolean_ops(ob_plate, [("UNION", ob_boss)], solver="EXACT")

    # 3. Cut all 4 bottom port apertures cleanly through BottomPortPlate (Z in [-0.8..3.5 mm])
    cut_ops = [
        ("DIFFERENCE", create_mesh_obj("_tmp_mic", make_prism_z_bm(circle_2d(MIC_X, MIC_Y, MIC_D * 0.5, 24), -0.8 * MM, 3.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_usb", make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W, USB_H), -0.8 * MM, 3.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_jack", make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_OD * 0.5, 44), -0.8 * MM, 3.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_lan", make_prism_z_bm(pill_2d(LAN_X, LAN_Y, LAN_W, LAN_H, 0.0, 8), -0.8 * MM, 3.5 * MM), col, weighted_normal=False)),
    ]
    apply_boolean_ops(ob_plate, cut_ops, solver="EXACT")
    finish_mesh(ob_plate, sharp_deg=45.0, weighted_normal=True)
    objs.append(ob_plate)

    # Dark cavity plugs recessed cleanly inside apertures (preserving authentic aperture depth)
    objs.append(create_mesh_obj(f"{prefix}_MicCavity", make_prism_z_bm(circle_2d(MIC_X, MIC_Y, MIC_D * 0.44, 24), 1.15 * MM, 2.30 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))
    objs.append(create_mesh_obj(f"{prefix}_LanCavity", make_prism_z_bm(pill_2d(LAN_X, LAN_Y, LAN_W - 0.1 * MM, LAN_H - 0.1 * MM, 0.0, 8), 1.15 * MM, 2.30 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))
    objs.append(create_mesh_obj(f"{prefix}_USBCavity", make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W - 0.68 * MM, USB_H - 0.68 * MM), 1.55 * MM, 2.30 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))
    objs.append(create_mesh_obj(f"{prefix}_JackCavity", make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_ID * 0.48, 40), 1.55 * MM, 2.30 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))

    # Micro-USB dark gunmetal sleeve + tongue
    bm_usb = bmesh.new()
    outer_u = micro_usb_2d(USB_X, USB_Y, USB_W - 0.04 * MM, USB_H - 0.04 * MM)
    inner_u = micro_usb_2d(USB_X, USB_Y, USB_W - 0.62 * MM, USB_H - 0.62 * MM)
    nu = len(outer_u)
    vo_b = [bm_usb.verts.new((x, y, 0.28 * MM)) for x, y in outer_u]
    vo_t = [bm_usb.verts.new((x, y, 2.25 * MM)) for x, y in outer_u]
    vi_b = [bm_usb.verts.new((x, y, 0.28 * MM)) for x, y in inner_u]
    vi_t = [bm_usb.verts.new((x, y, 2.25 * MM)) for x, y in inner_u]
    for i in range(nu):
        j = (i + 1) % nu
        bm_usb.faces.new([vo_b[j], vo_b[i], vi_b[i], vi_b[j]])
        bm_usb.faces.new([vo_t[i], vo_t[j], vi_t[j], vi_t[i]])
        bm_usb.faces.new([vo_b[i], vo_b[j], vo_t[j], vo_t[i]])
        bm_usb.faces.new([vi_b[j], vi_b[i], vi_t[i], vi_t[j]])
    bmesh.ops.recalc_face_normals(bm_usb, faces=bm_usb.faces)
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Shell", bm_usb, col, mat=mats["dark_gunmetal"], sharp_deg=35.0))

    tongue_pts = [(USB_X - 2.2 * MM, USB_Y - 0.30 * MM), (USB_X + 2.2 * MM, USB_Y - 0.30 * MM),
                  (USB_X + 2.2 * MM, USB_Y + 0.30 * MM), (USB_X - 2.2 * MM, USB_Y + 0.30 * MM)]
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Tongue", make_prism_z_bm(tongue_pts, 0.68 * MM, 1.65 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))

    # 3.5mm Audio Jack glossy black inner collar extending cleanly to Z=0.18 mm with micro-beveled bottom lip
    bm_jk = bmesh.new()
    segs_j = 44
    ro_j, ri_j = JACK_OD * 0.5 - 0.02 * MM, JACK_ID * 0.5
    vo_jb = [bm_jk.verts.new((JACK_X + ro_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ro_j * math.sin(2 * math.pi * k / segs_j), 0.18 * MM)) for k in range(segs_j)]
    vo_jt = [bm_jk.verts.new((JACK_X + ro_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ro_j * math.sin(2 * math.pi * k / segs_j), 2.25 * MM)) for k in range(segs_j)]
    vi_jb = [bm_jk.verts.new((JACK_X + ri_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ri_j * math.sin(2 * math.pi * k / segs_j), 0.18 * MM)) for k in range(segs_j)]
    vi_jt = [bm_jk.verts.new((JACK_X + ri_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ri_j * math.sin(2 * math.pi * k / segs_j), 2.25 * MM)) for k in range(segs_j)]
    for k in range(segs_j):
        k2 = (k + 1) % segs_j
        bm_jk.faces.new([vo_jb[k2], vo_jb[k], vi_jb[k], vi_jb[k2]])
        bm_jk.faces.new([vo_jt[k], vo_jt[k2], vi_jt[k2], vi_jt[k]])
        bm_jk.faces.new([vo_jb[k], vo_jb[k2], vo_jt[k2], vo_jt[k]])
        bm_jk.faces.new([vi_jb[k2], vi_jb[k], vi_jt[k], vi_jt[k2]])
    bmesh.ops.recalc_face_normals(bm_jk, faces=bm_jk.faces)
    bm_jk.edges.ensure_lookup_table()
    edges_bot = [e for e in bm_jk.edges if all(abs(v.co.z - 0.18 * MM) < 1e-6 for v in e.verts)]
    bmesh.ops.bevel(bm_jk, geom=edges_bot, offset=0.05 * MM, segments=2, affect="EDGES", clamp_overlap=True, profile=0.5)
    bmesh.ops.recalc_face_normals(bm_jk, faces=bm_jk.faces)
    objs.append(create_mesh_obj(f"{prefix}_AudioJack_Ring", bm_jk, col, mat=mats["dark_gloss"], sharp_deg=40.0))

    return objs


def _clipped_circle_xy(cx: float, cy: float, r: float, y_clip: float, segs: int = 44) -> list:
    """Return consistent-vertex-count CCW XY contour of circle (cx,cy,r) clipped to y >= y_clip."""
    sin_a = max(-0.98, min(0.98, (y_clip - cy) / r))
    a0 = math.asin(sin_a)
    a1 = math.pi - a0
    pts = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / segs)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    x_left, y_left = pts[-1]
    x_right, y_right = pts[0]
    for m in (1, 2, 3):
        t = m / 4.0
        pts.append((x_left + (x_right - x_left) * t, y_left + (y_right - y_left) * t))
    return pts


def make_jack_boss_bm() -> bmesh.types.BMesh:
    """Create smooth organic semicircular arch boss around 3.5mm jack behind Y_BACK_BASE."""
    y_clip = Y_BACK_BASE + 0.005 * MM
    boss_profile = [
        (0.00 * MM, 2.76 * MM),
        (0.04 * MM, 2.94 * MM),
        (0.11 * MM, 3.09 * MM),
        (0.22 * MM, 3.19 * MM),
        (0.38 * MM, 3.24 * MM),
        (0.62 * MM, 3.25 * MM),
        (0.95 * MM, 3.22 * MM),
        (1.35 * MM, 3.16 * MM),
        (1.80 * MM, 3.04 * MM),
        (2.25 * MM, 2.82 * MM),
    ]
    bm = bmesh.new()
    loops = []
    for zz, rad in boss_profile:
        pts_xy = _clipped_circle_xy(JACK_X, JACK_Y, rad, y_clip, segs=44)
        loops.append([bm.verts.new((px, py, zz)) for px, py in pts_xy])

    n = len(loops[0])
    for r_i in range(len(loops) - 1):
        l0, l1 = loops[r_i], loops[r_i + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([l0[i], l0[j], l1[j], l1[i]])
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
