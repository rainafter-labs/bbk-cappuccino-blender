# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""对实际打包的模型检查部件拓扑与接口通路。由 Blender 后台加载 .blend 后执行。"""

import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from i518 import dimensions as d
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


def check_ports(variant):
    prefix = f"i518_{variant}_"
    for part in (
        "BackCover",
        "BottomPortPlate",
        "MidFrameBand",
        "MicroUSB_Shell",
        "MicroUSB_Tongue",
        "AudioJack_Ring",
    ):
        check_geometry(bpy.data.objects[prefix + part])

    # 在成品上从外侧投射射线。即使每个零件单独都闭合，错位的中框仍可能堵住开口。
    graph = bpy.context.evaluated_depsgraph_get()
    root = bpy.data.objects[f"Root_BBK_i518_{variant}"]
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
    check_ports(color)
for path in Path(TEX_DIR).glob("T_i518_*.png"):
    # 发行流程直接读取 .blend，防止只更新了 PNG，忘记重新打包。
    image = bpy.data.images[path.name]
    assert image.packed_file and image.packed_file.data == path.read_bytes(), path
print("Verified solid meshes, port rays and packed textures.")
