#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""Parametric, verifiable Blender 5.3 modeling script (v3) for BBK i518 (White & Black).

All dimensions in meters (1 Blender unit = 1 meter), derived from 113.0 x 47.0 x 13.6 mm
official specifications and photogrammetric measurements of all details/white/black reference photos.

Key v3 structural refinements:
1. Conformal BottomPortPlate sliced directly from the pebble back-shell master (flush Z=0.25 mm
   bottom except smooth organic 3.5 mm boss arching to Z=0.00 mm), eliminating stepped block seams.
2. Uniform hairline 0.09 mm U-bay seam across left/right/back edges and rounded top-left/top-right corners.
3. Accurate MidFrameBand bottom notches straddling Micro-USB & 3.5 mm AudioJack_Ring directly
   with continuous front copper/orange lip and zero outer body collar inside the midframe cutouts.
4. Eliminated ScreenInnerBezel dark gray wall; full 38.0 x 50.0 mm ScreenLCD recessed a subtle
   0.30 mm behind FrontShell (0.76 mm total optical recess beneath FrontGlass).

Coordinate Convention (per colorway root):
  X: [-23.5, +23.5] mm  (-X = phone left '1/4/7/*', +X = phone right '3/6/9/#')
  Y: [ -6.8,  +6.8] mm  (-Y = front faceplate, +Y = rear camera/back cover; keys dome to ~-7.18mm)
  Z: [  0.0, 113.0] mm  (Z=0 bottom 3.5mm boss base on ground plane, Z=113.0 top edge)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

MM = 0.001

# Core Envelope (meters)
W = 47.0 * MM
H = 113.0 * MM
T = 13.6 * MM
HALF_W = W * 0.5
HALF_T = T * 0.5
R_CORNER = 3.40 * MM

# Tight Sandwich Y-Layers (front -Y to back +Y; 3.jpg & 6.jpg calibrated)
Y_FRONT = -6.80 * MM
Y_GLASS_BACK = -6.38 * MM
Y_RIM_BACK = -6.36 * MM
Y_SHELL_FRONT = -6.34 * MM
Y_SHELL_BACK = -2.28 * MM
Y_MID_FRONT = -2.24 * MM
Y_MID_BACK = +0.26 * MM
Y_BACK_BASE = +0.30 * MM
Y_BACK_CREST = +6.80 * MM

# Front Feature Coordinates (1.jpg calibrated: Screen 38.0 mm > Keypad 37.2 mm)
EAR_CX, EAR_CZ = 0.0 * MM, 107.80 * MM
EAR_W, EAR_H = 7.40 * MM, 1.05 * MM

SCR_CX, SCR_CZ = 0.0 * MM, 77.30 * MM
SCR_WIN_W, SCR_WIN_H = 38.00 * MM, 50.00 * MM
SCR_LCD_W, SCR_LCD_H = 36.90 * MM, 49.20 * MM  # Exact 3:4 QVGA active opening inside black inner bezel
Y_LCD_FRONT = -5.64 * MM  # 0.70 mm behind FrontShell (-6.34 mm), 1.16 mm beneath FrontGlass (-6.80 mm)

DPAD_CX, DPAD_CZ = 0.0 * MM, 36.95 * MM
DPAD_WELL_D_W = 16.06 * MM
DPAD_WELL_D_B = 16.90 * MM
DPAD_RING_OD = 15.76 * MM
DPAD_RING_ID = 7.86 * MM
DPAD_OK_D = 7.50 * MM

SOFT_X = 14.55 * MM
SOFT_CZ = 36.95 * MM
SOFT_WELL_W, SOFT_WELL_H = 6.74 * MM, 13.29 * MM
SOFT_KEY_W, SOFT_KEY_H = 6.50 * MM, 13.05 * MM

KP_CX, KP_CZ = 0.0 * MM, 15.65 * MM
KP_W, KP_H = 37.20 * MM, 21.90 * MM
KP_WELL_W, KP_WELL_H = 37.44 * MM, 22.14 * MM
KP_R = 2.05 * MM
KP_BAR_W = 25.20 * MM
KP_BAR_ZS = [21.13 * MM, 15.65 * MM, 10.15 * MM]

# Rear Feature Coordinates (2.jpg & 9.jpg calibrated)
CAM_CX, CAM_CZ = +1.25 * MM, 87.95 * MM
CAM_CRING_OD = 18.65 * MM
CAM_CRING_ID = 17.55 * MM
CAM_BEZEL_OD = 11.40 * MM
CAM_BEZEL_ID = 10.56 * MM
CAM_BEZEL_TOP_Y = 7.20 * MM    # 一体成型机身凸起顶峰（相对局部背盖曲面 ~6.70 mm 凸起约 0.50 mm）
CAM_COVER_GLASS_Y = 7.11 * MM  # 外层保护玻璃顶面（略低于一体凸起顶唇 0.09 mm 防刮保护）

PIN_CX, PIN_CZ = -7.50 * MM, 84.75 * MM
PIN_D = 2.45 * MM

SPK_CX, SPK_CZ = -13.40 * MM, 82.55 * MM
SPK_L, SPK_W = 7.90 * MM, 2.45 * MM
SPK_TILT_RAD = math.radians(+21.0)  # Downward-right slope in rear view collinear with pinhole & cam

GRIP_CX, GRIP_CZ = 0.0 * MM, 10.65 * MM
GRIP_W, GRIP_H = 10.20 * MM, 1.15 * MM

# Bottom Charging & Audio Bay (white/8.webp, black/6.webp, white/17.webp, details/2.jpg,5.jpg,9.jpg calibrated)
Z_SHELL_BOT = 0.25 * MM  # Outer shell/midframe/plate floor flush at Z=0.25 mm; 3.5mm boss arches to Z=0.00
UBAY_HW_OUTER = 16.65 * MM
UBAY_Y_BACK_OUTER = 4.90 * MM
UBAY_R_OUTER = 1.55 * MM
UBAY_SEAM = 0.09 * MM
UBAY_HW_INNER = UBAY_HW_OUTER - UBAY_SEAM
UBAY_Y_BACK_INNER = UBAY_Y_BACK_OUTER - UBAY_SEAM
UBAY_R_INNER = UBAY_R_OUTER - UBAY_SEAM

