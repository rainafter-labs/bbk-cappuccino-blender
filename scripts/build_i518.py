#!/usr/bin/env python3
"""Parametric, verifiable Blender 5.3 modeling script for BBK i518 (White & Black).

All dimensions in meters (1 Blender unit = 1 meter), derived from 113.0 x 47.0 x 13.6 mm
official specifications and photogrammetric measurements of all 31 reference images.

Coordinate Convention (per colorway root):
  X: [-23.5, +23.5] mm  (-X = phone left '1/4/7/*', +X = phone right '3/6/9/#')
  Y: [ -6.8,  +6.8] mm  (-Y = front screen/keypad, +Y = rear camera/back cover)
  Z: [  0.0, 113.0] mm  (Z=0 bottom port face resting on ground, Z=113.0 top edge)
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

MM = 0.001

# Core Dimensions (meters)
W = 47.0 * MM
H = 113.0 * MM
T = 13.6 * MM
HALF_W = W * 0.5
HALF_T = T * 0.5
R_CORNER = 3.6 * MM

# Y-layer coordinates (front -Y to back +Y, total 13.6 mm)
Y_FRONT = -6.80 * MM
Y_GLASS_BACK = -6.42 * MM
Y_RIM_BACK = -6.34 * MM
Y_SHELL_DECK = -6.10 * MM
Y_SHELL_SIDE_FRONT = -6.10 * MM
Y_SHELL_BACK = -2.35 * MM
Y_MID_FRONT = -2.12 * MM
Y_MID_BACK = +0.58 * MM
Y_BACK_BASE = +0.82 * MM
Y_BACK_CREST = +6.80 * MM

# Feature Coordinates (front view X in [-23.5..+23.5], Z in [0..113])
EAR_CX, EAR_CZ = 0.0 * MM, 108.1 * MM
EAR_W, EAR_H = 8.6 * MM, 1.6 * MM

SCR_CX, SCR_CZ = 0.0 * MM, 78.8 * MM
SCR_W, SCR_H = 36.6 * MM, 48.8 * MM  # 2.4" QVGA 3:4 exact

DPAD_CX, DPAD_CZ = 0.0 * MM, 39.2 * MM
DPAD_WELL_D = 19.0 * MM
DPAD_RING_OD = 17.2 * MM
DPAD_RING_ID = 9.8 * MM
DPAD_OK_D = 9.2 * MM

KP_CX, KP_CZ = 0.0 * MM, 16.6 * MM
KP_W, KP_H = 41.1 * MM, 24.3 * MM
KP_R = 2.4 * MM
KP_BAR_W = 25.8 * MM
KP_BAR_ZS = [22.6 * MM, 16.6 * MM, 10.6 * MM]

SOFT_X = 15.5 * MM
SOFT_CZ = 39.2 * MM
SOFT_WELL_W, SOFT_WELL_H = 7.75 * MM, 14.9 * MM
SOFT_KEY_W, SOFT_KEY_H = 7.0 * MM, 14.0 * MM

# Back Features
CAM_CX, CAM_CZ = +1.5 * MM, 91.5 * MM
CAM_CRING_OD = 18.8 * MM
CAM_CRING_ID = 17.5 * MM
CAM_BEZEL_OD = 11.4 * MM
CAM_BEZEL_ID = 10.4 * MM

PIN_CX, PIN_CZ = -9.2 * MM, 89.7 * MM
PIN_D = 2.0 * MM

SPK_CX, SPK_CZ = -14.6 * MM, 88.2 * MM
SPK_L, SPK_W = 6.8 * MM, 1.7 * MM
SPK_TILT_RAD = math.radians(-18.0)

GRIP_CX, GRIP_CZ = 0.0 * MM, 11.2 * MM
GRIP_W, GRIP_H = 11.5 * MM, 1.8 * MM

# Bottom Ports (Z = 0)
MIC_X, MIC_Y, MIC_D = -13.2 * MM, +2.55 * MM, 1.3 * MM
USB_X, USB_Y, USB_W, USB_H = -5.0 * MM, +1.70 * MM, 7.6 * MM, 2.8 * MM
JACK_X, JACK_Y, JACK_OD, JACK_ID = +7.45 * MM, +2.05 * MM, 5.2 * MM, 3.6 * MM
LAN_X, LAN_Y, LAN_W, LAN_H = +13.7 * MM, +2.55 * MM, 2.6 * MM, 1.3 * MM

TEX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "textures"))


# ---------------------------------------------------------------------------
# Geometry Helpers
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


def circle_2d(cx: float, cz: float, r: float, segs: int = 48) -> list:
    return [(cx + r * math.cos(2 * math.pi * i / segs), cz + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]


def pill_2d(cx: float, cz: float, length: float, width: float, angle: float = 0.0, segs: int = 12) -> list:
    """Return clean CCW capsule/pill points without degenerate pole edges."""
    r = width * 0.5
    dx_flat = max(0.0, length * 0.5 - r)
    pts = []
    # Right semicircle (-pi/2 to +pi/2)
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        px, pz = dx_flat + r * math.cos(a), r * math.sin(a)
        if not pts or math.hypot(px - pts[-1][0], pz - pts[-1][1]) > 1e-6:
            pts.append((px, pz))
    # Left semicircle (+pi/2 to +3pi/2)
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
    """Trapezoidal Micro-USB profile in XY: wide flat side at +Y (back), tapered narrower edge at -Y (front)."""
    hw_back = w * 0.5
    hw_front = w * 0.37
    hy = h * 0.5
    # CCW in XY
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
    """Smooth pebble back cover profile rising from Y_BACK_BASE to Y_BACK_CREST."""
    d = signed_dist_rounded_rect(x, z, 0.0, H * 0.5, W, H, R_CORNER)
    d = max(0.0, d)
    r_sh = 6.8 * MM
    if d < r_sh:
        t = d / r_sh
        # Smooth rounded shoulder rising cleanly from parting seam
        rise = (5.56 * MM) * math.sqrt(max(0.0, 1.0 - (1.0 - t) ** 2.0))
    else:
        rise = 5.56 * MM
    # Gentle central crown (+0.42 mm)
    nx = x / HALF_W
    nz = (z - H * 0.5) / (H * 0.5)
    crown = (0.42 * MM) * max(0.0, 1.0 - nx * nx * 0.85) * max(0.0, 1.0 - nz * nz * 0.75)
    return Y_BACK_BASE + rise + crown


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


def finish_mesh(ob, sharp_deg: float = 35.0, weighted_normal: bool = True):
    """Ensure outward normals, clean degenerate geometry, sharp edge attrs, smooth shading, and UV map."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True

    # Ensure UV layer exists with valid non-overlapping box/planar fallback
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    has_uv = any(l[uv_layer].uv.length_squared > 1e-10 for f in bm.faces for l in f.loops)
    if not has_uv:
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                co = l.vert.co
                if ay >= ax and ay >= az:
                    u = (co.x + HALF_W) / W
                    v = co.z / H
                elif ax >= ay and ax >= az:
                    u = (co.y + HALF_T) / T
                    v = co.z / H
                else:
                    u = (co.x + HALF_W) / W
                    v = (co.y + HALF_T) / T
                l[uv_layer].uv = (min(max(u, 0.001), 0.999), min(max(v, 0.001), 0.999))

    bm.to_mesh(me)
    bm.free()
    me.update()

    # Prune any unused material slots added by boolean operations
    if me.polygons and len(me.materials) > 1:
        used_idx = {p.material_index for p in me.polygons}
        for idx in range(len(me.materials) - 1, -1, -1):
            if idx not in used_idx:
                me.materials.pop(index=idx)

    # Mark sharp edges by angle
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


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, col, mat=None, sharp_deg: float = 35.0, weighted_normal: bool = True):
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
    bm.faces.new(list(reversed(v_f)))  # -Y normal
    bm.faces.new(v_b)  # +Y normal
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_f[i], v_f[j], v_b[j], v_b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_front > 0 or bevel_back > 0:
        bm.edges.ensure_lookup_table()
        # Bevel front rim edges
        if bevel_front > 0:
            edges_f = [e for e in bm.edges if all(abs(v.co.y - y0) < 1e-6 for v in e.verts)]
            bmesh.ops.bevel(bm, geom=edges_f, offset=bevel_front, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
        if bevel_back > 0:
            edges_b = [e for e in bm.edges if all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
            bmesh.ops.bevel(bm, geom=edges_b, offset=bevel_back, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_prism_z_bm(pts_xy: list, z0: float, z1: float) -> bmesh.types.BMesh:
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
        bm.faces.new([vo_f[j], vo_f[i], vi_f[i], vi_f[j]])  # front -Y
        bm.faces.new([vo_b[i], vo_b[j], vi_b[j], vi_b[i]])  # back +Y
        bm.faces.new([vo_f[i], vo_f[j], vo_b[j], vo_b[i]])  # outer side
        bm.faces.new([vi_f[j], vi_f[i], vi_b[i], vi_b[j]])  # inner wall
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_front > 0:
        edges_f = [e for e in bm.edges if all(abs(v.co.y - y0) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=edges_f, offset=bevel_front, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
    if bevel_back > 0:
        edges_b = [e for e in bm.edges if all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=edges_b, offset=bevel_back, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def apply_boolean_cuts(target_ob, cutters: list, solver: str = "EXACT"):
    """Apply DIFFERENCE booleans cleanly using temp_override and delete cutters."""
    for idx, cut_ob in enumerate(cutters):
        mod = target_ob.modifiers.new(f"Cut_{idx}", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = solver
        mod.object = cut_ob
        with bpy.context.temp_override(object=target_ob, active_object=target_ob, selected_objects=[target_ob]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut_ob, do_unlink=True)


def project_planar_uv(ob, axis: str, x0: float, x1: float, z0: float, z1: float, flip_x: bool = False):
    """Assign exact world-locked planar UVs on faces pointing along -Y (front) or +Y (back).
    Non-target faces are parked in the transparent (0.01, 0.01) corner so decals never bleed onto shoulders."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        is_target = (axis == "-Y" and f.normal.y <= -0.25) or (axis == "+Y" and f.normal.y >= 0.25)
        for l in f.loops:
            if not is_target:
                l[uv].uv = (0.01, 0.01)
                continue
            co = l.vert.co
            u = (co.x - x0) / (x1 - x0)
            if flip_x:
                u = 1.0 - u
            v = (co.z - z0) / (z1 - z0)
            l[uv].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    me.update()


# ---------------------------------------------------------------------------
# Specialized Part Builders
# ---------------------------------------------------------------------------

def build_back_c_ring_geom(r_out: float, r_in: float, thick: float, y_offset: float) -> bmesh.types.BMesh:
    """Create a C-shaped ring mesh conforming to the back surface."""
    bm = bmesh.new()
    segs = 56
    a_start = math.radians(6.0)
    a_end = math.radians(335.0)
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


def build_back_cover_mesh(name: str, col, mat) -> bpy.types.Object:
    """Build smooth pebble back cover via conformal rounded-rect grid + EXACT cuts + U-bay + grip ridge."""
    bm = bmesh.new()

    # Build a dense polar/ringed + rectangular grid for smooth curvature:
    # Inner rectangle: [-19.9..+19.9] x [3.6..109.4] (39.8 x 105.8 mm), plus 10 rings expanding to R=3.6mm!
    nx_in = 44
    nz_in = 106
    n_rings = 10

    x_in_min, x_in_max = -(HALF_W - R_CORNER), (HALF_W - R_CORNER)
    z_in_min, z_in_max = R_CORNER, H - R_CORNER

    xs_in = [x_in_min + (x_in_max - x_in_min) * i / nx_in for i in range(nx_in + 1)]
    zs_in = [z_in_min + (z_in_max - z_in_min) * j / nz_in for j in range(nz_in + 1)]

    # Inner grid vertices (back curved surface)
    in_verts = {}
    for i, x in enumerate(xs_in):
        for j, z in enumerate(zs_in):
            in_verts[(i, j)] = bm.verts.new((x, back_surface_y(x, z), z))

    for i in range(nx_in):
        for j in range(nz_in):
            bm.faces.new([in_verts[(i, j)], in_verts[(i + 1, j)], in_verts[(i + 1, j + 1)], in_verts[(i, j + 1)]])

    # Build perimeter index sequence CCW around the inner rectangle boundary (with corner points repeated for corner arc fans)
    corner_segs = 8
    # Walk CCW: bottom edge (left->right), BR corner, right edge (bot->top), TR corner, top edge (right->left), TL corner, left edge (top->bot), BL corner
    inner_ring = []
    out_dirs = []

    # Bottom edge: i=0..nx_in, j=0
    for i in range(nx_in):
        inner_ring.append(in_verts[(i, 0)])
        out_dirs.append((0.0, -1.0))
    # BR corner at (x_in_max, z_in_min)
    for k in range(corner_segs):
        a = -math.pi * 0.5 + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(nx_in, 0)])
        out_dirs.append((math.cos(a), math.sin(a)))
    # Right edge: i=nx_in, j=0..nz_in
    for j in range(nz_in):
        inner_ring.append(in_verts[(nx_in, j)])
        out_dirs.append((1.0, 0.0))
    # TR corner
    for k in range(corner_segs):
        a = 0.0 + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(nx_in, nz_in)])
        out_dirs.append((math.cos(a), math.sin(a)))
    # Top edge
    for i in range(nx_in, 0, -1):
        inner_ring.append(in_verts[(i, nz_in)])
        out_dirs.append((0.0, 1.0))
    # TL corner
    for k in range(corner_segs):
        a = math.pi * 0.5 + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(0, nz_in)])
        out_dirs.append((math.cos(a), math.sin(a)))
    # Left edge
    for j in range(nz_in, 0, -1):
        inner_ring.append(in_verts[(0, j)])
        out_dirs.append((-1.0, 0.0))
    # BL corner
    for k in range(corner_segs):
        a = math.pi + (math.pi * 0.5) * k / corner_segs
        inner_ring.append(in_verts[(0, 0)])
        out_dirs.append((math.cos(a), math.sin(a)))

    # Extrude n_rings outward from inner_ring up to R_CORNER!
    m_perim = len(inner_ring)
    ring_verts = [inner_ring]
    for r_i in range(1, n_rings + 1):
        rad = R_CORNER * (r_i / n_rings)
        cur = []
        for idx in range(m_perim):
            v0 = inner_ring[idx]
            dx, dz = out_dirs[idx]
            x = v0.co.x + dx * rad
            z = v0.co.z + dz * rad
            # At outer rim (r_i == n_rings), keep clean 0.15 mm edge skirt at Y_BACK_BASE + 0.15mm
            y = back_surface_y(x, z) if r_i < n_rings else (Y_BACK_BASE + 0.14 * MM)
            cur.append(bm.verts.new((x, y, z)))
        ring_verts.append(cur)

    for r_i in range(n_rings):
        r0 = ring_verts[r_i]
        r1 = ring_verts[r_i + 1]
        for idx in range(m_perim):
            jdx = (idx + 1) % m_perim
            if r0[idx] == r0[jdx]:
                bm.faces.new([r0[idx], r1[idx], r1[jdx]])
            else:
                bm.faces.new([r0[idx], r1[idx], r1[jdx], r0[jdx]])

    # Drop straight outer lip down to Y_BACK_BASE and cap the flat base face cleanly
    outer_top = ring_verts[-1]
    outer_bot = [bm.verts.new((v.co.x, Y_BACK_BASE, v.co.z)) for v in outer_top]
    for idx in range(m_perim):
        jdx = (idx + 1) % m_perim
        bm.faces.new([outer_top[idx], outer_bot[idx], outer_bot[jdx], outer_top[jdx]])
    bm.faces.new(list(reversed(outer_bot)))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    ob = create_mesh_obj(name, bm, col, mat=mat, sharp_deg=38.0, weighted_normal=False)

    # Boolean cutters for camera recess, C-ring groove, acoustic pinhole, speaker slot, and bottom U-bay
    cutters = []
    # 1. Camera circular hole (cuts through to +Y=3.0mm so bezel sits inside with zero radial overlap)
    c1 = create_mesh_obj("_tmp_cam_cut", make_prism_y_bm(circle_2d(CAM_CX, CAM_CZ, 5.68 * MM, 48), Y_BACK_BASE + 1.0 * MM, Y_BACK_CREST + 2.0 * MM), col, weighted_normal=False)
    cutters.append(c1)

    # 1b. Recessed C-ring channel in back cover (0.90mm deep, slightly wider than BackCamCRing so zero z-fighting!)
    bm_c_cut = build_back_c_ring_geom(CAM_CRING_OD * 0.5 + 0.08 * MM, CAM_CRING_ID * 0.5 - 0.08 * MM, 1.40 * MM, 0.50 * MM)
    cutters.append(create_mesh_obj("_tmp_cring_cut", bm_c_cut, col, weighted_normal=False))

    # 2. Pinhole cut (Ø 2.0 mm)
    c2 = create_mesh_obj("_tmp_pin_cut", make_prism_y_bm(circle_2d(PIN_CX, PIN_CZ, PIN_D * 0.5, 24), Y_BACK_BASE + 2.5 * MM, Y_BACK_CREST + 2.0 * MM), col, weighted_normal=False)
    cutters.append(c2)

    # 3. Speaker slot cut (6.8 x 1.7 mm tilted -18 deg)
    c3 = create_mesh_obj("_tmp_spk_cut", make_prism_y_bm(pill_2d(SPK_CX, SPK_CZ, SPK_L, SPK_W, SPK_TILT_RAD, 10), Y_BACK_BASE + 2.5 * MM, Y_BACK_CREST + 2.0 * MM), col, weighted_normal=False)
    cutters.append(c3)

    # 4. Bottom U-bay cutout for BottomPortPlate (X in [-17.0..+17.0], Z in [-0.5..2.50mm], Y in [0.5..4.0mm])
    u_pts = rounded_rect_2d(0.0, 0.95 * MM, 34.0 * MM, 3.1 * MM, 1.1 * MM, 8)
    c4 = create_mesh_obj("_tmp_ubay_cut", make_prism_y_bm(u_pts, Y_BACK_BASE - 0.5 * MM, 4.0 * MM), col, weighted_normal=False)
    cutters.append(c4)

    apply_boolean_cuts(ob, cutters, solver="EXACT")

    # 5. Molded back grip ridge capsule below BBK logo (11.5 x 1.8 mm at Z=11.2mm), unioned cleanly into BackCover
    y_grip_base = back_surface_y(GRIP_CX, GRIP_CZ) - 1.20 * MM
    y_grip_top = min(Y_BACK_CREST - 0.002 * MM, back_surface_y(GRIP_CX, GRIP_CZ) + 0.20 * MM)
    bm_grip = make_prism_y_bm(pill_2d(GRIP_CX, GRIP_CZ, GRIP_W, GRIP_H, 0.0, 10), y_grip_base, y_grip_top, bevel_back=0.14 * MM, segs=2)
    ob_grip = create_mesh_obj("_tmp_grip_union", bm_grip, col, weighted_normal=False)
    mod_g = ob.modifiers.new("UnionGrip", "BOOLEAN")
    mod_g.operation = "UNION"
    mod_g.solver = "EXACT"
    mod_g.object = ob_grip
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod_g.name)
    bpy.data.objects.remove(ob_grip, do_unlink=True)

    finish_mesh(ob, sharp_deg=38.0, weighted_normal=True)
    # Lock planar UV onto +Y back faces for 2.0 MEGAPIXEL SRS + BBK logo
    project_planar_uv(ob, "+Y", -HALF_W, HALF_W, 0.0, H, flip_x=True)
    return ob


def build_back_c_ring(name: str, col, mat) -> bpy.types.Object:
    """Build C-shaped accent ring flush inside the BackCover C-channel (zero overlap)."""
    bm = build_back_c_ring_geom(CAM_CRING_OD * 0.5, CAM_CRING_ID * 0.5, 0.60 * MM, -0.02 * MM)
    return create_mesh_obj(name, bm, col, mat=mat, sharp_deg=45.0, weighted_normal=True)


def build_keypad_keys(name: str, col, mat) -> bpy.types.Object:
    """Build 12 individual pillowed crystal numeric keys with stepped inner edges cradling the 3 bars."""
    bm = bmesh.new()

    # 3 columns x 4 rows inside X in [-20.4..+20.4] (40.8mm), Z in [4.6..28.6] (24.0mm)
    col_bounds = [(-20.25 * MM, -6.95 * MM), (-6.60 * MM, +6.60 * MM), (+6.95 * MM, +20.25 * MM)]
    row_bounds = [
        (22.82 * MM, 28.45 * MM),  # Row 0: 1 2 3 (top)
        (16.82 * MM, 22.38 * MM),  # Row 1: 4 5 6
        (10.82 * MM, 16.38 * MM),  # Row 2: 7 8 9
        (4.75 * MM, 10.38 * MM),   # Row 3: * 0 # (bottom)
    ]

    for r_i, (z0, z1) in enumerate(row_bounds):
        for c_i, (x0, x1) in enumerate(col_bounds):
            # Corner radii only on the 4 outer corners of the 4x3 block!
            r_tl = 2.0 * MM if (r_i == 0 and c_i == 0) else 0.35 * MM
            r_tr = 2.0 * MM if (r_i == 0 and c_i == 2) else 0.35 * MM
            r_bl = 2.0 * MM if (r_i == 3 and c_i == 0) else 0.35 * MM
            r_br = 2.0 * MM if (r_i == 3 and c_i == 2) else 0.35 * MM

            # Build per-key outline (12-16 segs on corners, plus 1-step slight notch where bar crosses!)
            pts = []
            def add_corner(cx, cz, rad, a0, a1, nseg):
                if rad <= 0.4 * MM:
                    nseg = 3
                for k in range(nseg + 1):
                    a = a0 + (a1 - a0) * (k / nseg)
                    pts.append((cx + rad * math.cos(a), cz + rad * math.sin(a)))

            add_corner(x1 - r_tr, z1 - r_tr, r_tr, 0.0, math.pi * 0.5, 8)
            add_corner(x0 + r_tl, z1 - r_tl, r_tl, math.pi * 0.5, math.pi, 8)
            add_corner(x0 + r_bl, z0 + r_bl, r_bl, math.pi, math.pi * 1.5, 8)
            add_corner(x1 - r_br, z0 + r_br, r_br, math.pi * 1.5, math.pi * 2.0, 8)

            # Build pillowed cap from base Y=-6.28mm up to front surface Y=-6.76mm (center apex -6.82mm)
            y_base = -6.26 * MM
            y_rim = -6.60 * MM
            y_top = -6.80 * MM
            kx, kz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            kw, kh = x1 - x0, z1 - z0

            # Outer base loop -> rim loop -> inset cap ring -> center vertex (smooth dome!)
            n = len(pts)
            vb = [bm.verts.new((px, y_base, pz)) for px, pz in pts]
            vr = [bm.verts.new((px, y_rim, pz)) for px, pz in pts]
            vi = [bm.verts.new((kx + (px - kx) * 0.82, y_top + 0.04 * MM, kz + (pz - kz) * 0.82)) for px, pz in pts]
            vc = bm.verts.new((kx, y_top, kz))

            for i in range(n):
                j = (i + 1) % n
                bm.faces.new([vr[i], vr[j], vb[j], vb[i]])
                bm.faces.new([vi[i], vi[j], vr[j], vr[i]])
                bm.faces.new([vc, vi[j], vi[i]])
            bm.faces.new(vb)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = create_mesh_obj(name, bm, col, mat=mat, sharp_deg=45.0, weighted_normal=True)
    # World-locked UV across entire 40.8 x 24.0 mm keypad area!
    project_planar_uv(ob, "-Y", -KP_W * 0.5, KP_W * 0.5, KP_CZ - KP_H * 0.5, KP_CZ + KP_H * 0.5, flip_x=False)
    return ob


def build_softkey_capsule(name: str, cx: float, col, mat) -> bpy.types.Object:
    """Build upper + lower pillowed crystal half-keys inside one softkey well."""
    bm = bmesh.new()
    w = SOFT_KEY_W
    # Upper key Z in [39.75 .. 46.20], Lower key Z in [32.20 .. 38.65]
    halves = [
        (39.75 * MM, 46.20 * MM, True),
        (32.20 * MM, 38.65 * MM, False),
    ]
    for z0, z1, is_top in halves:
        r_top = 1.65 * MM if is_top else 0.35 * MM
        r_bot = 0.35 * MM if is_top else 1.65 * MM
        x0, x1 = cx - w * 0.5, cx + w * 0.5
        pts = []
        def corner(ox, oz, rad, a0, a1, nseg):
            for k in range(nseg + 1):
                a = a0 + (a1 - a0) * (k / nseg)
                pts.append((ox + rad * math.cos(a), oz + rad * math.sin(a)))
        corner(x1 - r_top, z1 - r_top, r_top, 0.0, math.pi * 0.5, 8 if is_top else 3)
        corner(x0 + r_top, z1 - r_top, r_top, math.pi * 0.5, math.pi, 8 if is_top else 3)
        corner(x0 + r_bot, z0 + r_bot, r_bot, math.pi, math.pi * 1.5, 3 if is_top else 8)
        corner(x1 - r_bot, z0 + r_bot, r_bot, math.pi * 1.5, math.pi * 2.0, 3 if is_top else 8)

        n = len(pts)
        kx, kz = cx, 0.5 * (z0 + z1)
        y_base, y_rim, y_top = -6.26 * MM, -6.58 * MM, -6.78 * MM
        vb = [bm.verts.new((px, y_base, pz)) for px, pz in pts]
        vr = [bm.verts.new((px, y_rim, pz)) for px, pz in pts]
        vi = [bm.verts.new((kx + (px - kx) * 0.78, y_top + 0.04 * MM, kz + (pz - kz) * 0.78)) for px, pz in pts]
        vc = bm.verts.new((kx, y_top, kz))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([vr[i], vr[j], vb[j], vb[i]])
            bm.faces.new([vi[i], vi[j], vr[j], vr[i]])
            bm.faces.new([vc, vi[j], vi[i]])
        bm.faces.new(vb)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = create_mesh_obj(name, bm, col, mat=mat, sharp_deg=45.0, weighted_normal=True)
    project_planar_uv(ob, "-Y", cx - w * 0.5, cx + w * 0.5, SOFT_CZ - SOFT_KEY_H * 0.5, SOFT_CZ + SOFT_KEY_H * 0.5, flip_x=False)
    return ob


def build_dpad_assembly(prefix: str, col, mats: dict, is_black: bool) -> list:
    """Build D-pad outer accent ring, concave 4-way navigation ring, and convex OK button."""
    objs = []
    segs = 64

    # 1. Outer accent ring (orange on Black, recessed white collar on White)
    bm_out = bmesh.new()
    r_o = 9.45 * MM if is_black else 9.45 * MM
    r_i = 8.65 * MM if is_black else 8.75 * MM
    y_o_f = -6.74 * MM if is_black else -6.42 * MM
    y_o_b = -6.00 * MM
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

    # 2. Concave 4-way navigation ring (revolved profile)
    bm_d = bmesh.new()
    # Profile (radius, y) going around cross section
    prof = [
        (8.55 * MM, -6.58 * MM),
        (8.25 * MM, -6.74 * MM),
        (6.80 * MM, -6.52 * MM),
        (5.15 * MM, -6.36 * MM),
        (4.85 * MM, -6.42 * MM),
        (4.85 * MM, -5.95 * MM),
        (8.55 * MM, -5.95 * MM),
    ]
    rings = []
    for rad, yy in prof:
        rings.append([bm_d.verts.new((DPAD_CX + rad * math.cos(2 * math.pi * k / segs), yy, DPAD_CZ + rad * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    np_ = len(rings)
    for p in range(np_):
        p2 = (p + 1) % np_
        for k in range(segs):
            k2 = (k + 1) % segs
            bm_d.faces.new([rings[p][k], rings[p][k2], rings[p2][k2], rings[p2][k]])
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    objs.append(create_mesh_obj(f"{prefix}_DpadRing", bm_d, col, mat=mats["keycap"], sharp_deg=42.0))

    # 3. Convex OK center button
    bm_ok = bmesh.new()
    r_ok = DPAD_OK_D * 0.5
    ok_rings = []
    ok_prof = [
        (r_ok, -6.00 * MM),
        (r_ok, -6.48 * MM),
        (r_ok * 0.90, -6.66 * MM),
        (r_ok * 0.60, -6.75 * MM),
        (r_ok * 0.25, -6.79 * MM),
    ]
    for rad, yy in ok_prof:
        ok_rings.append([bm_ok.verts.new((DPAD_CX + rad * math.cos(2 * math.pi * k / segs), yy, DPAD_CZ + rad * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    for p in range(len(ok_rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm_ok.faces.new([ok_rings[p][k], ok_rings[p][k2], ok_rings[p + 1][k2], ok_rings[p + 1][k]])
    bm_ok.faces.new(list(reversed(ok_rings[0])))
    vc_ok = bm_ok.verts.new((DPAD_CX, -6.80 * MM, DPAD_CZ))
    for k in range(segs):
        k2 = (k + 1) % segs
        bm_ok.faces.new([ok_rings[-1][k], ok_rings[-1][k2], vc_ok])
    bmesh.ops.recalc_face_normals(bm_ok, faces=bm_ok.faces)
    ob_ok = create_mesh_obj(f"{prefix}_DpadOK", bm_ok, col, mat=mats["dpad_ok"], sharp_deg=45.0)
    project_planar_uv(ob_ok, "-Y", DPAD_CX - r_ok, DPAD_CX + r_ok, DPAD_CZ - r_ok, DPAD_CZ + r_ok, flip_x=False)
    objs.append(ob_ok)
    return objs


def build_camera_module(prefix: str, col, mats: dict) -> list:
    """Build multi-layer camera bezel, dark frame, chrome lens barrel, convex lens, and sensor."""
    objs = []
    segs = 56

    def make_annulus(name: str, r_out: float, r_in: float, y0: float, y1: float, mat, bevel: float = 0.0):
        pts_o = circle_2d(CAM_CX, CAM_CZ, r_out, segs)
        pts_i = circle_2d(CAM_CX, CAM_CZ, r_in, segs)
        bm = make_ring_y_bm(pts_o, pts_i, y0, y1, bevel_back=bevel, segs=2)
        return create_mesh_obj(name, bm, col, mat=mat, sharp_deg=40.0)

    # Outer metal chamfer bezel around lens (fits cleanly inside 5.68mm hole at Y=6.42mm)
    objs.append(make_annulus(f"{prefix}_CamOuterBezel", 5.64 * MM, 5.26 * MM, 4.4 * MM, 6.42 * MM, mats["cam_bezel"], bevel=0.12 * MM))
    # Glossy black recessed camera ring frame
    objs.append(make_annulus(f"{prefix}_CamDarkFrame", 5.28 * MM, 2.72 * MM, 4.0 * MM, 5.85 * MM, mats["dark_gloss"], bevel=0.10 * MM))
    # Inner metallic lens barrel ring (dark gunmetal matching reference photos)
    objs.append(make_annulus(f"{prefix}_CamInnerBarrel", 2.72 * MM, 1.85 * MM, 3.6 * MM, 5.95 * MM, mats["dark_gunmetal"], bevel=0.08 * MM))
    # Dark sensor well (y0 offset >= 0.4 mm from barrel bottom to avoid coplanar z-fighting)
    bm_sen = make_prism_y_bm(circle_2d(CAM_CX, CAM_CZ, 1.90 * MM, 36), 3.1 * MM, 5.20 * MM)
    objs.append(create_mesh_obj(f"{prefix}_CamSensor", bm_sen, col, mat=mats["sensor"], sharp_deg=40.0))

    # Coated convex glass lens sitting in front of sensor
    bm_lens = bmesh.new()
    r_l = 1.84 * MM
    l_rings = []
    l_prof = [(r_l, 5.35 * MM), (r_l, 5.75 * MM), (r_l * 0.70, 5.92 * MM), (r_l * 0.35, 6.02 * MM)]
    for rad, yy in l_prof:
        l_rings.append([bm_lens.verts.new((CAM_CX + rad * math.cos(2 * math.pi * k / 36), yy, CAM_CZ + rad * math.sin(2 * math.pi * k / 36))) for k in range(36)])
    for p in range(len(l_rings) - 1):
        for k in range(36):
            k2 = (k + 1) % 36
            bm_lens.faces.new([l_rings[p][k], l_rings[p][k2], l_rings[p + 1][k2], l_rings[p + 1][k]])
    bm_lens.faces.new(list(reversed(l_rings[0])))
    vcl = bm_lens.verts.new((CAM_CX, 6.06 * MM, CAM_CZ))
    for k in range(36):
        k2 = (k + 1) % 36
        bm_lens.faces.new([l_rings[-1][k], l_rings[-1][k2], vcl])
    bmesh.ops.recalc_face_normals(bm_lens, faces=bm_lens.faces)
    ob_lens = create_mesh_obj(f"{prefix}_CamLensGlass", bm_lens, col, mat=mats["lens_glass"], sharp_deg=45.0)
    ob_lens.visible_shadow = False
    objs.append(ob_lens)
    return objs


def build_bottom_ports(prefix: str, col, mats: dict) -> list:
    """Build recessed BottomPortPlate with Mic, Micro-USB, 3.5mm Audio Jack, and Lanyard Slot."""
    objs = []

    # 1. BottomPortPlate sits inside the back cover's U-shaped bay (Z in [0..1.95mm], X in [-16.65..+16.65mm], Y in [+0.82..+3.72mm])
    pts_plate = rounded_rect_2d(0.0, 1.92 * MM, 33.4 * MM, 2.75 * MM, 0.85 * MM, 6)
    # Wait: BottomPortPlate sits at Z=0..2.0mm and occupies XY! So extrude in Z from 0.0 to 1.95mm!
    # Map rounded rect in XY: X in [-16.65..+16.65], Y in [+0.82..+3.75]
    pts_plate_xy = []
    # Build XY rounded rect centered at (0, +2.285mm), W=33.3mm, H=2.93mm, R=0.85mm
    hw_p, hh_p, rp = 16.65 * MM, 1.46 * MM, 0.85 * MM
    cy_p = 2.28 * MM
    for ox, oy, a0, a1 in [
        (hw_p - rp, cy_p + hh_p - rp, 0.0, math.pi * 0.5),
        (-hw_p + rp, cy_p + hh_p - rp, math.pi * 0.5, math.pi),
        (-hw_p + rp, cy_p - hh_p + rp, math.pi, math.pi * 1.5),
        (hw_p - rp, cy_p - hh_p + rp, math.pi * 1.5, math.pi * 2.0),
    ]:
        for i in range(7):
            a = a0 + (a1 - a0) * (i / 6.0)
            pts_plate_xy.append((ox + rp * math.cos(a), oy + rp * math.sin(a)))

    bm_plate = make_prism_z_bm(pts_plate_xy, 0.0, 2.0 * MM)
    ob_plate = create_mesh_obj(f"{prefix}_BottomPortPlate", bm_plate, col, mat=mats["body"], sharp_deg=35.0, weighted_normal=False)

    # Cut the 4 ports out of BottomPortPlate (extended in Z [-1.0..+3.5mm])
    c_mic = create_mesh_obj("_tmp_mic", make_prism_z_bm(circle_2d(MIC_X, MIC_Y, MIC_D * 0.5, 24), -1.0 * MM, 3.5 * MM), col, weighted_normal=False)
    c_usb = create_mesh_obj("_tmp_usb", make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W, USB_H), -1.0 * MM, 3.5 * MM), col, weighted_normal=False)
    c_jack = create_mesh_obj("_tmp_jack", make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_OD * 0.5, 36), -1.0 * MM, 3.5 * MM), col, weighted_normal=False)
    lan_pts_xy = pill_2d(LAN_X, LAN_Y, LAN_W, LAN_H, 0.0, 8)
    c_lan = create_mesh_obj("_tmp_lan", make_prism_z_bm(lan_pts_xy, -1.0 * MM, 3.5 * MM), col, weighted_normal=False)
    apply_boolean_cuts(ob_plate, [c_mic, c_usb, c_jack, c_lan], solver="EXACT")
    finish_mesh(ob_plate, sharp_deg=35.0, weighted_normal=True)
    objs.append(ob_plate)

    # Dark cavity plugs recessed inside Mic, Lanyard, and Micro-USB/3.5mm sockets (all <= Z=2.12mm, cleanly inside U-bay!)
    objs.append(create_mesh_obj(f"{prefix}_MicCavity", make_prism_z_bm(circle_2d(MIC_X, MIC_Y, MIC_D * 0.45, 24), 1.45 * MM, 2.08 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))
    objs.append(create_mesh_obj(f"{prefix}_LanCavity", make_prism_z_bm(pill_2d(LAN_X, LAN_Y, LAN_W - 0.1 * MM, LAN_H - 0.1 * MM, 0.0, 8), 1.45 * MM, 2.08 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))
    objs.append(create_mesh_obj(f"{prefix}_USBCavity", make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W - 0.70 * MM, USB_H - 0.70 * MM), 1.65 * MM, 2.12 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))
    objs.append(create_mesh_obj(f"{prefix}_JackCavity", make_prism_z_bm(circle_2d(JACK_X, JACK_Y, JACK_ID * 0.48, 36), 1.65 * MM, 2.12 * MM), col, mat=mats["cavity_black"], sharp_deg=35.0))

    # 2. Micro-USB metal sleeve + tongue (dark gunmetal sleeve)
    bm_usb = bmesh.new()
    outer_u = micro_usb_2d(USB_X, USB_Y, USB_W - 0.04 * MM, USB_H - 0.04 * MM)
    inner_u = micro_usb_2d(USB_X, USB_Y, USB_W - 0.65 * MM, USB_H - 0.65 * MM)
    nu = len(outer_u)
    vo_b = [bm_usb.verts.new((x, y, 0.02 * MM)) for x, y in outer_u]
    vo_t = [bm_usb.verts.new((x, y, 2.15 * MM)) for x, y in outer_u]
    vi_b = [bm_usb.verts.new((x, y, 0.02 * MM)) for x, y in inner_u]
    vi_t = [bm_usb.verts.new((x, y, 2.15 * MM)) for x, y in inner_u]
    for i in range(nu):
        j = (i + 1) % nu
        bm_usb.faces.new([vo_b[j], vo_b[i], vi_b[i], vi_b[j]])
        bm_usb.faces.new([vo_t[i], vo_t[j], vi_t[j], vi_t[i]])
        bm_usb.faces.new([vo_b[i], vo_b[j], vo_t[j], vo_t[i]])
        bm_usb.faces.new([vi_b[j], vi_b[i], vi_t[i], vi_t[j]])
    bmesh.ops.recalc_face_normals(bm_usb, faces=bm_usb.faces)
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Shell", bm_usb, col, mat=mats["dark_gunmetal"], sharp_deg=35.0))

    # Micro-USB central tongue
    tongue_pts = [(USB_X - 2.3 * MM, USB_Y - 0.35 * MM), (USB_X + 2.3 * MM, USB_Y - 0.35 * MM),
                  (USB_X + 2.3 * MM, USB_Y + 0.35 * MM), (USB_X - 2.3 * MM, USB_Y + 0.35 * MM)]
    bm_tng = make_prism_z_bm(tongue_pts, 0.85 * MM, 1.60 * MM)
    objs.append(create_mesh_obj(f"{prefix}_MicroUSB_Tongue", bm_tng, col, mat=mats["cavity_black"], sharp_deg=35.0))

    # 3. 3.5mm Audio Jack bezel collar + inner metal sleeve
    bm_jk = bmesh.new()
    segs_j = 36
    ro_j, ri_j = JACK_OD * 0.5 - 0.02 * MM, JACK_ID * 0.5
    vo_jb = [bm_jk.verts.new((JACK_X + ro_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ro_j * math.sin(2 * math.pi * k / segs_j), 0.0)) for k in range(segs_j)]
    vo_jt = [bm_jk.verts.new((JACK_X + ro_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ro_j * math.sin(2 * math.pi * k / segs_j), 2.15 * MM)) for k in range(segs_j)]
    vi_jb = [bm_jk.verts.new((JACK_X + ri_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ri_j * math.sin(2 * math.pi * k / segs_j), 0.0)) for k in range(segs_j)]
    vi_jt = [bm_jk.verts.new((JACK_X + ri_j * math.cos(2 * math.pi * k / segs_j), JACK_Y + ri_j * math.sin(2 * math.pi * k / segs_j), 2.15 * MM)) for k in range(segs_j)]
    for k in range(segs_j):
        k2 = (k + 1) % segs_j
        bm_jk.faces.new([vo_jb[k2], vo_jb[k], vi_jb[k], vi_jb[k2]])
        bm_jk.faces.new([vo_jt[k], vo_jt[k2], vi_jt[k2], vi_jt[k]])
        bm_jk.faces.new([vo_jb[k], vo_jb[k2], vo_jt[k2], vo_jt[k]])
        bm_jk.faces.new([vi_jb[k2], vi_jb[k], vi_jt[k], vi_jt[k2]])
    bmesh.ops.recalc_face_normals(bm_jk, faces=bm_jk.faces)
    objs.append(create_mesh_obj(f"{prefix}_AudioJack_Ring", bm_jk, col, mat=mats["dark_gloss"], sharp_deg=40.0))

    return objs


# ---------------------------------------------------------------------------
# PBR Material Factory
# ---------------------------------------------------------------------------

def _load_image(filename: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _make_pbr_mat(name: str, base_color, metallic: float = 0.0, roughness: float = 0.2,
                  coat: float = 0.0, coat_rough: float = 0.05, transmission: float = 0.0,
                  ior: float = 1.5, thin_film_nm: float = 0.0, noise_rough: float = 0.0) -> bpy.types.Material:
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
    if thin_film_nm > 0 and "Thin Film Thickness" in bsdf.inputs:
        bsdf.inputs["Thin Film Thickness"].default_value = thin_film_nm
        bsdf.inputs["Thin Film IOR"].default_value = 1.38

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
                              ink_roughness: float = 0.25) -> bpy.types.Material:
    """Layer crisp RGBA decal graphics cleanly onto a physical base plastic material using Mix nodes."""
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


def _make_optical_acrylic_mat(name: str, ior: float = 1.49, roughness: float = 0.025) -> bpy.types.Material:
    """Crisp thin optical acrylic sheet: Fresnel reflection + transparent transmission + shadow ray bypass."""
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.985, 0.985, 0.99, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    mix_fresnel = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Fac"], mix_fresnel.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fresnel.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fresnel.inputs[2])

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    nt.links.new(mix_fresnel.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])
    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_lens_glass_mat(name: str) -> bpy.types.Material:
    """Coated camera lens glass with shadow-ray bypass so sensor stays lit and glossy."""
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.96, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Transmission Weight"].default_value = 0.98
    if "Thin Film Thickness" in bsdf.inputs:
        bsdf.inputs["Thin Film Thickness"].default_value = 430.0
        bsdf.inputs["Thin Film IOR"].default_value = 1.38

    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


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
        bsdf.inputs["Emission Strength"].default_value = 1.65
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Coat Weight"].default_value = 0.8
    else:
        # Realistic dark powered-off TFT LCD glass (black phone)
        bsdf.inputs["Base Color"].default_value = (0.015, 0.016, 0.020, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.07
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
        bsdf.inputs["Coat Weight"].default_value = 0.9
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    return mat


def create_colorway_materials(variant: str) -> dict:
    is_black = (variant == "Black")
    p = "M_i518_" + variant + "_"

    if not is_black:
        # White ("Cappuccino"): physically calibrated Linear RGB ivory pearl white + deep coffee-gold metal trim
        body_col = (0.64, 0.62, 0.57)
        recess_col = (0.24, 0.22, 0.20)
        key_col = (0.68, 0.66, 0.61)
        mats = {
            "body": _make_pbr_mat(p + "Body", body_col, roughness=0.14, coat=0.95, coat_rough=0.04, noise_rough=0.02),
            "body_recess": _make_pbr_mat(p + "BodyRecess", recess_col, roughness=0.45, coat=0.15, coat_rough=0.18),
            "keycap": _make_pbr_mat(p + "Keycap", key_col, roughness=0.12, coat=0.95, coat_rough=0.03),
            "trim_rim": _make_pbr_mat(p + "TrimRim", (0.50, 0.43, 0.37), metallic=1.0, roughness=0.11, noise_rough=0.015),
            "mid_band": _make_pbr_mat(p + "MidBand", (0.34, 0.22, 0.14), metallic=1.0, roughness=0.09, noise_rough=0.015),
            "accent": _make_pbr_mat(p + "Accent", (0.36, 0.23, 0.14), metallic=1.0, roughness=0.10),
            "cam_bezel": _make_pbr_mat(p + "CamBezel", (0.32, 0.21, 0.13), metallic=1.0, roughness=0.13),
            "front_face": _make_graphic_overlay_mat(p + "FrontLogo", body_col, "T_i518_FrontLogo_White.png", roughness=0.16, coat=0.35),
            "back_shell": _make_graphic_overlay_mat(p + "BackGraphic", body_col, "T_i518_BackGraphic_White.png", roughness=0.12, coat=0.95, coat_rough=0.035),
            "keypad": _make_graphic_overlay_mat(p + "Keypad", key_col, "T_i518_Keypad_White.png", roughness=0.12, coat=0.95, coat_rough=0.03),
            "soft_l": _make_graphic_overlay_mat(p + "SoftL", key_col, "T_i518_SoftkeyL_White.png", roughness=0.12, coat=0.95, coat_rough=0.03),
            "soft_r": _make_graphic_overlay_mat(p + "SoftR", key_col, "T_i518_SoftkeyR_White.png", roughness=0.12, coat=0.95, coat_rough=0.03),
            "dpad_ok": _make_graphic_overlay_mat(p + "DpadOK", key_col, "T_i518_DpadOK_White.png", roughness=0.12, coat=0.95, coat_rough=0.03),
            "screen": _make_screen_mat(p + "Screen", is_lit=True),
        }
    else:
        # Black ("Obsidian + Vibrant Orange"): deep glossy piano black + vibrant orange mid-frame/accents
        body_col = (0.022, 0.023, 0.026)
        recess_col = (0.012, 0.013, 0.015)
        orange_col = (0.94, 0.33, 0.018)
        mats = {
            "body": _make_pbr_mat(p + "Body", body_col, roughness=0.13, coat=1.0, coat_rough=0.035, noise_rough=0.02),
            "body_recess": _make_pbr_mat(p + "BodyRecess", recess_col, roughness=0.30, coat=0.3),
            "keycap": _make_pbr_mat(p + "Keycap", (0.026, 0.027, 0.030), roughness=0.12, coat=1.0, coat_rough=0.03),
            "trim_rim": _make_pbr_mat(p + "TrimRim", (0.44, 0.21, 0.07), metallic=0.88, roughness=0.25, noise_rough=0.02),
            "mid_band": _make_pbr_mat(p + "MidBand", orange_col, metallic=0.0, roughness=0.22, coat=0.20, coat_rough=0.08),
            "accent": _make_pbr_mat(p + "Accent", orange_col, metallic=0.0, roughness=0.18, coat=0.35, coat_rough=0.06),
            "cam_bezel": _make_pbr_mat(p + "CamBezel", (0.14, 0.14, 0.15), metallic=0.85, roughness=0.22),
            "front_face": _make_graphic_overlay_mat(p + "FrontLogo", body_col, "T_i518_FrontLogo_Black.png", roughness=0.14, coat=0.7),
            "back_shell": _make_graphic_overlay_mat(p + "BackGraphic", body_col, "T_i518_BackGraphic_Black.png", roughness=0.12, coat=1.0, coat_rough=0.035),
            "keypad": _make_graphic_overlay_mat(p + "Keypad", (0.026, 0.027, 0.030), "T_i518_Keypad_Black.png", roughness=0.12, coat=1.0, coat_rough=0.03),
            "soft_l": _make_graphic_overlay_mat(p + "SoftL", (0.026, 0.027, 0.030), "T_i518_SoftkeyL_Black.png", roughness=0.12, coat=1.0, coat_rough=0.03),
            "soft_r": _make_graphic_overlay_mat(p + "SoftR", (0.026, 0.027, 0.030), "T_i518_SoftkeyR_Black.png", roughness=0.12, coat=1.0, coat_rough=0.03),
            "dpad_ok": _make_graphic_overlay_mat(p + "DpadOK", (0.026, 0.027, 0.030), "T_i518_DpadOK_Black.png", roughness=0.12, coat=1.0, coat_rough=0.03),
            "screen": _make_screen_mat(p + "Screen", is_lit=False),
        }

    # Shared physical optical / hardware materials per colorway
    mats.update({
        "front_glass": _make_optical_acrylic_mat(p + "FrontGlass", ior=1.49, roughness=0.02),
        "lens_glass": _make_lens_glass_mat(p + "LensGlass"),
        "chrome": _make_pbr_mat(p + "Chrome", (0.72, 0.74, 0.77), metallic=1.0, roughness=0.12),
        "dark_gunmetal": _make_pbr_mat(p + "DarkGunmetal", (0.07, 0.075, 0.085), metallic=0.90, roughness=0.18),
        "dark_metal": _make_pbr_mat(p + "DarkMetal", (0.28, 0.29, 0.31), metallic=1.0, roughness=0.25),
        "dark_gloss": _make_pbr_mat(p + "DarkGloss", (0.012, 0.012, 0.014), roughness=0.10, coat=0.9),
        "dark_matte": _make_pbr_mat(p + "DarkMatte", (0.025, 0.025, 0.028), roughness=0.55),
        "cavity_black": _make_pbr_mat(p + "CavityBlack", (0.005, 0.005, 0.006), roughness=0.85),
        "mesh_dark": _make_pbr_mat(p + "MeshDark", (0.035, 0.035, 0.038), metallic=0.4, roughness=0.65),
        "sensor": _make_pbr_mat(p + "Sensor", (0.01, 0.015, 0.025), metallic=0.2, roughness=0.18, coat=0.8),
    })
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

    # 1. SM_FrontTrimRim (47.0 x 113.0 outer, 45.60 x 111.60 inner -> crisp 0.70mm rim, Y in [-6.80, -6.34])
    rim_outer = rounded_rect_2d(0.0, H * 0.5, W, H, R_CORNER, 12)
    rim_inner = rounded_rect_2d(0.0, H * 0.5, 45.60 * MM, 111.60 * MM, 2.90 * MM, 12)
    bm_rim = make_ring_y_bm(rim_outer, rim_inner, Y_FRONT, Y_RIM_BACK, bevel_front=0.20 * MM, segs=2)
    ob_rim = create_mesh_obj(f"{prefix}_FrontTrimRim", bm_rim, col, mat=mats["trim_rim"], sharp_deg=35.0)
    objs.append(ob_rim)

    # 2. SM_FrontGlass (clear acrylic sheet inside rim: 45.08 x 111.08 mm, Y in [-6.80, -6.42])
    gl_pts = rounded_rect_2d(0.0, H * 0.5, 45.08 * MM, 111.08 * MM, 2.65 * MM, 12)
    bm_gl = make_prism_y_bm(gl_pts, Y_FRONT, Y_GLASS_BACK, bevel_front=0.10 * MM, segs=2)
    ob_gl = create_mesh_obj(f"{prefix}_FrontGlass", bm_gl, col, mat=mats["front_glass"], sharp_deg=35.0, weighted_normal=False)
    glass_cuts = [
        create_mesh_obj("_tmp_g_ear", make_prism_y_bm(pill_2d(EAR_CX, EAR_CZ, EAR_W, EAR_H, 0.0, 10), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_g_dpad", make_prism_y_bm(circle_2d(DPAD_CX, DPAD_CZ, DPAD_WELL_D * 0.5, 56), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_g_softL", make_prism_y_bm(rounded_rect_2d(-SOFT_X, SOFT_CZ, SOFT_WELL_W, SOFT_WELL_H, 1.9 * MM, 8), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_g_softR", make_prism_y_bm(rounded_rect_2d(+SOFT_X, SOFT_CZ, SOFT_WELL_W, SOFT_WELL_H, 1.9 * MM, 8), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_g_kp", make_prism_y_bm(rounded_rect_2d(KP_CX, KP_CZ, KP_W, KP_H, KP_R, 10), Y_FRONT - 0.5 * MM, Y_GLASS_BACK + 0.5 * MM), col, weighted_normal=False),
    ]
    apply_boolean_cuts(ob_gl, glass_cuts, solver="EXACT")
    finish_mesh(ob_gl, sharp_deg=35.0, weighted_normal=True)
    ob_gl.visible_shadow = False
    objs.append(ob_gl)

    # 3. SM_FrontShell (47.0 x 113.0 mm straight-walled shell, Y in [-6.10, -2.35])
    bm_sh = make_prism_y_bm(rounded_rect_2d(0.0, H * 0.5, W, H, R_CORNER, 12), Y_SHELL_SIDE_FRONT, Y_SHELL_BACK, bevel_front=0.14 * MM, bevel_back=0.14 * MM, segs=2)
    ob_sh = create_mesh_obj(f"{prefix}_FrontShell", bm_sh, col, mat=mats["front_face"], sharp_deg=35.0, weighted_normal=False)

    # Cut windows & key wells in SM_FrontShell
    shell_cuts = [
        create_mesh_obj("_tmp_s_scr", make_prism_y_bm(rounded_rect_2d(SCR_CX, SCR_CZ, SCR_W, SCR_H, 0.35 * MM, 4), Y_SHELL_DECK - 0.5 * MM, -5.20 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_s_ear", make_prism_y_bm(pill_2d(EAR_CX, EAR_CZ, EAR_W, EAR_H, 0.0, 10), Y_SHELL_DECK - 0.5 * MM, -5.20 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_s_dpad", make_prism_y_bm(circle_2d(DPAD_CX, DPAD_CZ, DPAD_WELL_D * 0.5, 56), Y_SHELL_DECK - 0.5 * MM, -5.60 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_s_softL", make_prism_y_bm(rounded_rect_2d(-SOFT_X, SOFT_CZ, SOFT_WELL_W, SOFT_WELL_H, 1.9 * MM, 8), Y_SHELL_DECK - 0.5 * MM, -5.60 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_s_softR", make_prism_y_bm(rounded_rect_2d(+SOFT_X, SOFT_CZ, SOFT_WELL_W, SOFT_WELL_H, 1.9 * MM, 8), Y_SHELL_DECK - 0.5 * MM, -5.60 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_s_kp", make_prism_y_bm(rounded_rect_2d(KP_CX, KP_CZ, KP_W, KP_H, KP_R, 10), Y_SHELL_DECK - 0.5 * MM, -5.60 * MM), col, weighted_normal=False),
    ]
    apply_boolean_cuts(ob_sh, shell_cuts, solver="EXACT")
    finish_mesh(ob_sh, sharp_deg=35.0, weighted_normal=True)
    project_planar_uv(ob_sh, "-Y", -HALF_W, HALF_W, 0.0, H, flip_x=False)
    objs.append(ob_sh)

    # 4. SM_ScreenLCD (2.4" QVGA display inside screen cutout at Y = -5.88..-5.42 mm) + SM_EarpieceMesh
    bm_scr = make_prism_y_bm(rounded_rect_2d(SCR_CX, SCR_CZ, SCR_W - 0.05 * MM, SCR_H - 0.05 * MM, 0.20 * MM, 3), -5.88 * MM, -5.42 * MM)
    ob_scr = create_mesh_obj(f"{prefix}_ScreenLCD", bm_scr, col, mat=mats["screen"], sharp_deg=35.0)
    project_planar_uv(ob_scr, "-Y", SCR_CX - SCR_W * 0.5, SCR_CX + SCR_W * 0.5, SCR_CZ - SCR_H * 0.5, SCR_CZ + SCR_H * 0.5, flip_x=False)
    objs.append(ob_scr)

    bm_ear = make_prism_y_bm(pill_2d(EAR_CX, EAR_CZ, EAR_W - 0.1 * MM, EAR_H - 0.1 * MM, 0.0, 10), -5.88 * MM, -5.42 * MM)
    objs.append(create_mesh_obj(f"{prefix}_EarpieceMesh", bm_ear, col, mat=mats["mesh_dark"], sharp_deg=35.0))

    # 5. Keypad + Accent Bars + Softkeys + D-Pad
    objs.append(build_keypad_keys(f"{prefix}_NumericKeys", col, mats["keypad"]))
    objs.append(build_softkey_capsule(f"{prefix}_SoftkeyL", -SOFT_X, col, mats["soft_l"]))
    objs.append(build_softkey_capsule(f"{prefix}_SoftkeyR", +SOFT_X, col, mats["soft_r"]))
    objs.extend(build_dpad_assembly(prefix, col, mats, is_black))

    # Keypad 3 signature horizontal accent bars (25.8 mm wide, NOT full keypad width!)
    for idx, bz in enumerate(KP_BAR_ZS, 1):
        bm_bar = make_prism_y_bm(pill_2d(0.0, bz, KP_BAR_W, 0.86 * MM, 0.0, 8), -6.74 * MM, -5.85 * MM, bevel_front=0.14 * MM, segs=2)
        objs.append(create_mesh_obj(f"{prefix}_KeypadBar_{idx}", bm_bar, col, mat=mats["accent"], sharp_deg=45.0))

    # Softkey asymmetric horizontal accent bars (Left anchored left, Right anchored right!)
    bm_sb_l = make_prism_y_bm(pill_2d(-16.1 * MM, SOFT_CZ, 5.8 * MM, 1.05 * MM, 0.0, 8), -6.72 * MM, -5.85 * MM, bevel_front=0.14 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_SoftkeyBar_L", bm_sb_l, col, mat=mats["accent"], sharp_deg=45.0))
    bm_sb_r = make_prism_y_bm(pill_2d(+16.1 * MM, SOFT_CZ, 5.8 * MM, 1.05 * MM, 0.0, 8), -6.72 * MM, -5.85 * MM, bevel_front=0.14 * MM, segs=2)
    objs.append(create_mesh_obj(f"{prefix}_SoftkeyBar_R", bm_sb_r, col, mat=mats["accent"], sharp_deg=45.0))

    # 6. SM_MidFrameBand (hollow 360-degree mid-frame ring Y in [-2.12, +0.58], bottom notched around Micro-USB & 3.5mm jack)
    mid_outer = rounded_rect_2d(0.0, H * 0.5, W, H, R_CORNER, 12)
    mid_inner = rounded_rect_2d(0.0, H * 0.5, 44.2 * MM, 110.2 * MM, 2.20 * MM, 12)
    bm_mid = make_ring_y_bm(mid_outer, mid_inner, Y_MID_FRONT, Y_MID_BACK, bevel_front=0.14 * MM, bevel_back=0.14 * MM, segs=2)
    ob_mid = create_mesh_obj(f"{prefix}_MidFrameBand", bm_mid, col, mat=mats["mid_band"], sharp_deg=35.0, weighted_normal=False)
    mid_cuts = [
        create_mesh_obj("_tmp_m_usb", make_prism_z_bm(micro_usb_2d(USB_X, USB_Y, USB_W + 1.15 * MM, USB_H + 1.15 * MM), -0.8 * MM, 2.6 * MM), col, weighted_normal=False),
        create_mesh_obj("_tmp_m_jack", make_prism_z_bm(circle_2d(JACK_X, JACK_Y, (JACK_OD * 0.5) + 0.55 * MM, 36), -0.8 * MM, 2.6 * MM), col, weighted_normal=False),
    ]
    apply_boolean_cuts(ob_mid, mid_cuts, solver="EXACT")
    finish_mesh(ob_mid, sharp_deg=35.0, weighted_normal=True)
    objs.append(ob_mid)

    # 7. SM_BackCover + C-Ring + Camera + Speaker Mesh (GripRidge already fused into BackCover)
    objs.append(build_back_cover_mesh(f"{prefix}_BackCover", col, mats["back_shell"]))

    objs.append(build_back_c_ring(f"{prefix}_BackCamCRing", col, mats["accent"]))
    objs.extend(build_camera_module(prefix, col, mats))

    # Acoustic meshes inside pinhole and speaker slot
    bm_pin_m = make_prism_y_bm(circle_2d(PIN_CX, PIN_CZ, PIN_D * 0.48, 24), Y_BACK_BASE + 2.5 * MM, back_surface_y(PIN_CX, PIN_CZ) - 0.55 * MM)
    objs.append(create_mesh_obj(f"{prefix}_BackPinMesh", bm_pin_m, col, mat=mats["mesh_dark"], sharp_deg=35.0))
    bm_spk_m = make_prism_y_bm(pill_2d(SPK_CX, SPK_CZ, SPK_L - 0.1 * MM, SPK_W - 0.1 * MM, SPK_TILT_RAD, 10), Y_BACK_BASE + 2.5 * MM, back_surface_y(SPK_CX, SPK_CZ) - 0.55 * MM)
    objs.append(create_mesh_obj(f"{prefix}_BackSpeakerMesh", bm_spk_m, col, mat=mats["mesh_dark"], sharp_deg=35.0))

    # 8. SM_BottomPortPlate + USB + Audio Jack
    objs.extend(build_bottom_ports(prefix, col, mats))

    # 9. SM_InnerChassis (closed opaque light-blocking structural core clearing LCD/earpiece/FrontShell/cam by >=0.45mm)
    bm_core = make_prism_y_bm(rounded_rect_2d(0.0, H * 0.5 + 1.0 * MM, 43.2 * MM, 106.5 * MM, 2.2 * MM, 10), -4.35 * MM, 2.60 * MM)
    objs.append(create_mesh_obj(f"{prefix}_InnerChassis", bm_core, col, mat=mats["dark_matte"], sharp_deg=35.0))

    # Parent all objects cleanly to root and position colorway in X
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

    # Enable CUDA GPU if available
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

    # Neutral studio world (balanced so glossy black stays black and white never clips)
    world = scene.world or bpy.data.worlds.new("Studio_World")
    scene.world = world
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.145, 0.155, 1.0)
        bg.inputs["Strength"].default_value = 0.45

    # Ground plane at Z=0
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0.034, 0.0, -0.0001))
    ground = bpy.context.active_object
    ground.name = "Studio_Backdrop"
    link_obj(ground, col)
    ground.data.materials.append(_make_pbr_mat("M_Studio_Floor", (0.12, 0.125, 0.135), roughness=0.78))

    # Grazing 3-Point + Softbox Strip Lights (positioned at angles so curved surfaces get crisp rim highlights without front/back washout)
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
    add_area("Light_Key_FrontL", (-0.38, -0.32, 0.24), center, 5.5, 0.28, 0.55, (1.0, 0.98, 0.96))
    add_area("Light_Fill_FrontR", (0.42, -0.28, 0.14), center, 3.2, 0.40, 0.50, (0.94, 0.96, 1.0))
    add_area("Light_Rim_BackR", (0.38, 0.34, 0.22), center, 5.5, 0.25, 0.55, (0.98, 0.98, 1.0))
    add_area("Light_Rim_BackL", (-0.34, 0.32, 0.18), center, 3.5, 0.35, 0.50, (0.96, 0.97, 1.0))
    add_area("Light_Top_Bounce", (0.03, -0.02, 0.52), center, 4.0, 0.55, 0.35, (1.0, 1.0, 1.0))

    # Default Presentation Camera (hero 3/4 view of both White and Black i518)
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
    bpy.data.orphans_purge(do_recursive=True)


def build_all():
    clear_managed_scene()
    w_root, w_objs = build_phone("White", offset_x=0.0)
    b_root, b_objs = build_phone("Black", offset_x=0.068)
    setup_studio_and_cameras(w_root, b_root)
    bpy.context.view_layer.update()

    # Pack all textures and save .blend
    bpy.ops.file.pack_all()
    blend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "i518.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Built BBK i518 White ({len(w_objs)} parts) & Black ({len(b_objs)} parts). Saved to {blend_path}")


if __name__ == "__main__":
    build_all()
