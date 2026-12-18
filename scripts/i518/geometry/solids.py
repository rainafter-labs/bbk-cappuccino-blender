# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""将轮廓挤出为封闭网格，统一处理倒角与凸面。"""

import bmesh


def make_prism_y_bm(
    pts_xz: list, y0: float, y1: float, bevel_front: float = 0.0, bevel_back: float = 0.0, segs: int = 2
) -> bmesh.types.BMesh:
    """沿机身厚度方向拉伸闭合轮廓。"""
    bm = bmesh.new()
    n = len(pts_xz)
    v_f = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    v_b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    bm.faces.new(list(reversed(v_f)))
    bm.faces.new(v_b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_f[i], v_f[j], v_b[j], v_b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_front > 0 or bevel_back > 0:
        bm.edges.ensure_lookup_table()
        if bevel_front > 0:
            edges_f = [e for e in bm.edges if all(abs(v.co.y - y0) < 1e-6 for v in e.verts)]
            bmesh.ops.bevel(
                bm,
                geom=edges_f,
                offset=bevel_front,
                segments=segs,
                affect="EDGES",
                clamp_overlap=True,
                profile=0.5,
            )
        if bevel_back > 0:
            edges_b = [e for e in bm.edges if all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
            bmesh.ops.bevel(
                bm,
                geom=edges_b,
                offset=bevel_back,
                segments=segs,
                affect="EDGES",
                clamp_overlap=True,
                profile=0.5,
            )
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_prism_z_bm(
    pts_xy: list, z0: float, z1: float, bevel_bot: float = 0.0, segs: int = 2
) -> bmesh.types.BMesh:
    """沿机身高度方向拉伸底部开孔轮廓。"""
    bm = bmesh.new()
    n = len(pts_xy)
    v_bot = [bm.verts.new((x, y, z0)) for x, y in pts_xy]
    v_top = [bm.verts.new((x, y, z1)) for x, y in pts_xy]
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_bot[i], v_bot[j], v_top[j], v_top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_bot > 0:
        bm.edges.ensure_lookup_table()
        edges_b = [e for e in bm.edges if all(abs(v.co.z - z0) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(
            bm, geom=edges_b, offset=bevel_bot, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5
        )
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_ring_y_bm(
    outer_xz: list,
    inner_xz: list,
    y0: float,
    y1: float,
    bevel_front: float = 0.0,
    bevel_back: float = 0.0,
    segs: int = 2,
) -> bmesh.types.BMesh:
    """连接等点数的内外环，形成封闭边框。"""
    bm = bmesh.new()
    n = len(outer_xz)
    assert len(inner_xz) == n
    vo_f = [bm.verts.new((x, y0, z)) for x, z in outer_xz]
    vo_b = [bm.verts.new((x, y1, z)) for x, z in outer_xz]
    vi_f = [bm.verts.new((x, y0, z)) for x, z in inner_xz]
    vi_b = [bm.verts.new((x, y1, z)) for x, z in inner_xz]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([vo_f[j], vo_f[i], vi_f[i], vi_f[j]])
        bm.faces.new([vo_b[i], vo_b[j], vi_b[j], vi_b[i]])
        bm.faces.new([vo_f[i], vo_f[j], vo_b[j], vo_b[i]])
        bm.faces.new([vi_f[j], vi_f[i], vi_b[i], vi_b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_front > 0:
        edges_f = [e for e in bm.edges if all(abs(v.co.y - y0) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(
            bm, geom=edges_f, offset=bevel_front, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5
        )
    if bevel_back > 0:
        edges_b = [e for e in bm.edges if all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(
            bm, geom=edges_b, offset=bevel_back, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def append_pillowed_dome(
    bm: bmesh.types.BMesh, pts_xz: list, kx: float, kz: float, y_base: float, y_rim: float, y_apex: float
) -> None:
    """向正面逐圈抬升，构造透明键帽的连续凸面。"""
    n = len(pts_xz)
    dy = y_apex - y_rim
    rings = [
        (1.000, y_base),
        (1.000, y_rim),
        (0.975, y_rim + dy * 0.24),
        (0.920, y_rim + dy * 0.50),
        (0.830, y_rim + dy * 0.72),
        (0.680, y_rim + dy * 0.87),
        (0.450, y_rim + dy * 0.96),
        (0.180, y_apex),
    ]
    v_loops = []
    for scale_xy, yy in rings:
        loop = [bm.verts.new((kx + (px - kx) * scale_xy, yy, kz + (pz - kz) * scale_xy)) for px, pz in pts_xz]
        v_loops.append(loop)

    for r_i in range(len(v_loops) - 1):
        l0, l1 = v_loops[r_i], v_loops[r_i + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([l1[i], l1[j], l0[j], l0[i]])
    bm.faces.new(list(reversed(v_loops[-1])))
    bm.faces.new(v_loops[0])