MIC_X, MIC_Y, MIC_D = -12.95 * MM, +2.45 * MM, 1.25 * MM
USB_X, USB_Y, USB_W, USB_H = -4.85 * MM, +0.58 * MM, 7.60 * MM, 2.55 * MM
JACK_X, JACK_Y, JACK_OD, JACK_ID = +6.95 * MM, +1.25 * MM, 4.75 * MM, 3.55 * MM
LAN_X, LAN_Y, LAN_W, LAN_H = +13.35 * MM, +2.55 * MM, 2.45 * MM, 1.15 * MM

TEX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "textures"))


# ---------------------------------------------------------------------------
# 2D Profiles & Surface Math
# ---------------------------------------------------------------------------

def rounded_rect_2d(cx: float, cz: float, w: float, h: float, r: float, segs: int = 10) -> list:
    """Return CCW 2D (x, z) points for a rounded rectangle centered at (cx, cz), deduplicated."""
    hw, hh = w * 0.5, h * 0.5
    r = min(r, hw, hh)
    pts = []
    corners = [
        (cx + hw - r, cz + hh - r, 0.0, math.pi * 0.5),
        (cx - hw + r, cz + hh - r, math.pi * 0.5, math.pi),
        (cx - hw + r, cz - hh + r, math.pi, math.pi * 1.5),
        (cx + hw - r, cz - hh + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for ox, oz, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            px, pz = ox + r * math.cos(a), oz + r * math.sin(a)
            if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
                pts.append((px, pz))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    return pts


def custom_corner_rect_2d(x0: float, x1: float, z0: float, z1: float,
                          r_tl: float, r_tr: float, r_bl: float, r_br: float) -> list:
    """Return CCW rounded rectangle outline with independent corner radii."""
    pts = []
    specs = [
        (x1 - r_tr, z1 - r_tr, r_tr, 0.0, math.pi * 0.5),
        (x0 + r_tl, z1 - r_tl, r_tl, math.pi * 0.5, math.pi),
        (x0 + r_bl, z0 + r_bl, r_bl, math.pi, math.pi * 1.5),
        (x1 - r_br, z0 + r_br, r_br, math.pi * 1.5, math.pi * 2.0),
    ]
    for ox, oz, rad, a0, a1 in specs:
        nseg = 8 if rad > 0.6 * MM else 3
        for k in range(nseg + 1):
            a = a0 + (a1 - a0) * (k / nseg)
            px, pz = ox + rad * math.cos(a), oz + rad * math.sin(a)
            if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
                pts.append((px, pz))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    return pts


def circle_2d(cx: float, cz: float, r: float, segs: int = 48) -> list:
    return [(cx + r * math.cos(2 * math.pi * i / segs), cz + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]


def pill_2d(cx: float, cz: float, length: float, width: float, angle: float = 0.0, segs: int = 12) -> list:
    """Return clean CCW capsule/pill points without degenerate pole edges."""
    r = width * 0.5
    dx_flat = max(0.0, length * 0.5 - r)
    pts = []
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        px, pz = dx_flat + r * math.cos(a), r * math.sin(a)
        if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
            pts.append((px, pz))
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        px, pz = -dx_flat + r * math.cos(a), r * math.sin(a)
        if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
            pts.append((px, pz))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    ca, sa = math.cos(angle), math.sin(angle)
    return [(cx + x * ca - z * sa, cz + x * sa + z * ca) for x, z in pts]


def micro_usb_2d(cx: float, cy: float, w: float, h: float) -> list:
    """Trapezoidal Micro-USB profile in XY: wider back (+Y), tapered front (-Y)."""
    hw_back = w * 0.5
    hw_front = w * 0.37
    hy = h * 0.5
    return [
        (cx - hw_back, cy + hy),
        (cx - hw_back, cy + hy * 0.15),
        (cx - hw_front, cy - hy),
        (cx + hw_front, cy - hy),
        (cx + hw_back, cy + hy * 0.15),
        (cx + hw_back, cy + hy),
    ]


def signed_dist_rounded_rect(x: float, z: float, cx: float, cz: float, w: float, h: float, r: float) -> float:
    """Positive inside the rounded rect, 0 on boundary."""
    qx = abs(x - cx) - (w * 0.5 - r)
    qz = abs(z - cz) - (h * 0.5 - r)
    outside = math.hypot(max(qx, 0.0), max(qz, 0.0))
    inside = min(max(qx, qz), 0.0)
    return r - (outside + inside)


def back_surface_y(x: float, z: float) -> float:
    """Smooth pebble back cover profile rising from Y_BACK_BASE (+0.30mm) to Y_BACK_CREST (+6.80mm)."""
    body_h = H - Z_SHELL_BOT
    body_cz = Z_SHELL_BOT + body_h * 0.5
    d = signed_dist_rounded_rect(x, z, 0.0, body_cz, W, body_h, R_CORNER)
    d = max(0.0, d)
    r_sh = 6.8 * MM
    if d < r_sh:
        t = d / r_sh
        rise = (6.08 * MM) * math.sqrt(max(0.0, 1.0 - (1.0 - t) ** 2.0))
    else:
        rise = 6.08 * MM
    nx = x / HALF_W
    nz = (z - body_cz) / (body_h * 0.5)
    crown = (0.42 * MM) * max(0.0, 1.0 - nx * nx * 0.85) * max(0.0, 1.0 - nz * nz * 0.75)
    return Y_BACK_BASE + rise + crown


# ---------------------------------------------------------------------------
# Blender Scene & Mesh Helpers
# ---------------------------------------------------------------------------

def ensure_collection(name: str, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def link_obj(ob, col):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    col.objects.link(ob)


def _assign_tangent_uv_face(f, uv_layer, center_uv=(0.5, 0.5), box_span: float = 0.90):
    """Project face loops orthogonally onto the face's own tangent plane so UV area is strictly positive."""
    n = f.normal
    if n.length_squared < 1e-12:
        t1 = Vector((1.0, 0.0, 0.0))
        t2 = Vector((0.0, 1.0, 0.0))
    else:
        t1 = n.orthogonal().normalized()
        t2 = n.cross(t1).normalized()
    pts = [(l.vert.co.dot(t1), l.vert.co.dot(t2)) for l in f.loops]
    us = [p[0] for p in pts]
    vs = [p[1] for p in pts]
    cu = 0.5 * (min(us) + max(us))
    cv = 0.5 * (min(vs) + max(vs))
    span = max(max(us) - min(us), max(vs) - min(vs), 1e-6)
    s = box_span / span
    for l, (pu, pv) in zip(f.loops, pts):
        l[uv_layer].uv = (center_uv[0] + (pu - cu) * s, center_uv[1] + (pv - cv) * s)


def finish_mesh(ob, sharp_deg: float = 38.0, weighted_normal: bool = True):
    """Ensure outward normals, clean degenerate geometry, sharp edge attrs, smooth shading, and UV map."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1.5e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=5e-6)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True

    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    has_uv = any(l[uv_layer].uv.length_squared > 1e-10 for f in bm.faces for l in f.loops)
    if not has_uv:
        for f in bm.faces:
            _assign_tangent_uv_face(f, uv_layer, center_uv=(0.5, 0.5), box_span=0.90)

    bm.to_mesh(me)
    bm.free()
    me.update()

    if me.polygons and len(me.materials) > 1:
        used_idx = {p.material_index for p in me.polygons}
        for idx in range(len(me.materials) - 1, -1, -1):
            if idx not in used_idx:
                me.materials.pop(index=idx)

    bm2 = bmesh.new()
    bm2.from_mesh(me)
    bm2.edges.ensure_lookup_table()
    sh = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    ang_thr = math.radians(sharp_deg)
    for e in bm2.edges:
        is_sh = len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang_thr
        sh.data[e.index].value = is_sh
    bm2.free()

    if weighted_normal and "WeightedNormal" not in ob.modifiers:
        wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.mode = "FACE_AREA"
        wn.keep_sharp = True
        wn.weight = 50


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, col, mat=None, sharp_deg: float = 38.0, weighted_normal: bool = True):
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link_obj(ob, col)
    if mat is not None:
        ob.data.materials.append(mat)
    finish_mesh(ob, sharp_deg=sharp_deg, weighted_normal=weighted_normal)
    return ob


def make_prism_y_bm(pts_xz: list, y0: float, y1: float, bevel_front: float = 0.0, bevel_back: float = 0.0, segs: int = 2) -> bmesh.types.BMesh:
    """Create a closed manifold prism extruded along Y from y0 (-Y) to y1 (+Y)."""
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
            bmesh.ops.bevel(bm, geom=edges_f, offset=bevel_front, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
        if bevel_back > 0:
            edges_b = [e for e in bm.edges if all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
            bmesh.ops.bevel(bm, geom=edges_b, offset=bevel_back, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_prism_z_bm(pts_xy: list, z0: float, z1: float, bevel_bot: float = 0.0, segs: int = 2) -> bmesh.types.BMesh:
    """Create a closed manifold prism extruded along Z from z0 to z1."""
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
        bmesh.ops.bevel(bm, geom=edges_b, offset=bevel_bot, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_ring_y_bm(outer_xz: list, inner_xz: list, y0: float, y1: float, bevel_front: float = 0.0, bevel_back: float = 0.0, segs: int = 2) -> bmesh.types.BMesh:
    """Create a closed manifold hollow frame ring between equal-count outer & inner loops."""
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
        bmesh.ops.bevel(bm, geom=edges_f, offset=bevel_front, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
    if bevel_back > 0:
        edges_b = [e for e in bm.edges if all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=edges_b, offset=bevel_back, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def append_pillowed_dome(bm: bmesh.types.BMesh, pts_xz: list, kx: float, kz: float,
                         y_base: float, y_rim: float, y_apex: float) -> None:
    """Append an 8-ring smooth continuous pillowed dome manifold prism protruding toward -Y."""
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
        loop = [
            bm.verts.new((kx + (px - kx) * scale_xy, yy, kz + (pz - kz) * scale_xy))
            for px, pz in pts_xz
        ]
        v_loops.append(loop)

    for r_i in range(len(v_loops) - 1):
        l0, l1 = v_loops[r_i], v_loops[r_i + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([l1[i], l1[j], l0[j], l0[i]])
    bm.faces.new(list(reversed(v_loops[-1])))
    bm.faces.new(v_loops[0])


def apply_boolean_ops(target_ob, cutter_ops: list, solver: str = "EXACT"):
    """Apply DIFFERENCE/UNION booleans cleanly using temp_override and delete operand objects."""
    for idx, (op_type, cut_ob) in enumerate(cutter_ops):
        mod = target_ob.modifiers.new(f"Bool_{idx}", "BOOLEAN")
        mod.operation = op_type
        mod.solver = solver
        mod.object = cut_ob
        with bpy.context.temp_override(object=target_ob, active_object=target_ob, selected_objects=[target_ob]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut_ob, do_unlink=True)


def project_planar_uv(ob, axis: str, x0: float, x1: float, z0: float, z1: float, flip_x: bool = False):
    """Assign world-locked planar UVs on target -Y/+Y faces; park side faces with positive-area
    tangent micro-UVs inside the transparent [0.004..0.024] corner so decals never bleed."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        is_target = (axis == "-Y" and f.normal.y <= -0.25) or (axis == "+Y" and f.normal.y >= 0.25)
        if not is_target:
            _assign_tangent_uv_face(f, uv, center_uv=(0.014, 0.014), box_span=0.018)
            continue
        for l in f.loops:
            co = l.vert.co
            u = (co.x - x0) / (x1 - x0)
            if flip_x:
                u = 1.0 - u
            v = (co.z - z0) / (z1 - z0)
            l[uv].uv = (min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0))
    bm.to_mesh(me)
    bm.free()
    me.update()


# ---------------------------------------------------------------------------
# Specialized Part Builders
# ---------------------------------------------------------------------------

def build_back_c_ring_geom(r_out: float, r_in: float, thick: float, y_offset: float) -> bmesh.types.BMesh:
    """Create a C-shaped ring mesh conforming to the back surface, gap aimed at pinhole (-20.5 deg)."""
    bm = bmesh.new()
    segs = 60
    # In dx = -cos(a), dz = sin(a): a=0 is -X (img right), a=339.5 is down-right (-20.5 deg) -> gap centered at 339.5 deg!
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
    """Build smooth pebble back-shell master BMesh used by BackCover & BottomPortPlate.

    When with_camera_boss=True, replaces a 20x14 grid window around (CAM_CX, CAM_CZ) with a
    seamless 68-segment pure-quad polar topology forming the integral molded raised camera boss
    and inner cylindrical camera aperture wall (zero parting seam, zero boolean faceting).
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

    # Polar camera boss window (strictly inside grid and clear of pinhole at x=-7.50mm)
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
            bm.faces.new([in_verts[(i, j)], in_verts[(i + 1, j)], in_verts[(i + 1, j + 1)], in_verts[(i, j + 1)]])

    if with_camera_boss:
        # Collect 68 perimeter vertices in cyclic order around [cam_i0..cam_i1] x [cam_j0..cam_j1]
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

        # Integral molded camera boss cross-section: smooth concave base fillet -> rounded lip -> inner aperture wall
        # Each tuple: (radius, conformal_dh_or_None, abs_y_or_None)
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
            (r_open,    0.415 * MM, None),
            (r_open,    None,       6.92 * MM),
            (r_open,    None,       5.20 * MM),
            (r_open,    None,       3.20 * MM),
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
        # Close internal camera well floor at Y=3.20 mm so BackCover stays a closed watertight manifold
        bm.faces.new(cam_loops[-1])

    corner_segs = 8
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


def make_ubay_volume_bm(hw: float, y_front: float, y_back: float, r_corner: float,
                        z0: float, z1: float, segs: int = 12) -> bmesh.types.BMesh:
    """Create a CCW U-shaped XY prism with square front corners and rounded top-left/top-right corners."""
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


def build_back_cover_mesh(name: str, col, mat) -> bpy.types.Object:
    """Build smooth pebble back cover with integral seamless camera boss + EXACT cuts + U-bay + grip ridge."""
    bm = make_back_shell_master_bm(with_camera_boss=True)
    ob = create_mesh_obj(name, bm, col, mat=mat, sharp_deg=38.0, weighted_normal=False)

    # Boolean cutouts (C-ring groove, acoustic pinhole, tilted speaker, conformal Z U-bay; camera well is integral)
    ops = [
        ("DIFFERENCE", create_mesh_obj("_tmp_cring_cut", build_back_c_ring_geom(CAM_CRING_OD * 0.5 + 0.06 * MM, CAM_CRING_ID * 0.5 - 0.06 * MM, 1.30 * MM, 0.50 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_pin_cut", make_prism_y_bm(circle_2d(PIN_CX, PIN_CZ, PIN_D * 0.5, 28), Y_BACK_BASE + 2.0 * MM, Y_BACK_CREST + 2.0 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_spk_cut", make_prism_y_bm(pill_2d(SPK_CX, SPK_CZ, SPK_L, SPK_W, SPK_TILT_RAD, 12), Y_BACK_BASE + 2.0 * MM, Y_BACK_CREST + 2.0 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_ubay_cut", make_ubay_volume_bm(UBAY_HW_OUTER, Y_BACK_BASE - 1.0 * MM, UBAY_Y_BACK_OUTER, UBAY_R_OUTER, -1.0 * MM, 3.70 * MM), col, weighted_normal=False)),
    ]
    apply_boolean_ops(ob, ops, solver="EXACT")

    # Fuse molded tactile grip ridge cleanly into BackCover (centered Z = 10.65 mm)
    y_grip_base = back_surface_y(GRIP_CX, GRIP_CZ) - 1.10 * MM
    y_grip_top = min(Y_BACK_CREST - 0.01 * MM, back_surface_y(GRIP_CX, GRIP_CZ) + 0.18 * MM)
    bm_grip = make_prism_y_bm(pill_2d(GRIP_CX, GRIP_CZ, GRIP_W, GRIP_H, 0.0, 10), y_grip_base, y_grip_top, bevel_back=0.14 * MM, segs=2)
    ob_grip = create_mesh_obj("_tmp_grip_union", bm_grip, col, weighted_normal=False)
    apply_boolean_ops(ob, [("UNION", ob_grip)], solver="EXACT")

    finish_mesh(ob, sharp_deg=38.0, weighted_normal=True)
    project_planar_uv(ob, "+Y", -HALF_W, HALF_W, 0.0, H, flip_x=True)
    return ob


def build_back_c_ring(name: str, col, mat) -> bpy.types.Object:
    """Build C-shaped accent ring flush inside the BackCover C-channel."""
    bm = build_back_c_ring_geom(CAM_CRING_OD * 0.5, CAM_CRING_ID * 0.5, 0.55 * MM, -0.02 * MM)
    return create_mesh_obj(name, bm, col, mat=mat, sharp_deg=45.0, weighted_normal=True)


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

    # Apply UV to base substrate AFTER final geometry, then finish meshes
    finish_mesh(ob_base, sharp_deg=42.0, weighted_normal=True)
    project_planar_uv(ob_base, "-Y", -KP_W * 0.5, KP_W * 0.5, KP_CZ - KP_H * 0.5, KP_CZ + KP_H * 0.5, flip_x=False)

    finish_mesh(ob_cap, sharp_deg=65.0, weighted_normal=True)
    ob_cap.visible_shadow = False
    return [ob_base, ob_cap]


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


# ---------------------------------------------------------------------------
# PBR & Crystal Material Factory
# ---------------------------------------------------------------------------

def _load_image(filename: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _make_pbr_mat(name: str, base_color, metallic: float = 0.0, roughness: float = 0.2,
                  coat: float = 0.0, coat_rough: float = 0.05, transmission: float = 0.0,
                  ior: float = 1.5, noise_rough: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    bsdf.inputs["Transmission Weight"].default_value = transmission

    if noise_rough > 0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 280.0
        noise.inputs["Detail"].default_value = 4.0
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.35
        ramp.inputs["From Max"].default_value = 0.65
        ramp.inputs["To Min"].default_value = max(0.02, roughness - noise_rough)
        ramp.inputs["To Max"].default_value = min(0.95, roughness + noise_rough)
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def _make_graphic_overlay_mat(name: str, base_color, tex_file: str, metallic: float = 0.0,
                              roughness: float = 0.14, coat: float = 0.9, coat_rough: float = 0.04,
                              ink_roughness: float = 0.24) -> bpy.types.Material:
    """Layer crisp RGBA decal graphics cleanly onto a physical base plastic material."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image(tex_file, "sRGB")
    tex.extension = "CLIP"

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (*base_color, 1.0)
    nt.links.new(tex.outputs["Alpha"], mix_col.inputs[0])
    nt.links.new(tex.outputs["Color"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mix_r = nt.nodes.new("ShaderNodeMix")
    mix_r.data_type = "FLOAT"
    mix_r.inputs[2].default_value = roughness
    mix_r.inputs[3].default_value = ink_roughness
    nt.links.new(tex.outputs["Alpha"], mix_r.inputs[0])
    nt.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])
    return mat


def _make_optical_acrylic_mat(name: str, ior: float = 1.49, roughness: float = 0.015) -> bpy.types.Material:
    """Crisp thin optical acrylic sheet: front Fresnel reflection + transparent transmission;
    backfacing/shadow/diffuse rays bypass 100% transparent to eliminate internal TIR blackening."""
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.992, 0.992, 0.994, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    mix_fresnel = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Fac"], mix_fresnel.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fresnel.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fresnel.inputs[2])

    bypass_sd = nt.nodes.new("ShaderNodeMath")
    bypass_sd.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass_sd.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], bypass_sd.inputs[1])

    bypass_all = nt.nodes.new("ShaderNodeMath")
    bypass_all.operation = "MAXIMUM"
    nt.links.new(bypass_sd.outputs["Value"], bypass_all.inputs[0])
    nt.links.new(geom.outputs["Backfacing"], bypass_all.inputs[1])

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bypass_all.outputs["Value"], mix_shadow.inputs["Fac"])
    nt.links.new(mix_fresnel.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])
    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_crystal_keycap_mat(name: str, is_black: bool) -> bpy.types.Material:
    """Two-layer PMMA crystal keycap shader: front surface refracts cleanly (72% Refraction + 28% Transparent)
    with bright Fresnel bevel highlights; Backfacing/Shadow/Diffuse rays bypass 100% Transparent to
    prevent internal TIR ringing and keep printed substrate crisp on both White & Black."""
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.50

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.996, 0.996, 0.998, 1.0)

    refract = nt.nodes.new("ShaderNodeBsdfRefraction")
    refract.inputs["Color"].default_value = (0.996, 0.996, 0.998, 1.0)
    refract.inputs["Roughness"].default_value = 0.012
    refract.inputs["IOR"].default_value = 1.49

    mix_interior = nt.nodes.new("ShaderNodeMixShader")
    mix_interior.inputs["Fac"].default_value = 0.72
    nt.links.new(transp.outputs["BSDF"], mix_interior.inputs[1])
    nt.links.new(refract.outputs["BSDF"], mix_interior.inputs[2])

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.012

    ramp_f = nt.nodes.new("ShaderNodeMapRange")
    ramp_f.inputs["From Min"].default_value = 0.0
    ramp_f.inputs["From Max"].default_value = 1.0
    ramp_f.inputs["To Min"].default_value = 0.035 if is_black else 0.040
    ramp_f.inputs["To Max"].default_value = 0.72 if is_black else 0.88
    nt.links.new(fresnel.outputs["Fac"], ramp_f.inputs["Value"])

    mix_coat = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp_f.outputs["Result"], mix_coat.inputs["Fac"])
    nt.links.new(mix_interior.outputs["Shader"], mix_coat.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_coat.inputs[2])

    bypass_sd = nt.nodes.new("ShaderNodeMath")
    bypass_sd.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass_sd.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], bypass_sd.inputs[1])

    bypass_all = nt.nodes.new("ShaderNodeMath")
    bypass_all.operation = "MAXIMUM"
    nt.links.new(bypass_sd.outputs["Value"], bypass_all.inputs[0])
    nt.links.new(geom.outputs["Backfacing"], bypass_all.inputs[1])

    mix_bypass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bypass_all.outputs["Value"], mix_bypass.inputs["Fac"])
    nt.links.new(mix_coat.outputs["Shader"], mix_bypass.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_bypass.inputs[2])
    nt.links.new(mix_bypass.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_perforated_mesh_mat(name: str, is_black: bool) -> bpy.types.Material:
    """Deep matte-black micro-woven acoustic dust filter cloth with subtle organic micro-fiber fuzz."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    # Fine micro-woven acoustic mesh pores
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.inputs["Scale"].default_value = 5200.0
    vor.inputs["Randomness"].default_value = 0.24
    nt.links.new(comb.outputs["Vector"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[1].position = 0.46
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])

    # Subtle micro-fiber / felt dust-cover fuzz modulating the woven fibers while keeping pores deep black
    fuzz = nt.nodes.new("ShaderNodeTexNoise")
    fuzz.inputs["Scale"].default_value = 4400.0
    fuzz.inputs["Detail"].default_value = 9.0
    fuzz.inputs["Roughness"].default_value = 0.82
    nt.links.new(tc.outputs["Object"], fuzz.inputs["Vector"])

    fuzz_range = nt.nodes.new("ShaderNodeMapRange")
    fuzz_range.inputs["From Min"].default_value = 0.22
    fuzz_range.inputs["From Max"].default_value = 0.78
    fuzz_range.inputs["To Min"].default_value = 0.50
    fuzz_range.inputs["To Max"].default_value = 1.00
    nt.links.new(fuzz.outputs["Fac"], fuzz_range.inputs["Value"])

    mul_height = nt.nodes.new("ShaderNodeMath")
    mul_height.operation = "MULTIPLY"
    mul_height.use_clamp = True
    nt.links.new(ramp.outputs["Color"], mul_height.inputs[0])
    nt.links.new(fuzz_range.outputs["Result"], mul_height.inputs[1])

    # Both White and Black phones use a jet-black / deep charcoal non-metallic acoustic dust filter cloth
    fiber_col = (0.025, 0.025, 0.027, 1.0) if not is_black else (0.022, 0.022, 0.024, 1.0)
    pore_col = (0.0004, 0.0004, 0.0005, 1.0)

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value = pore_col
    mix_c.inputs[7].default_value = fiber_col
    nt.links.new(mul_height.outputs["Value"], mix_c.inputs[0])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.00018
    nt.links.new(mul_height.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.22
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.78
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (0.055, 0.055, 0.060, 1.0)
    return mat


def _make_optical_glass_mat(
    name: str,
    *,
    ior: float = 1.52,
    roughness: float = 0.010,
    refl_color=(0.94, 0.97, 1.0),
    transp_color=(0.985, 0.990, 0.996),
    min_refl: float = 0.04,
    max_refl: float = 0.92,
) -> bpy.types.Material:
    """Thin-film / AR-coated optical camera glass with Fresnel reflection and shadow/diffuse/backfacing bypass.

    Bypassing shadow, diffuse, and backfacing rays keeps multi-element lens stacks crystal clear in Cycles
    without internal TIR blackening while preserving crisp coated specular reflections on every optical surface.
    """
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    ramp.inputs["To Min"].default_value = min_refl
    ramp.inputs["To Max"].default_value = max_refl
    nt.links.new(fresnel.outputs["Fac"], ramp.inputs["Value"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*transp_color, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*refl_color, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    mix_fresnel = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Result"], mix_fresnel.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fresnel.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fresnel.inputs[2])

    bypass_sd = nt.nodes.new("ShaderNodeMath")
    bypass_sd.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass_sd.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], bypass_sd.inputs[1])

    bypass_all = nt.nodes.new("ShaderNodeMath")
    bypass_all.operation = "MAXIMUM"
    nt.links.new(bypass_sd.outputs["Value"], bypass_all.inputs[0])
    nt.links.new(geom.outputs["Backfacing"], bypass_all.inputs[1])

    mix_bypass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bypass_all.outputs["Value"], mix_bypass.inputs["Fac"])
    nt.links.new(mix_fresnel.outputs["Shader"], mix_bypass.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_bypass.inputs[2])
    nt.links.new(mix_bypass.outputs["Shader"], out.inputs["Surface"])
    return mat


# Cycles 和 glTF 共用折射率、粗糙度和透射色。保留原有前镜片材质名。
LENS_OPTICS = {
    "LensGlass": (1.56, 0.042, (0.92, 0.93, 0.96), (0.46, 0.45, 0.55)),
    "MiddleLensGlass": (1.60, 0.058, (0.83, 0.84, 0.89), (0.30, 0.34, 0.46)),
    "RearLensGlass": (1.54, 0.075, (0.70, 0.72, 0.76), (0.27, 0.24, 0.37)),
}


def _make_cam_cover_glass_mat(name: str) -> bpy.types.Material:
    """Full-aperture outer protective mineral cover glass with sharp studio reflection."""
    return _make_optical_glass_mat(
        name,
        ior=1.52,
        roughness=0.008,
        refl_color=(0.25, 0.26, 0.28),
        transp_color=(0.990, 0.993, 0.996),
        min_refl=0.008,
        max_refl=0.58,
    )


def _make_screen_mat(name: str, is_lit: bool) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if is_lit:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _load_image("T_i518_Screen_Clock.png", "sRGB")
        tex.extension = "CLIP"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.05
        bsdf.inputs["Roughness"].default_value = 0.18
        bsdf.inputs["Coat Weight"].default_value = 0.25
    else:
        bsdf.inputs["Base Color"].default_value = (0.032, 0.035, 0.042, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
        bsdf.inputs["Coat Weight"].default_value = 0.30
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    return mat


def create_colorway_materials(variant: str) -> dict:
    is_black = (variant == "Black")
    p = "M_i518_" + variant + "_"

    if not is_black:
        # White ("Cappuccino"): luminous porcelain-ivory body + warm gleaming rose-copper/caramel trim
        body_col = (0.68, 0.665, 0.63)
        recess_col = (0.28, 0.27, 0.25)
        key_col = (0.72, 0.705, 0.67)
        mats = {
            "body": _make_pbr_mat(p + "Body", body_col, roughness=0.12, coat=0.95, coat_rough=0.035, noise_rough=0.02),
            "body_recess": _make_pbr_mat(p + "BodyRecess", recess_col, roughness=0.45, coat=0.15, coat_rough=0.18),
            "keycap": _make_pbr_mat(p + "Keycap", key_col, roughness=0.16, coat=0.35, coat_rough=0.06),
            "trim_rim": _make_pbr_mat(p + "TrimRim", (0.76, 0.63, 0.54), metallic=0.96, roughness=0.13, noise_rough=0.01),
            "mid_band": _make_pbr_mat(p + "MidBand", (0.64, 0.34, 0.19), metallic=0.96, roughness=0.11, noise_rough=0.01),
            "accent": _make_pbr_mat(p + "Accent", (0.68, 0.38, 0.22), metallic=0.88, roughness=0.18),
            "cam_bezel": _make_pbr_mat(p + "CamBezel", (0.32, 0.21, 0.12), metallic=0.93, roughness=0.32),
            "front_face": _make_graphic_overlay_mat(p + "FrontLogo", body_col, "T_i518_FrontLogo_White.png", roughness=0.16, coat=0.25),
            "back_shell": _make_graphic_overlay_mat(p + "BackGraphic", body_col, "T_i518_BackGraphic_White.png", roughness=0.12, coat=0.95, coat_rough=0.035),
            "keypad": _make_graphic_overlay_mat(p + "Keypad", key_col, "T_i518_Keypad_White.png", roughness=0.18, coat=0.20, coat_rough=0.08),
            "soft_l": _make_graphic_overlay_mat(p + "SoftL", key_col, "T_i518_SoftkeyL_White.png", roughness=0.18, coat=0.20, coat_rough=0.08),
            "soft_r": _make_graphic_overlay_mat(p + "SoftR", key_col, "T_i518_SoftkeyR_White.png", roughness=0.18, coat=0.20, coat_rough=0.08),
            "dpad_ok": _make_graphic_overlay_mat(p + "DpadOK", key_col, "T_i518_DpadOK_White.png", roughness=0.18, coat=0.20, coat_rough=0.08),
            "screen": _make_screen_mat(p + "Screen", is_lit=True),
        }
    else:
        body_col = (0.008, 0.0085, 0.010)
        recess_col = (0.004, 0.004, 0.005)
        key_col = (0.010, 0.0105, 0.012)
        orange_col = (0.94, 0.33, 0.018)
        mats = {
            "body": _make_pbr_mat(p + "Body", body_col, roughness=0.12, coat=1.0, coat_rough=0.035, noise_rough=0.02),
            "body_recess": _make_pbr_mat(p + "BodyRecess", recess_col, roughness=0.30, coat=0.3),
            "keycap": _make_pbr_mat(p + "Keycap", key_col, roughness=0.15, coat=0.35, coat_rough=0.06),
            "trim_rim": _make_pbr_mat(p + "TrimRim", (0.48, 0.23, 0.08), metallic=0.88, roughness=0.22, noise_rough=0.02),
            "mid_band": _make_pbr_mat(p + "MidBand", orange_col, metallic=0.0, roughness=0.20, coat=0.22, coat_rough=0.08),
            "accent": _make_pbr_mat(p + "Accent", orange_col, metallic=0.0, roughness=0.17, coat=0.35, coat_rough=0.06),
            "cam_bezel": _make_pbr_mat(p + "CamBezel", (0.36, 0.37, 0.39), metallic=0.93, roughness=0.30),
            "front_face": _make_graphic_overlay_mat(p + "FrontLogo", body_col, "T_i518_FrontLogo_Black.png", roughness=0.14, coat=0.5),
            "back_shell": _make_graphic_overlay_mat(p + "BackGraphic", body_col, "T_i518_BackGraphic_Black.png", roughness=0.12, coat=1.0, coat_rough=0.035),
            "keypad": _make_graphic_overlay_mat(p + "Keypad", key_col, "T_i518_Keypad_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08),
            "soft_l": _make_graphic_overlay_mat(p + "SoftL", key_col, "T_i518_SoftkeyL_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08),
            "soft_r": _make_graphic_overlay_mat(p + "SoftR", key_col, "T_i518_SoftkeyR_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08),
            "dpad_ok": _make_graphic_overlay_mat(p + "DpadOK", key_col, "T_i518_DpadOK_Black.png", roughness=0.16, coat=0.20, coat_rough=0.08),
            "screen": _make_screen_mat(p + "Screen", is_lit=False),
        }

    dark_gloss_col = (0.007, 0.007, 0.008) if not is_black else (0.006, 0.006, 0.007)
    mats.update({
        "front_glass": _make_optical_acrylic_mat(p + "FrontGlass", ior=1.49, roughness=0.015),
        "screen_bezel": _make_pbr_mat(p + "ScreenBezel", (0.010, 0.010, 0.012), metallic=0.0, roughness=0.80),
        "crystal_cap": _make_crystal_keycap_mat(p + "CrystalKeycap", is_black),
        "cam_cover_glass": _make_cam_cover_glass_mat(p + "CamCoverGlass"),
        "cam_deck": _make_pbr_mat(p + "CamDeck", (0.003, 0.003, 0.004), roughness=0.48, ior=1.19),
        "cam_trim": _make_pbr_mat(p + "CamTrim", (0.026, 0.026, 0.030), metallic=0.42, roughness=0.36),
        "ir_filter": _make_pbr_mat(p + "CamIRFilter", (0.005, 0.004, 0.008), roughness=0.24, transmission=0.18),
        "acoustic_mesh": _make_perforated_mesh_mat(p + "AcousticMesh", is_black),
        "dark_gunmetal": _make_pbr_mat(p + "DarkGunmetal", (0.07, 0.075, 0.085), metallic=0.90, roughness=0.18),
        "dark_gloss": _make_pbr_mat(p + "DarkGloss", dark_gloss_col, roughness=0.10, coat=0.9),
        "dark_matte": _make_pbr_mat(p + "DarkMatte", (0.025, 0.025, 0.028), roughness=0.55),
        "cavity_black": _make_pbr_mat(p + "CavityBlack", (0.004, 0.004, 0.005), roughness=0.85),
        "mesh_dark": _make_pbr_mat(p + "MeshDark", (0.035, 0.035, 0.038), metallic=0.4, roughness=0.65),
        "sensor": _make_pbr_mat(p + "Sensor", (0.004, 0.004, 0.006), metallic=0.12, roughness=0.48),
    })
    for slot, (ior, roughness, transmission, reflection) in LENS_OPTICS.items():
        mats[slot] = _make_optical_glass_mat(
            p + slot, ior=ior, roughness=roughness, transp_color=transmission,
            refl_color=reflection, min_refl=0.012, max_refl=0.68,
        )
    return mats


# ---------------------------------------------------------------------------
# Full Phone Assembly Builder
# ---------------------------------------------------------------------------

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

    objs = []
    body_h = H - Z_SHELL_BOT
    body_cz = Z_SHELL_BOT + body_h * 0.5
    dpad_well_d = DPAD_WELL_D_B if is_black else DPAD_WELL_D_W

    # 1. FrontTrimRim (47.0 x 112.86 outer starting Z=0.14, 45.65 x 111.51 inner -> crisp 0.675mm chrome-copper rim)
    rim_outer = rounded_rect_2d(0.0, body_cz, W, body_h, R_CORNER, 12)
    rim_inner = rounded_rect_2d(0.0, body_cz, 45.65 * MM, body_h - 1.35 * MM, 2.75 * MM, 12)
    bm_rim = make_ring_y_bm(rim_outer, rim_inner, Y_FRONT, Y_RIM_BACK, bevel_front=0.18 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_FrontTrimRim", bm_rim, col, mat=mats["trim_rim"], sharp_deg=35.0))

    # 2. FrontGlass (continuous clear acrylic over LCD & upper faceplate; tight 0.05 mm inside rim)
    gl_pts = rounded_rect_2d(0.0, body_cz, 45.55 * MM, body_h - 1.45 * MM, 2.70 * MM, 12)
    bm_gl = make_prism_y_bm(gl_pts, Y_FRONT, Y_GLASS_BACK, bevel_front=0.08 * MM, segs=2)
    ob_gl = create_mesh_obj(f"{prefix}_FrontGlass", bm_gl, col, mat=mats["front_glass"], sharp_deg=35.0, weighted_normal=False)
    soft_l_well = custom_corner_rect_2d(-SOFT_X - SOFT_WELL_W * 0.5, -SOFT_X + SOFT_WELL_W * 0.5, SOFT_CZ - SOFT_WELL_H * 0.5, SOFT_CZ + SOFT_WELL_H * 0.5, 2.10 * MM, 0.62 * MM, 2.10 * MM, 0.62 * MM)
    soft_r_well = custom_corner_rect_2d(+SOFT_X - SOFT_WELL_W * 0.5, +SOFT_X + SOFT_WELL_W * 0.5, SOFT_CZ - SOFT_WELL_H * 0.5, SOFT_CZ + SOFT_WELL_H * 0.5, 0.62 * MM, 2.10 * MM, 0.62 * MM, 2.10 * MM)
    glass_cuts = [
        ("DIFFERENCE", create_mesh_obj("_tmp_g_ear", make_prism_y_bm(pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.62 * MM, EAR_H + 0.62 * MM, 0.0, 10), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_g_dpad", make_prism_y_bm(circle_2d(DPAD_CX, DPAD_CZ, dpad_well_d * 0.5, 56), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_g_softL", make_prism_y_bm(soft_l_well, Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_g_softR", make_prism_y_bm(soft_r_well, Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_g_kp", make_prism_y_bm(rounded_rect_2d(KP_CX, KP_CZ, KP_WELL_W, KP_WELL_H, KP_R, 10), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False)),
    ]
    apply_boolean_ops(ob_gl, glass_cuts, solver="EXACT")
    finish_mesh(ob_gl, sharp_deg=35.0, weighted_normal=True)
    ob_gl.visible_shadow = False
    objs.append(ob_gl)

    # 3. FrontShell (47.0 x 112.86 mm, Y in [-6.34 .. -2.28], hairline micro-bevel 0.10mm seams!)
    bm_sh = make_prism_y_bm(rounded_rect_2d(0.0, body_cz, W, body_h, R_CORNER, 12), Y_SHELL_FRONT, Y_SHELL_BACK, bevel_front=0.10 * MM, bevel_back=0.10 * MM, segs=2)
    ob_sh = create_mesh_obj(f"{prefix}_FrontShell", bm_sh, col, mat=mats["front_face"], sharp_deg=35.0, weighted_normal=False)
    shell_cuts = [
        ("DIFFERENCE", create_mesh_obj("_tmp_s_scr", make_prism_y_bm(rounded_rect_2d(SCR_CX, SCR_CZ, SCR_WIN_W, SCR_WIN_H, 0.25 * MM, 4), Y_SHELL_FRONT - 0.5 * MM, -5.15 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_s_ear", make_prism_y_bm(pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.64 * MM, EAR_H + 0.64 * MM, 0.0, 10), Y_SHELL_FRONT - 0.5 * MM, -5.20 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_s_dpad", make_prism_y_bm(circle_2d(DPAD_CX, DPAD_CZ, dpad_well_d * 0.5, 56), Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_s_softL", make_prism_y_bm(soft_l_well, Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_s_softR", make_prism_y_bm(soft_r_well, Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_s_kp", make_prism_y_bm(rounded_rect_2d(KP_CX, KP_CZ, KP_WELL_W, KP_WELL_H, KP_R, 10), Y_SHELL_FRONT - 0.5 * MM, -5.55 * MM), col, weighted_normal=False)),
    ]
    apply_boolean_ops(ob_sh, shell_cuts, solver="EXACT")
    finish_mesh(ob_sh, sharp_deg=35.0, weighted_normal=True)
    project_planar_uv(ob_sh, "-Y", -HALF_W, HALF_W, 0.0, H, flip_x=False)
    objs.append(ob_sh)

    # 4. Non-Laminated Recessed Screen + Matte Black Inner Bezel Cavity + Earpiece Halo & Mesh
    # 4a. Matte black optical cavity wall between FrontGlass back (-6.38mm) and recessed LCD (-5.18mm)
    bezel_outer = rounded_rect_2d(SCR_CX, SCR_CZ, SCR_WIN_W - 0.02 * MM, SCR_WIN_H - 0.02 * MM, 0.22 * MM, 4)
    bezel_inner = rounded_rect_2d(SCR_CX, SCR_CZ, SCR_LCD_W, SCR_LCD_H, 0.08 * MM, 4)
    bm_bezel = make_ring_y_bm(bezel_outer, bezel_inner, -6.36 * MM, -5.18 * MM)
    ob_bezel = create_mesh_obj(f"{prefix}_ScreenInnerBezel", bm_bezel, col, mat=mats["screen_bezel"], sharp_deg=35.0)
    ob_bezel.visible_shadow = False
    objs.append(ob_bezel)

    # 4b. Recessed 2.4" QVGA Active Display at Y = [-5.64 .. -5.20] (0.70 mm behind FrontShell, 1.16 mm beneath FrontGlass)
    bm_scr = make_prism_y_bm(rounded_rect_2d(SCR_CX, SCR_CZ, SCR_LCD_W + 0.16 * MM, SCR_LCD_H + 0.16 * MM, 0.05 * MM, 3), Y_LCD_FRONT, -5.20 * MM)
    ob_scr = create_mesh_obj(f"{prefix}_ScreenLCD", bm_scr, col, mat=mats["screen"], sharp_deg=35.0)
    project_planar_uv(ob_scr, "-Y", SCR_CX - SCR_LCD_W * 0.5, SCR_CX + SCR_LCD_W * 0.5, SCR_CZ - SCR_LCD_H * 0.5, SCR_CZ + SCR_LCD_H * 0.5, flip_x=False)
    objs.append(ob_scr)

    # 4b. Contoured Earpiece Bezel Collar (>=0.28mm radial wall) + Dark Acoustic Mesh sitting cleanly behind Collar
    ear_o = pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.58 * MM, EAR_H + 0.58 * MM, 0.0, 10)
    ear_i = pill_2d(EAR_CX, EAR_CZ, EAR_W, EAR_H, 0.0, 10)
    bm_ear_rim = make_ring_y_bm(ear_o, ear_i, -6.48 * MM, -5.92 * MM, bevel_front=0.14 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_EarpieceCollar", bm_ear_rim, col, mat=mats["body"], sharp_deg=35.0))
    bm_ear = make_prism_y_bm(pill_2d(EAR_CX, EAR_CZ, EAR_W + 0.44 * MM, EAR_H + 0.44 * MM, 0.0, 10), -5.88 * MM, -5.42 * MM)
    objs.append(create_mesh_obj(f"{prefix}_EarpieceMesh", bm_ear, col, mat=mats["mesh_dark"], sharp_deg=35.0))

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

    # 6. MidFrameBand (Y in [-2.24 .. +0.26], razor-tight 0.04mm seams, notched directly around Micro-USB & 3.5mm AudioJack_Ring)
    mid_outer = rounded_rect_2d(0.0, body_cz, W, body_h, R_CORNER, 12)
    mid_inner = rounded_rect_2d(0.0, body_cz, 44.2 * MM, body_h - 2.8 * MM, 2.10 * MM, 12)
    bm_mid = make_ring_y_bm(mid_outer, mid_inner, Y_MID_FRONT, Y_MID_BACK, bevel_front=0.10 * MM, bevel_back=0.10 * MM, segs=2)
    ob_mid = create_mesh_obj(f"{prefix}_MidFrameBand", bm_mid, col, mat=mats["mid_band"], sharp_deg=35.0, weighted_normal=False)
    # Precise bottom notches straddling 3.5mm AudioJack_Ring & Micro-USB while preserving continuous front copper/orange bridge
    mid_cuts = [
        ("DIFFERENCE", create_mesh_obj("_tmp_m_jack", make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_OD * 0.5 + 0.03 * MM, 44), -0.5 * MM, 2.50 * MM), col, weighted_normal=False)),
        ("DIFFERENCE", create_mesh_obj("_tmp_m_usb", make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W + 0.06 * MM, USB_H + 0.06 * MM), -0.5 * MM, 2.50 * MM), col, weighted_normal=False)),
    ]
    apply_boolean_ops(ob_mid, mid_cuts, solver="EXACT")
    finish_mesh(ob_mid, sharp_deg=35.0, weighted_normal=True)
    objs.append(ob_mid)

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
    blend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "i518.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Built BBK i518 v2 White ({len(w_objs)} parts) & Black ({len(b_objs)} parts). Saved to {blend_path}")


if __name__ == "__main__":
    build_all()
