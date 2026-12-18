# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""装配左右软键和同轴方向键。"""

import math

import bmesh

from i518.dimensions import (
    DPAD_CX,
    DPAD_CZ,
    DPAD_OK_D,
    DPAD_RING_ID,
    DPAD_RING_OD,
    DPAD_WELL_D_B,
    DPAD_WELL_D_W,
    MM,
    SOFT_CZ,
    SOFT_KEY_H,
    SOFT_KEY_W,
)
from i518.geometry.mesh import (
    apply_boolean_ops,
    create_mesh_obj,
    finish_mesh,
    project_planar_uv,
)
from i518.geometry.profiles import circle_2d, custom_corner_rect_2d, pill_2d
from i518.geometry.solids import append_pillowed_dome, make_prism_y_bm


def build_unified_softkey_pair(prefix: str, side: str, cx: float, col, base_mat, cap_mat) -> list:
    """Build ONE unified single-piece capsule crystal softkey + substrate with asymmetric outer/inner radii."""
    is_left = (side == "L")
    w, h = SOFT_KEY_W, SOFT_KEY_H
    x0, x1 = cx - w * 0.5, cx + w * 0.5
    z0, z1 = SOFT_CZ - h * 0.5, SOFT_CZ + h * 0.5
    r_out, r_in = 2.00 * MM, 0.55 * MM
    r_tl = r_out if is_left else r_in
    r_bl = r_out if is_left else r_in
    r_tr = r_in if is_left else r_out
    r_br = r_in if is_left else r_out

    # Substrate prism
    ins = 0.05 * MM
    pts_b = custom_corner_rect_2d(
        x0 + ins, x1 - ins, z0 + ins, z1 - ins,
        max(0.20 * MM, r_tl - ins), max(0.20 * MM, r_tr - ins),
        max(0.20 * MM, r_bl - ins), max(0.20 * MM, r_br - ins),
    )
    bm_base = make_prism_y_bm(pts_b, -6.66 * MM, -6.28 * MM)
    ob_base = create_mesh_obj(f"{prefix}_Softkey{side}_Base", bm_base, col, mat=base_mat, sharp_deg=42.0, weighted_normal=False)

    # Crystal clear curved acrylic dome (single unified piece, +0.40 mm proud of Y_FRONT!)
    pts_c = custom_corner_rect_2d(x0, x1, z0, z1, r_tl, r_tr, r_bl, r_br)
    bm_cap = bmesh.new()
    append_pillowed_dome(bm_cap, pts_c, cx, SOFT_CZ, -6.68 * MM, -6.94 * MM, -7.20 * MM)
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    ob_cap = create_mesh_obj(f"{prefix}_Softkey{side}_CrystalCap", bm_cap, col, mat=cap_mat, sharp_deg=65.0, weighted_normal=False)

    # Cut horizontal metal-bar slot ONLY ~62% inward from outer side (leaving inner ~38% unbroken!)
    slot_x_out = (x0 - 0.60 * MM) if is_left else (x1 + 0.60 * MM)
    slot_x_in = (x0 + 4.05 * MM) if is_left else (x1 - 4.05 * MM)
    slot_cx = 0.5 * (slot_x_out + slot_x_in)
    slot_len = abs(slot_x_out - slot_x_in)
    slot_w = 0.88 * MM

    for target_ob, y_min_c in [(ob_cap, -7.40 * MM), (ob_base, -6.72 * MM)]:
        c_slot = create_mesh_obj(f"_tmp_s_{side}_slot", make_prism_y_bm(pill_2d(slot_cx, SOFT_CZ, slot_len, slot_w, 0.0, 8), y_min_c, -6.20 * MM), col, weighted_normal=False)
        apply_boolean_ops(target_ob, [("DIFFERENCE", c_slot)], solver="EXACT")

    finish_mesh(ob_base, sharp_deg=42.0, weighted_normal=True)
    project_planar_uv(ob_base, "-Y", cx - w * 0.5, cx + w * 0.5, z0, z1, flip_x=False)

    finish_mesh(ob_cap, sharp_deg=65.0, weighted_normal=True)
    ob_cap.visible_shadow = False
    return [ob_base, ob_cap]


