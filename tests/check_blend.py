# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""对实际打包的模型检查部件拓扑与接口通路。由 Blender 后台加载 .blend 后执行。"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from i518 import dimensions as d
from i518.geometry.profiles import bottom_surface_z
from i518.paths import TEX_DIR


def check_geometry(obj):
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        broken = sum(not e.is_manifold or not e.is_contiguous for e in mesh.edges)
        assert not broken, (obj.name, "invalid edges", broken)
        assert mesh.calc_volume(signed=True) > 0, (obj.name, "inverted normals")
    finally:
        mesh.free()


def check_corners(variant):
    """在四个圆心附近检查成品网格，避免局部法线突变将灯带反射折断。"""
    obj = bpy.data.objects[f"i518_{variant}_BackCover"]
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    radius = 2 * d.MM
    for x in (d.R_CORNER - d.HALF_W, d.HALF_W - d.R_CORNER):
        for z in (d.Z_SHELL_BOT + d.R_CORNER, d.H - d.R_CORNER):
            patch = {
                v.index
                for v in mesh.vertices
                if abs(v.co.x - x) < radius and abs(v.co.z - z) < radius and v.co.y > 2 * d.MM
            }
            angles = [
                mesh.vertex_normals[a].vector.angle(mesh.vertex_normals[b].vector)
                for a, b in (edge.vertices for edge in mesh.edges)
                if a in patch and b in patch
            ]
            assert angles and max(angles) < math.radians(10), (variant, x, z, max(angles, default=None))


def check_ports(variant):
    prefix = f"i518_{variant}_"
    for part in (
        "BackCover",
        "BottomPortPlate",
        "MidFrameBand",
        "MicroUSB_Shell",
        "MicroUSB_Lip",
        "MicroUSB_Tongue",
        "AudioJack_Ring",
        "AudioJack_Lip",
    ):
        check_geometry(bpy.data.objects[prefix + part])

    # 在成品上从外侧投射射线。即使每个零件单独都闭合，错位的中框仍可能堵住开口。
    graph = bpy.context.evaluated_depsgraph_get()
    root = bpy.data.objects[f"Root_BBK_i518_{variant}"]
    plate = bpy.data.objects[prefix + "BottomPortPlate"]
    assert min(v.co.z for v in plate.data.vertices) >= d.Z_SHELL_BOT - 1e-7
    # 沿横截面分别采样塑料和深色卷边。再检查整圈，避免靠背壳的一侧穿出弧面。
    # 在靠背壳一侧采样齐平区，防止孔座随背壳一起收弧或再次突出底面。
    for dx in (-1, 0, 1):
        dy = ((d.JACK_OD / 2 + 0.08 * d.MM) ** 2 - (dx * d.MM) ** 2) ** 0.5
        origin = root.matrix_world @ Vector((d.JACK_X + dx * d.MM, d.JACK_Y + dy, -d.MM))
        hit, location, _, _, first, _ = bpy.context.scene.ray_cast(graph, origin, Vector((0, 0, 1)))
        assert hit and first == plate and abs(location.z - d.Z_SHELL_BOT) < 0.005 * d.MM, (dx, location)

    for x, y, width, lip, socket, offsets in (
        (d.JACK_X, d.JACK_Y, d.JACK_OD, "AudioJack_Lip", "AudioJack_Ring", (0.20, 0.49)),
        (d.USB_X, d.USB_Y, d.USB_W, "MicroUSB_Lip", "MicroUSB_Shell", (0.09, 0.25)),
    ):
        assert bpy.data.objects[prefix + lip].active_material == plate.active_material
        for part, inset in zip((lip, socket), offsets, strict=True):
            obj = bpy.data.objects[prefix + part]
            for vertex in obj.data.vertices:
                px, py, pz = vertex.co
                surface = d.Z_SHELL_BOT if lip == "AudioJack_Lip" else bottom_surface_z(px, py)
                assert pz > surface, (part, vertex.co)
            px = x + width / 2 - inset * d.MM
            origin = root.matrix_world @ Vector((px, y, -d.MM))
            hit, location, _, _, first, _ = bpy.context.scene.ray_cast(graph, origin, Vector((0, 0, 1)))
            assert hit and first == obj, (part, first and first.name)
            surface = d.Z_SHELL_BOT if lip == "AudioJack_Lip" else bottom_surface_z(px, y)
            depth = (location.z - surface) / d.MM
            if part == lip:
                assert 0 < depth < 0.25, (part, depth)
            else:
                assert 0.30 < depth < 0.50, (part, depth)

    for x, y, target in (
        (d.LAN_X, d.LAN_Y, "LanCavity"),
        (d.MIC_X, d.MIC_Y, "MicCavity"),
        (d.JACK_X, d.JACK_Y, "JackCavity"),
        (d.USB_X, d.USB_Y + 0.19 * d.MM, "MicroUSB_Tongue"),
        (d.USB_X, d.USB_Y - 0.75 * d.MM, "USBCavity"),
    ):
        origin = root.matrix_world @ Vector((x, y, -d.MM))
        hit, location, _, _, obj, _ = bpy.context.scene.ray_cast(graph, origin, Vector((0, 0, 1)))
        assert hit and obj.name == prefix + target, (target, obj and obj.name)
        assert 0.5 * d.MM < location.z < 2.4 * d.MM, (target, location.z)


# 底部视角与渲染脚本一致，移开摄影棚地板才能从机身下方检查开孔。
bpy.data.objects["Studio_Backdrop"].hide_viewport = True
bpy.context.view_layer.update()
for color in ("White", "Black"):
    check_corners(color)
    check_ports(color)
for path in Path(TEX_DIR).glob("T_i518_*.png"):
    # 发行流程直接读取 .blend，防止只更新了 PNG，忘记重新打包。
    image = bpy.data.images[path.name]
    assert image.packed_file and image.packed_file.data == path.read_bytes(), path
print("Verified solid meshes, corner normals, port rays and packed textures.")
