# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""独立解析 GLB 与 PNG，在无 Blender 的环境下校验导出内容。"""

from pathlib import Path
import hashlib
import json
import struct
import zlib


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_glb(glb_path: Path) -> tuple[dict, bytes]:
    data = glb_path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, f"Invalid GLB header: {magic:#x}, v{version}"
    assert total_len == len(data), f"GLB length mismatch: header={total_len}, file={len(data)}"
    offset = 12
    gltf_json = None
    bin_blob = b""
    while offset < total_len:
        chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        payload = data[offset : offset + chunk_len]
        offset += chunk_len
        if chunk_type == 0x4E4F534A:
            gltf_json = json.loads(payload.decode("utf-8"))
        elif chunk_type == 0x004E4942:
            bin_blob = payload
    assert gltf_json is not None, "Missing JSON chunk"
    return gltf_json, bin_blob


def read_accessor_vec(gltf: dict, bin_blob: bytes, accessor_idx: int) -> list[tuple[float, ...]]:
    acc = gltf["accessors"][accessor_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    base_off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    comp_count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    comp_type = acc["componentType"]
    fmt_char = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[comp_type]
    elem_size = struct.calcsize("<" + fmt_char)
    stride = bv.get("byteStride") or (comp_count * elem_size)
    fmt = "<" + (fmt_char * comp_count)
    return [struct.unpack_from(fmt, bin_blob, base_off + i * stride) for i in range(acc["count"])]


def rotate_vec_by_quat(v: tuple[float, float, float], q_xyzw: list[float]) -> tuple[float, float, float]:
    qx, qy, qz, qw = q_xyzw
    ux, uy, uz = qx, qy, qz
    vx, vy, vz = v
    cx1 = uy * vz - uz * vy
    cy1 = uz * vx - ux * vz
    cz1 = ux * vy - uy * vx
    tx = cx1 + qw * vx
    ty = cy1 + qw * vy
    tz = cz1 + qw * vz
    cx2 = uy * tz - uz * ty
    cy2 = uz * tx - ux * tz
    cz2 = ux * ty - uy * tx
    return (vx + 2.0 * cx2, vy + 2.0 * cy2, vz + 2.0 * cz2)


def collect_subtree_node_names(nodes: list[dict], root_idx: int) -> set[str]:
    names = set()
    stack = [root_idx]
    while stack:
        idx = stack.pop()
        node = nodes[idx]
        if "name" in node:
            names.add(node["name"])
        stack.extend(node.get("children", []))
    return names


def decode_png_rgb(raw: bytes) -> tuple[int, int, int, bytes]:
    """使用纯 Python 标准库解码 8-bit 非隔行 PNG 图像像素行（支持滤波类型 0–4）。"""
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", "Not a valid PNG signature"
    pos = 8
    width = height = bit_depth = color_type = 0
    idat_chunks = []
    while pos < len(raw):
        chunk_len, chunk_type = struct.unpack_from(">I4s", raw, pos)
        pos += 8
        payload = raw[pos : pos + chunk_len]
        pos += chunk_len + 4  # skip CRC
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, comp, flt, interlace = struct.unpack(">IIBBBBB", payload)
            assert bit_depth == 8 and comp == 0 and flt == 0 and interlace == 0, (
                f"Unsupported PNG IHDR: depth={bit_depth}, color={color_type}, interlace={interlace}"
            )
        elif chunk_type == b"IDAT":
            idat_chunks.append(payload)
        elif chunk_type == b"IEND":
            break

    bpp = {0: 1, 2: 3, 6: 4}[color_type]
    stride = width * bpp
    decomp = zlib.decompress(b"".join(idat_chunks))
    out = bytearray(height * stride)

    for y in range(height):
        src_off = y * (stride + 1)
        ftype = decomp[src_off]
        row_in = decomp[src_off + 1 : src_off + 1 + stride]
        dst_off = y * stride
        prev_off = (y - 1) * stride
        for i in range(stride):
            x = row_in[i]
            a = out[dst_off + i - bpp] if i >= bpp else 0
            b = out[prev_off + i] if y > 0 else 0
            c = out[prev_off + i - bpp] if (y > 0 and i >= bpp) else 0
            if ftype == 0:
                val = x
            elif ftype == 1:
                val = (x + a) & 0xFF
            elif ftype == 2:
                val = (x + b) & 0xFF
            elif ftype == 3:
                val = (x + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                val = (x + pr) & 0xFF
            else:
                raise AssertionError(f"Unsupported PNG filter type {ftype}")
            out[dst_off + i] = val

    return width, height, bpp, bytes(out)


def count_mesh_tris(gltf: dict, mesh_idx: int) -> int:
    mesh = gltf["meshes"][mesh_idx]
    total = 0
    for prim in mesh.get("primitives", []):
        mode = prim.get("mode", 4)
        assert mode == 4, f"Expected TRIANGLES mode=4, got {mode}"
        if "indices" in prim:
            total += gltf["accessors"][prim["indices"]]["count"] // 3
        else:
            total += gltf["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
    return total