def build_dpad_assembly(prefix: str, col, mats: dict, is_black: bool) -> list:
    """Build D-pad outer rim (orange on Black), 2-layer concave ring + 2-layer domed crystal OK."""
    objs = []
    segs = 64

    # 1. Outer accent ring (vibrant orange bezel on Black; wide >=0.55mm recessed well collar on White)
    bm_out = bmesh.new()
    r_o = (DPAD_WELL_D_B * 0.5 - 0.03 * MM) if is_black else (DPAD_WELL_D_W * 0.5 - 0.02 * MM)
    r_i = (DPAD_RING_OD * 0.5 + 0.06 * MM) if is_black else (DPAD_RING_OD * 0.5 - 0.45 * MM)
    y_o_f = -6.78 * MM if is_black else -6.08 * MM
    y_o_b = -5.76 * MM
    ring_f_o = [bm_out.verts.new((DPAD_CX + r_o * math.cos(2 * math.pi * k / segs), y_o_f, DPAD_CZ + r_o * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
    ring_f_i = [bm_out.verts.new((DPAD_CX + r_i * math.cos(2 * math.pi * k / segs), y_o_f, DPAD_CZ + r_i * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
    ring_b_o = [bm_out.verts.new((DPAD_CX + r_o * math.cos(2 * math.pi * k / segs), y_o_b, DPAD_CZ + r_o * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
    ring_b_i = [bm_out.verts.new((DPAD_CX + r_i * math.cos(2 * math.pi * k / segs), y_o_b, DPAD_CZ + r_i * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
    for k in range(segs):
        k2 = (k + 1) % segs
        bm_out.faces.new([ring_f_i[k], ring_f_i[k2], ring_f_o[k2], ring_f_o[k]])
        bm_out.faces.new([ring_b_o[k], ring_b_o[k2], ring_b_i[k2], ring_b_i[k]])
        bm_out.faces.new([ring_f_o[k], ring_f_o[k2], ring_b_o[k2], ring_b_o[k]])
        bm_out.faces.new([ring_b_i[k], ring_b_i[k2], ring_f_i[k2], ring_f_i[k]])
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    mat_outer = mats["accent"] if is_black else mats["body_recess"]
    objs.append(create_mesh_obj(f"{prefix}_DpadOuterRing", bm_out, col, mat=mat_outer, sharp_deg=45.0))

    # 2a. Concave 4-way navigation ring Base substrate (back cap at -6.10 separates cleanly from OuterRing -5.76)
    ro_r = DPAD_RING_OD * 0.5
    ri_r = DPAD_RING_ID * 0.5
    bm_db = bmesh.new()
    prof_b = [
        (ro_r - 0.04 * MM, -6.66 * MM),
        (ro_r - 0.35 * MM, -6.72 * MM),
        (0.5 * (ro_r + ri_r), -6.58 * MM),
        (ri_r + 0.30 * MM, -6.48 * MM),
        (ri_r + 0.04 * MM, -6.50 * MM),
        (ri_r + 0.04 * MM, -6.10 * MM),
        (ro_r - 0.04 * MM, -6.10 * MM),
    ]
    rings_b = [[bm_db.verts.new((DPAD_CX + rad * math.cos(2 * math.pi * k / segs), yy, DPAD_CZ + rad * math.sin(2 * math.pi * k / segs))) for k in range(segs)] for rad, yy in prof_b]
    for p in range(len(rings_b)):
        p2 = (p + 1) % len(rings_b)
        for k in range(segs):
            k2 = (k + 1) % segs
            bm_db.faces.new([rings_b[p][k], rings_b[p][k2], rings_b[p2][k2], rings_b[p2][k]])
    bmesh.ops.recalc_face_normals(bm_db, faces=bm_db.faces)
    objs.append(create_mesh_obj(f"{prefix}_DpadRing_Base", bm_db, col, mat=mats["keycap"], sharp_deg=42.0))

    # 2b. Concave 4-way navigation ring Crystal PMMA Cap (16-point smooth spline cross-section)
    bm_dc = bmesh.new()
    prof_c = [
        (ro_r, -6.70 * MM),
        (ro_r - 0.06 * MM, -6.90 * MM),
        (ro_r - 0.20 * MM, -7.05 * MM),
        (ro_r - 0.45 * MM, -7.13 * MM),
        (ro_r - 0.85 * MM, -7.14 * MM),
        (0.58 * ro_r + 0.42 * ri_r, -7.06 * MM),
        (0.44 * ro_r + 0.56 * ri_r, -6.98 * MM),
        (ri_r + 0.65 * MM, -6.94 * MM),
        (ri_r + 0.26 * MM, -6.95 * MM),
        (ri_r + 0.05 * MM, -6.92 * MM),
        (ri_r + 0.02 * MM, -6.76 * MM),
        (ri_r + 0.02 * MM, -6.52 * MM),
        (ri_r + 0.35 * MM, -6.51 * MM),
        (0.5 * (ro_r + ri_r), -6.62 * MM),
        (ro_r - 0.35 * MM, -6.75 * MM),
        (ro_r, -6.68 * MM),
    ]
    rings_c = [[bm_dc.verts.new((DPAD_CX + rad * math.cos(2 * math.pi * k / segs), yy, DPAD_CZ + rad * math.sin(2 * math.pi * k / segs))) for k in range(segs)] for rad, yy in prof_c]
    for p in range(len(rings_c)):
        p2 = (p + 1) % len(rings_c)
        for k in range(segs):
            k2 = (k + 1) % segs
            bm_dc.faces.new([rings_c[p][k], rings_c[p][k2], rings_c[p2][k2], rings_c[p2][k]])
    bmesh.ops.recalc_face_normals(bm_dc, faces=bm_dc.faces)
    ob_dc = create_mesh_obj(f"{prefix}_DpadRing_CrystalCap", bm_dc, col, mat=mats["crystal_cap"], sharp_deg=65.0)
    ob_dc.visible_shadow = False
    objs.append(ob_dc)

    # 3a. Printed OK center button Base substrate (back cap at -6.16 separates cleanly from DpadRing -6.10)
    r_ok = DPAD_OK_D * 0.5
    bm_ok_b = make_prism_y_bm(circle_2d(DPAD_CX, DPAD_CZ, r_ok - 0.04 * MM, segs), -6.66 * MM, -6.16 * MM)
    ob_ok_b = create_mesh_obj(f"{prefix}_DpadOK_Base", bm_ok_b, col, mat=mats["dpad_ok"], sharp_deg=42.0)
    project_planar_uv(ob_ok_b, "-Y", DPAD_CX - r_ok, DPAD_CX + r_ok, DPAD_CZ - r_ok, DPAD_CZ + r_ok, flip_x=False)
    objs.append(ob_ok_b)

    # 3b. Domed Crystal OK center Cap peaking at Y = -7.22 mm (+0.42 mm proud!)
    bm_ok_c = bmesh.new()
    append_pillowed_dome(bm_ok_c, circle_2d(DPAD_CX, DPAD_CZ, r_ok, segs), DPAD_CX, DPAD_CZ, -6.68 * MM, -6.96 * MM, -7.22 * MM)
    bmesh.ops.recalc_face_normals(bm_ok_c, faces=bm_ok_c.faces)
    ob_ok_c = create_mesh_obj(f"{prefix}_DpadOK_CrystalCap", bm_ok_c, col, mat=mats["crystal_cap"], sharp_deg=65.0)
    ob_ok_c.visible_shadow = False
    objs.append(ob_ok_c)

    return objs
