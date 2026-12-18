# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""构建键盘底座与透明键帽，保持导出时可分离的网格岛。"""

import bmesh

from i518.components.navigation import build_dpad_assembly, build_unified_softkey_pair
from i518.dimensions import (
    KP_BAR_W,
    KP_BAR_ZS,
    KP_CZ,
    KP_H,
    KP_W,
    MM,
    SOFT_CZ,
    SOFT_KEY_W,
    SOFT_X,
)
from i518.geometry.mesh import (
    apply_boolean_ops,
    create_mesh_obj,
    finish_mesh,
    project_planar_uv,
)
from i518.geometry.profiles import custom_corner_rect_2d, pill_2d
from i518.geometry.solids import append_pillowed_dome, make_prism_y_bm


def build_keypad_pair(prefix: str, col, base_mat, cap_mat) -> list:
    """Build 2-layer protruding crystal keypad: opaque printed substrate + refractive domed acrylic caps."""
    col_bounds = [(-18.60 * MM, -6.27 * MM), (-6.13 * MM, +6.13 * MM), (+6.27 * MM, +18.60 * MM)]
    row_bounds = [
        (21.20 * MM, 26.60 * MM),
        (15.72 * MM, 21.06 * MM),
        (10.22 * MM, 15.58 * MM),
        (4.70 * MM, 10.08 * MM),
    ]

    bm_base = bmesh.new()
    bm_cap = bmesh.new()

    for r_i, (z0, z1) in enumerate(row_bounds):
        for c_i, (x0, x1) in enumerate(col_bounds):
            r_tl = 1.95 * MM if (r_i == 0 and c_i == 0) else 0.30 * MM
            r_tr = 1.95 * MM if (r_i == 0 and c_i == 2) else 0.30 * MM
            r_bl = 1.95 * MM if (r_i == 3 and c_i == 0) else 0.30 * MM
            r_br = 1.95 * MM if (r_i == 3 and c_i == 2) else 0.30 * MM

            # Opaque base substrate (inset 0.05 mm inside acrylic footprint, Y in [-6.66 .. -6.28])
            ins = 0.05 * MM
            pts_b = custom_corner_rect_2d(
                x0 + ins, x1 - ins, z0 + ins, z1 - ins,
                max(0.20 * MM, r_tl - ins), max(0.20 * MM, r_tr - ins),
                max(0.20 * MM, r_bl - ins), max(0.20 * MM, r_br - ins),
            )
            nb = len(pts_b)
            vb_b = [bm_base.verts.new((px, -6.28 * MM, pz)) for px, pz in pts_b]
            vb_f = [bm_base.verts.new((px, -6.66 * MM, pz)) for px, pz in pts_b]
            bm_base.faces.new(vb_b)
            bm_base.faces.new(list(reversed(vb_f)))
            for i in range(nb):
                j = (i + 1) % nb
                bm_base.faces.new([vb_f[i], vb_f[j], vb_b[j], vb_b[i]])

            # Thick crystal-clear curved PMMA dome cap (Y in [-6.68 .. -7.18], +0.38mm proud of Y_FRONT!)
            pts_c = custom_corner_rect_2d(x0, x1, z0, z1, r_tl, r_tr, r_bl, r_br)
            kx, kz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            append_pillowed_dome(bm_cap, pts_c, kx, kz, -6.68 * MM, -6.92 * MM, -7.18 * MM)

    bmesh.ops.recalc_face_normals(bm_base, faces=bm_base.faces)
    ob_base = create_mesh_obj(f"{prefix}_NumericKeys_Base", bm_base, col, mat=base_mat, sharp_deg=42.0, weighted_normal=False)

    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    ob_cap = create_mesh_obj(f"{prefix}_NumericKeys_CrystalCap", bm_cap, col, mat=cap_mat, sharp_deg=65.0, weighted_normal=False)

    # Boolean-notch the 3 horizontal bar channels into BOTH CrystalCap & Base cleanly (0.88 mm channel for 0.80 mm bar)
    for idx_t, (target_ob, y_min_b) in enumerate([(ob_cap, -7.40 * MM), (ob_base, -6.72 * MM)]):
        bar_cuts = [
            ("DIFFERENCE", create_mesh_obj(f"_tmp_kbar_{idx_t}_{i}", make_prism_y_bm(pill_2d(0.0, bz, KP_BAR_W + 0.08 * MM, 0.88 * MM, 0.0, 8), y_min_b, -6.20 * MM), col, weighted_normal=False))
            for i, bz in enumerate(KP_BAR_ZS)
        ]
        apply_boolean_ops(target_ob, bar_cuts, solver="EXACT")

    # 先切槽再投影。否则布尔运算新增的面会带入切割体的 UV，字印会沿键缝拉伸。
    finish_mesh(ob_base, sharp_deg=42.0, weighted_normal=True)
    project_planar_uv(ob_base, "-Y", -KP_W * 0.5, KP_W * 0.5, KP_CZ - KP_H * 0.5, KP_CZ + KP_H * 0.5, flip_x=False)

    finish_mesh(ob_cap, sharp_deg=65.0, weighted_normal=True)
    ob_cap.visible_shadow = False
    return [ob_base, ob_cap]


def build_controls(prefix, col, mats, is_black):
    objs = []
    # 5. Two-Layer Protruding Crystal Keys + Unified Softkeys + Accent Bars + D-pad
    objs.extend(build_keypad_pair(prefix, col, mats["keypad"], mats["crystal_cap"]))
    objs.extend(build_unified_softkey_pair(prefix, "L", -SOFT_X, col, mats["soft_l"], mats["crystal_cap"]))
    objs.extend(build_unified_softkey_pair(prefix, "R", +SOFT_X, col, mats["soft_r"], mats["crystal_cap"]))
    objs.extend(build_dpad_assembly(prefix, col, mats, is_black))

    # 3 Keypad horizontal metallic/orange bars nestled cleanly in notched crystal seams
    for idx, bz in enumerate(KP_BAR_ZS, 1):
        bm_bar = make_prism_y_bm(pill_2d(0.0, bz, KP_BAR_W, 0.80 * MM, 0.0, 8), -7.10 * MM, -6.00 * MM, bevel_front=0.16 * MM, segs=2)
        objs.append(create_mesh_obj(f"{prefix}_KeypadBar_{idx}", bm_bar, col, mat=mats["accent"], sharp_deg=45.0))

    # 2 Asymmetric inlaid horizontal bars embedded partway into the outer side of unified Softkey L/R
    bar_w_s = 3.98 * MM
    bm_sb_l = make_prism_y_bm(pill_2d(-SOFT_X - SOFT_KEY_W * 0.5 + bar_w_s * 0.5, SOFT_CZ, bar_w_s, 0.80 * MM, 0.0, 8), -7.12 * MM, -6.00 * MM, bevel_front=0.16 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_SoftkeyBar_L", bm_sb_l, col, mat=mats["accent"], sharp_deg=45.0))
    bm_sb_r = make_prism_y_bm(pill_2d(+SOFT_X + SOFT_KEY_W * 0.5 - bar_w_s * 0.5, SOFT_CZ, bar_w_s, 0.80 * MM, 0.0, 8), -7.12 * MM, -6.00 * MM, bevel_front=0.16 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_SoftkeyBar_R", bm_sb_r, col, mat=mats["accent"], sharp_deg=45.0))

    return objs
