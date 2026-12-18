# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""背壳与摄像头底座共用连续网格，接口面板也从相同的曲面切出。"""

import math

import bmesh
import bpy

from i518.dimensions import (
    CAM_BEZEL_ID,
    CAM_CRING_ID,
    CAM_CRING_OD,
    CAM_CX,
    CAM_CZ,
    GRIP_CX,
    GRIP_CZ,
    GRIP_H,
    GRIP_W,
    HALF_W,
    MM,
    PIN_CX,
    PIN_CZ,
    PIN_D,
    R_CORNER,
    SPK_CX,
    SPK_CZ,
    SPK_L,
    SPK_TILT_RAD,
    SPK_W,
    UBAY_HW_OUTER,
    UBAY_R_OUTER,
    UBAY_Y_BACK_OUTER,
    Y_BACK_BASE,
    Y_BACK_CREST,
    Z_SHELL_BOT,
    H,
)
from i518.geometry.mesh import (
    apply_boolean_ops,
    create_mesh_obj,
    finish_mesh,
    project_planar_uv,
)
from i518.geometry.profiles import back_surface_y, circle_2d, pill_2d
from i518.geometry.solids import make_prism_y_bm, make_prism_z_bm


def build_back_c_ring_geom(r_out: float, r_in: float, thick: float, y_offset: float) -> bmesh.types.BMesh:
    """装饰环贴合背壳，开口对准小圆孔。"""
    bm = bmesh.new()
    segs = 60
    # 背视图向右为 −X，小圆孔在右下方，故开口中心取 −20.5°。
    a_start = math.radians(-6.0)
    a_end = math.radians(325.0)
    ring_f_o, ring_f_i, ring_b_o, ring_b_i = [], [], [], []
    for k in range(segs + 1):
        a = a_start + (a_end - a_start) * (k / segs)
        dx = -math.cos(a)
        dz = math.sin(a)
        xo, zo = CAM_CX + r_out * dx, CAM_CZ + r_out * dz
        xi, zi = CAM_CX + r_in * dx, CAM_CZ + r_in * dz
        yb_o = back_surface_y(xo, zo) + y_offset
        yb_i = back_surface_y(xi, zi) + y_offset
        ring_b_o.append(bm.verts.new((xo, yb_o, zo)))
        ring_b_i.append(bm.verts.new((xi, yb_i, zi)))
        ring_f_o.append(bm.verts.new((xo, yb_o - thick, zo)))
        ring_f_i.append(bm.verts.new((xi, yb_i - thick, zi)))

    for k in range(segs):
        bm.faces.new([ring_b_o[k], ring_b_o[k + 1], ring_b_i[k + 1], ring_b_i[k]])
        bm.faces.new([ring_f_o[k + 1], ring_f_o[k], ring_f_i[k], ring_f_i[k + 1]])
        bm.faces.new([ring_b_o[k + 1], ring_b_o[k], ring_f_o[k], ring_f_o[k + 1]])
        bm.faces.new([ring_b_i[k], ring_b_i[k + 1], ring_f_i[k + 1], ring_f_i[k]])
    bm.faces.new([ring_b_o[0], ring_b_i[0], ring_f_i[0], ring_f_o[0]])
    bm.faces.new([ring_b_i[-1], ring_b_o[-1], ring_f_o[-1], ring_f_i[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_back_shell_master_bm(with_camera_boss: bool = False) -> bmesh.types.BMesh:
    """背壳和接口面板从同一片网格分割，避免两套采样在接缝处产生高光断层。

    镜头座只在背盖上生成。20×14 的窗口恰有 68 个边界点，可以与镜头
    圆环逐点连接，避免在高光最强的位置留下布尔切割的细长三角面。
    """
    bm = bmesh.new()

    nx_in = 56
    nz_in = 108
    n_rings = 18
    z_bot = Z_SHELL_BOT

    x_in_min, x_in_max = -(HALF_W - R_CORNER), (HALF_W - R_CORNER)
    z_in_min, z_in_max = z_bot + R_CORNER, H - R_CORNER

    xs_in = [x_in_min + (x_in_max - x_in_min) * i / nx_in for i in range(nx_in + 1)]
    zs_in = [z_in_min + (z_in_max - z_in_min) * j / nz_in for j in range(nz_in + 1)]

    # 窗口左缘必须避开旁边的小圆孔，否则切孔会截断镜座的过渡面。
    cam_i0, cam_i1 = 20, 40
    cam_j0, cam_j1 = 79, 93

    in_verts = {}
    for i, x in enumerate(xs_in):
        for j, z in enumerate(zs_in):
            if with_camera_boss and (cam_i0 < i < cam_i1 and cam_j0 < j < cam_j1):
                continue
            in_verts[(i, j)] = bm.verts.new((x, back_surface_y(x, z), z))

    for i in range(nx_in):
        for j in range(nz_in):
            if with_camera_boss and (cam_i0 <= i < cam_i1 and cam_j0 <= j < cam_j1):
                continue
            bm.faces.new(
                [in_verts[(i, j)], in_verts[(i + 1, j)], in_verts[(i + 1, j + 1)], in_verts[(i, j + 1)]]
            )

    if with_camera_boss:
        # 按周向收集窗口边缘的 68 个点，保持与内环相同的绕序。
        perim = []
        for i in range(cam_i0, cam_i1):
            perim.append(in_verts[(i, cam_j0)])
        for j in range(cam_j0, cam_j1):
            perim.append(in_verts[(cam_i1, j)])
        for i in range(cam_i1, cam_i0, -1):
            perim.append(in_verts[(i, cam_j1)])
        for j in range(cam_j1, cam_j0, -1):
            perim.append(in_verts[(cam_i0, j)])

        m_cam = len(perim)
        angles = [math.atan2(v.co.z - CAM_CZ, v.co.x - CAM_CX) for v in perim]

        # 镜座由贴合背壳的过渡圆角逐步转为具有固定高度的镜筒内壁。
        # 元组依次为半径、相对背壳的高度和绝对 Y 坐标，后两者只取其一。
        r_open = CAM_BEZEL_ID * 0.5  # 5.28 mm inner aperture wall
        boss_rings_spec = [
            (6.55 * MM, 0.000 * MM, None),
            (6.30 * MM, 0.018 * MM, None),
            (6.08 * MM, 0.072 * MM, None),
            (5.90 * MM, 0.175 * MM, None),
            (5.74 * MM, 0.315 * MM, None),
            (5.60 * MM, 0.435 * MM, None),
            (5.48 * MM, 0.495 * MM, None),
            (5.38 * MM, 0.502 * MM, None),
            (5.31 * MM, 0.470 * MM, None),
            (r_open, 0.415 * MM, None),
            (r_open, None, 6.92 * MM),
            (r_open, None, 5.20 * MM),
            (r_open, None, 3.20 * MM),
        ]

        cam_loops = [perim]
        for rad, dh, abs_y in boss_rings_spec:
            loop = []
            for a in angles:
                px = CAM_CX + rad * math.cos(a)
                pz = CAM_CZ + rad * math.sin(a)
                py = abs_y if abs_y is not None else (back_surface_y(px, pz) + dh)
                loop.append(bm.verts.new((px, py, pz)))
            cam_loops.append(loop)

        for r_idx in range(len(cam_loops) - 1):
            l0, l1 = cam_loops[r_idx], cam_loops[r_idx + 1]
            for k in range(m_cam):
                k2 = (k + 1) % m_cam
                bm.faces.new([l0[k], l0[k2], l1[k2], l1[k]])
        # 封住镜孔底部，后续切割扬声器时需要封闭实体。
        bm.faces.new(cam_loops[-1])

    # 与中框每个圆角的 12 段对齐，在相邻采样点之间再补一个点。
    corner_segs = 24
    inner_ring = []
    out_dirs = []
    for i in range(nx_in):
        inner_ring.append(in_verts[(i, 0)])
        out_dirs.append((0.0, -1.0))
    for k in range(corner_segs):
        a = -math.pi * 0.5 + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(nx_in, 0)])
        out_dirs.append((math.cos(a), math.sin(a)))
    for j in range(nz_in):
        inner_ring.append(in_verts[(nx_in, j)])
        out_dirs.append((1.0, 0.0))
    for k in range(corner_segs):
        a = 0.0 + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(nx_in, nz_in)])
        out_dirs.append((math.cos(a), math.sin(a)))
    for i in range(nx_in, 0, -1):
        inner_ring.append(in_verts[(i, nz_in)])
        out_dirs.append((0.0, 1.0))
    for k in range(corner_segs):
        a = math.pi * 0.5 + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(0, nz_in)])
        out_dirs.append((math.cos(a), math.sin(a)))
    for j in range(nz_in, 0, -1):
        inner_ring.append(in_verts[(0, j)])
        out_dirs.append((-1.0, 0.0))
    for k in range(corner_segs):
        a = math.pi + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(0, 0)])
        out_dirs.append((math.cos(a), math.sin(a)))

    m_perim = len(inner_ring)
    ring_verts = [inner_ring]
    for r_i in range(1, n_rings + 1):
        u = r_i / n_rings
        d_frac = (1.0 - u) ** 2.2
        rad = R_CORNER * (1.0 - d_frac)
        cur = []
        for idx in range(m_perim):
            v0 = inner_ring[idx]
            dx, dz = out_dirs[idx]
            x = v0.co.x + dx * rad
            z = v0.co.z + dz * rad
            y = back_surface_y(x, z) if r_i < n_rings else (Y_BACK_BASE + 0.04 * MM)
            cur.append(bm.verts.new((x, y, z)))
        ring_verts.append(cur)

    for r_i in range(n_rings):
        r0, r1 = ring_verts[r_i], ring_verts[r_i + 1]
        for idx in range(m_perim):
            jdx = (idx + 1) % m_perim
            if r0[idx] == r0[jdx]:
                bm.faces.new([r0[idx], r1[idx], r1[jdx]])
            else:
                bm.faces.new([r0[idx], r1[idx], r1[jdx], r0[jdx]])

    outer_top = ring_verts[-1]
    outer_bot = [bm.verts.new((v.co.x, Y_BACK_BASE, v.co.z)) for v in outer_top]
    for idx in range(m_perim):
        jdx = (idx + 1) % m_perim
        bm.faces.new([outer_top[idx], outer_bot[idx], outer_bot[jdx], outer_top[jdx]])
    bm.faces.new(list(reversed(outer_bot)))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_ubay_volume_bm(
    hw: float, y_front: float, y_back: float, r_corner: float, z0: float, z1: float, segs: int = 12
) -> bmesh.types.BMesh:
    """生成底板切割体，靠中框一侧用直角，背面两角取圆弧。"""
    pts_xy = [
        (-hw, y_front),
        (+hw, y_front),
    ]
    for k in range(segs + 1):
        a = (math.pi * 0.5) * (k / segs)
        px = (hw - r_corner) + r_corner * math.cos(a)
        py = (y_back - r_corner) + r_corner * math.sin(a)
        if math.hypot(px - pts_xy[-1][0], py - pts_xy[-1][1]) > 1e-6:
            pts_xy.append((px, py))
    for k in range(segs + 1):
        a = math.pi * 0.5 + (math.pi * 0.5) * (k / segs)
        px = -(hw - r_corner) + r_corner * math.cos(a)
        py = (y_back - r_corner) + r_corner * math.sin(a)
        if math.hypot(px - pts_xy[-1][0], py - pts_xy[-1][1]) > 1e-6:
            pts_xy.append((px, py))
    if len(pts_xy) > 1 and math.hypot(pts_xy[0][0] - pts_xy[-1][0], pts_xy[0][1] - pts_xy[-1][1]) <= 1e-6:
        pts_xy.pop()
    return make_prism_z_bm(pts_xy, z0, z1)


