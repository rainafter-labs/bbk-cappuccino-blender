# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""管理场景对象、法线、UV 投影和布尔切割。"""

import math

import bmesh
import bpy
from mathutils import Vector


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