def build_back_cover_mesh(name: str, col, mat) -> bpy.types.Object:
    """在整体背盖上切出装饰槽、声孔和底板空间。"""
    bm = make_back_shell_master_bm(with_camera_boss=True)
    ob = create_mesh_obj(name, bm, col, mat=mat, sharp_deg=38.0, weighted_normal=False)

    # 镜座已并入曲面，仅对独立开口执行布尔差。
    ops = [
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_cring_cut",
                build_back_c_ring_geom(
                    CAM_CRING_OD * 0.5 + 0.06 * MM, CAM_CRING_ID * 0.5 - 0.06 * MM, 1.30 * MM, 0.50 * MM
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_pin_cut",
                make_prism_y_bm(
                    circle_2d(PIN_CX, PIN_CZ, PIN_D * 0.5, 28), Y_BACK_BASE + 2.0 * MM, Y_BACK_CREST + 2.0 * MM
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_spk_cut",
                make_prism_y_bm(
                    pill_2d(SPK_CX, SPK_CZ, SPK_L, SPK_W, SPK_TILT_RAD, 12),
                    Y_BACK_BASE + 2.0 * MM,
                    Y_BACK_CREST + 2.0 * MM,
                ),
                col,
                weighted_normal=False,
            ),
        ),
        (
            "DIFFERENCE",
            create_mesh_obj(
                "_tmp_ubay_cut",
                make_ubay_volume_bm(
                    UBAY_HW_OUTER, Y_BACK_BASE - 1.0 * MM, UBAY_Y_BACK_OUTER, UBAY_R_OUTER, -1.0 * MM, 3.70 * MM
                ),
                col,
                weighted_normal=False,
            ),
        ),
    ]
    apply_boolean_ops(ob, ops, solver="EXACT")

    # 防滑凸条与背壳合并，避免两层共面。
    y_grip_base = back_surface_y(GRIP_CX, GRIP_CZ) - 1.10 * MM
    y_grip_top = min(Y_BACK_CREST - 0.01 * MM, back_surface_y(GRIP_CX, GRIP_CZ) + 0.18 * MM)
    bm_grip = make_prism_y_bm(
        pill_2d(GRIP_CX, GRIP_CZ, GRIP_W, GRIP_H, 0.0, 10),
        y_grip_base,
        y_grip_top,
        bevel_back=0.14 * MM,
        segs=2,
    )
    ob_grip = create_mesh_obj("_tmp_grip_union", bm_grip, col, weighted_normal=False)
    apply_boolean_ops(ob, [("UNION", ob_grip)], solver="EXACT")

    # 角部扇形面比相邻四边形小得多，按面面积加权会把高光拉向直边。
    # 装饰槽切口附近存在连续的短边，按退化边阈值合并，避免不同合并顺序改变面数。
    finish_mesh(ob, sharp_deg=38.0, weighted_normal=False, merge_dist=0.005 * MM)
    project_planar_uv(ob, "+Y", -HALF_W, HALF_W, 0.0, H, flip_x=True)
    return ob


def build_back_c_ring(name: str, col, mat) -> bpy.types.Object:
    """将装饰环嵌入背盖凹槽。"""
    bm = build_back_c_ring_geom(CAM_CRING_OD * 0.5, CAM_CRING_ID * 0.5, 0.55 * MM, -0.02 * MM)
    return create_mesh_obj(name, bm, col, mat=mat, sharp_deg=45.0, weighted_normal=True)
