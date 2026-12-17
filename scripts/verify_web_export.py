#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""不依赖 Blender 的 Web 资产包（GLB / manifest / zip / SHA256SUMS）结构校验脚本。"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import zipfile
import zlib

EXPECTED_KEY_IDS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "STAR", "0", "HASH"]
EXPECTED_REQUIRED_KEYS = set(EXPECTED_KEY_IDS) | {"OK", "DPAD", "SOFTKEY_L", "SOFTKEY_R"}
EXPECTED_ANCHOR_KEYS = {"usb", "jack", "speaker", "earpiece", "camera"}
EXPECTED_EXTENSIONS = {
    "KHR_materials_clearcoat",
    "KHR_materials_transmission",
    "KHR_materials_ior",
    "KHR_materials_volume",
    "KHR_materials_emissive_strength",
    "KHR_materials_unlit",
}
EXPECTED_VARIANT_TRIS = 60524
EXPECTED_KEY_BASE_TRIS = 752
EXPECTED_KEY_CAP_TRIS = 3296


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


def verify_camera(gltf: dict, bin_blob: bytes, variant: str) -> None:
    """直接从导出顶点检查正视比例及光轴方向的装配间隙。"""
    prefix = f"i518_{variant}_Cam"
    parts = {}
    for node in gltf["nodes"]:
        name = node.get("name", "")
        if name.startswith(prefix) and "mesh" in node:
            prim = gltf["meshes"][node["mesh"]]["primitives"][0]
            points = read_accessor_vec(gltf, bin_blob, prim["attributes"]["POSITION"])
            parts[name[len(prefix):]] = (points, gltf["materials"][prim["material"]])

    cover = parts["LensGlass_Cover"][0]
    xs, ys, _ = zip(*cover)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def radii(part):
        return [math.hypot(x - cx, y - cy) * 1000 for x, y, _ in parts[part][0]]

    metal = radii("InnerMetalRing")
    assert 0.20 <= max(metal) - min(metal) <= 0.30, f"{variant} metal rim width"
    assert 0.40 <= max(radii("InnerTrim")) / max(radii("LensGlass_Cover")) <= 0.45, variant
    assert 0.50 <= min(radii("ApertureStop")) <= 0.60, f"{variant} pupil radius"

    # glTF 后盖朝 -Z。各镜片之间不能重叠，滤光片必须覆盖感光面。
    assert max(radii("IRFilter")) > max(radii("Sensor")), variant
    previous = -math.inf
    for part in ("LensGlass_Cover", "LensGlass_Front", "LensGlass_Middle", "ApertureStop",
                 "LensGlass_Rear", "IRFilter", "Sensor"):
        depths = [p[2] for p in parts[part][0]]
        assert previous < min(depths), f"{variant} optical stack overlap at {part}"
        previous = max(depths)
    for role, ior in (("Front", 1.56), ("Middle", 1.60), ("Rear", 1.54)):
        ext = parts[f"LensGlass_{role}"][1]["extensions"]
        assert ext["KHR_materials_transmission"]["transmissionFactor"] > 0.9
        assert abs(ext["KHR_materials_ior"]["ior"] - ior) < 1e-4
    assert "KHR_materials_iridescence" not in parts["Sensor"][1].get("extensions", {})


def verify_export(out_dir: Path, zip_path: Path | None, sums_path: Path | None, blend_path: Path | None) -> None:
    manifest_path = out_dir / "manifest.json"
    glb_path = out_dir / "i518.glb"
    assert manifest_path.exists(), f"Missing {manifest_path}"
    assert glb_path.exists(), f"Missing {glb_path}"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    gltf, bin_blob = read_glb(glb_path)

    # 1. Manifest 基本字段与溯源摘要校验
    assert manifest["manifestVersion"] == 1, f"Unexpected manifestVersion: {manifest['manifestVersion']}"
    assert manifest["device"] == "bbk-i518"
    assert re.match(r"^\d+\.\d+\.\d+", manifest["assetVersion"]), f"Invalid assetVersion: {manifest['assetVersion']}"
    assert re.match(r"^[0-9a-f]{40}$", manifest["sourceCommit"]), f"Invalid sourceCommit: {manifest['sourceCommit']}"
    if blend_path and blend_path.exists():
        expected_blend_sha = compute_sha256(blend_path)
        assert manifest["blendSha256"] == expected_blend_sha, "blendSha256 mismatch"
    assert manifest["coordinateSystem"]["anchorOutwardAxis"] == "+Z"

    # 2. 场景洁净度与变体根节点校验
    nodes = gltf.get("nodes", [])
    node_idx_by_name = {n["name"]: i for i, n in enumerate(nodes) if "name" in n}
    assert "cameras" not in gltf or not gltf["cameras"], "GLB should not contain cameras"
    assert "Studio_Backdrop" not in node_idx_by_name, "Studio_Backdrop leaked into GLB"
    assert "Studio_Lookdev" not in node_idx_by_name, "Studio_Lookdev leaked into GLB"

    assert set(manifest["variants"].keys()) == {"White", "Black"}
    subtrees = {}
    for variant, root_name in manifest["variants"].items():
        assert root_name in node_idx_by_name, f"Missing root node {root_name}"
        r_idx = node_idx_by_name[root_name]
        r_node = nodes[r_idx]
        r_trans = r_node.get("translation", [0.0, 0.0, 0.0])
        assert all(abs(c) < 1e-6 for c in r_trans), f"{root_name} translation not zeroed: {r_trans}"
        subtrees[variant] = collect_subtree_node_names(nodes, r_idx)

    # 3. 节点存在性、按键枢轴、锚点数量与朝向校验
    assert EXPECTED_REQUIRED_KEYS.issubset(set(manifest["keys"].keys()))
    assert set(manifest["anchors"].keys()) == EXPECTED_ANCHOR_KEYS
    assert "sd" not in manifest["anchors"], "v1 should omit sd anchor"

    expected_anchor_dirs = {
        "usb": (0.0, -1.0, 0.0),
        "jack": (0.0, -1.0, 0.0),
        "speaker": (0.0, 0.0, -1.0),
        "earpiece": (0.0, 0.0, 1.0),
        "camera": (0.0, 0.0, -1.0),
    }

    mat_names = {m["name"]: i for i, m in enumerate(gltf.get("materials", [])) if "name" in m}

    for variant in ("White", "Black"):
        sub = subtrees[variant]
        for key_name, spec in manifest["keys"].items():
            cap_node_name = spec["node"].replace("{v}", variant)
            base_node_name = spec["baseNode"].replace("{v}", variant)
            for n_name in (cap_node_name, base_node_name):
                assert n_name in node_idx_by_name, f"Missing key node {n_name}"
                assert n_name in sub, f"Node {n_name} not under {variant} root"
                t = nodes[node_idx_by_name[n_name]].get("translation", [0.0, 0.0, 0.0])
                assert any(abs(c) > 1e-4 for c in t), f"Pivot for {n_name} was not recentered: {t}"
            # Base 与 CrystalCap 共用同一个枢轴
            t_cap = nodes[node_idx_by_name[cap_node_name]].get("translation", [0.0, 0.0, 0.0])
            t_base = nodes[node_idx_by_name[base_node_name]].get("translation", [0.0, 0.0, 0.0])
            assert all(abs(a - b) < 1e-6 for a, b in zip(t_cap, t_base)), (
                f"Pivot mismatch between {cap_node_name} ({t_cap}) and {base_node_name} ({t_base})"
            )

        scr_node = manifest["screen"]["node"].replace("{v}", variant)
        scr_mat = manifest["screen"]["material"].replace("{v}", variant)
        assert scr_node in node_idx_by_name and scr_node in sub, f"Missing screen node {scr_node}"
        assert scr_mat in mat_names, f"Missing screen material {scr_mat}"

        for anchor_key, anchor_tpl in manifest["anchors"].items():
            a_name = anchor_tpl.replace("{v}", variant)
            assert a_name in node_idx_by_name and a_name in sub, f"Missing anchor {a_name}"
            a_node = nodes[node_idx_by_name[a_name]]
            assert "mesh" not in a_node, f"Anchor {a_name} should be empty node"
            q = a_node.get("rotation", [0.0, 0.0, 0.0, 1.0])
            z_dir = rotate_vec_by_quat((0.0, 0.0, 1.0), q)
            exp = expected_anchor_dirs[anchor_key]
            err = math.sqrt(sum((a - b) ** 2 for a, b in zip(z_dir, exp)))
            assert err < 1e-4, f"Anchor {a_name} +Z axis {z_dir} != expected {exp}"

    # 4. 几何三角面总数校验
    for variant in ("White", "Black"):
        base_tris = sum(
            count_mesh_tris(gltf, nodes[node_idx_by_name[f"i518_{variant}_Key_{kid}_Base"]]["mesh"])
            for kid in EXPECTED_KEY_IDS
        )
        cap_tris = sum(
            count_mesh_tris(gltf, nodes[node_idx_by_name[f"i518_{variant}_Key_{kid}_CrystalCap"]]["mesh"])
            for kid in EXPECTED_KEY_IDS
        )
        assert base_tris == EXPECTED_KEY_BASE_TRIS, f"{variant} Base tris {base_tris} != {EXPECTED_KEY_BASE_TRIS}"
        assert cap_tris == EXPECTED_KEY_CAP_TRIS, f"{variant} Cap tris {cap_tris} != {EXPECTED_KEY_CAP_TRIS}"

        variant_tris = sum(
            count_mesh_tris(gltf, nodes[node_idx_by_name[n]]["mesh"])
            for n in subtrees[variant]
            if "mesh" in nodes[node_idx_by_name[n]]
        )
        assert variant_tris == EXPECTED_VARIANT_TRIS, f"{variant} total tris {variant_tris} != {EXPECTED_VARIANT_TRIS}"

    # 5. ScreenLCD UV 方向校验
    for variant in ("White", "Black"):
        scr_node = nodes[node_idx_by_name[f"i518_{variant}_ScreenLCD"]]
        prim = gltf["meshes"][scr_node["mesh"]]["primitives"][0]
        pos = read_accessor_vec(gltf, bin_blob, prim["attributes"]["POSITION"])
        nrm = read_accessor_vec(gltf, bin_blob, prim["attributes"]["NORMAL"])
        uv0 = read_accessor_vec(gltf, bin_blob, prim["attributes"]["TEXCOORD_0"])
        front = [(p[1], uv[1]) for p, n, uv in zip(pos, nrm, uv0) if n[2] > 0.5]
        assert front, f"No front vertices on {variant} ScreenLCD"
        top_y = max(y for y, _ in front)
        bot_y = min(y for y, _ in front)
        top_v = sum(v for y, v in front if y >= top_y - 0.001) / sum(1 for y, _ in front if y >= top_y - 0.001)
        bot_v = sum(v for y, v in front if y <= bot_y + 0.001) / sum(1 for y, _ in front if y <= bot_y + 0.001)
        assert top_v < 0.05 and bot_v > 0.95, f"{variant} ScreenLCD UV unexpected: top_v={top_v}, bot_v={bot_v}"
        assert manifest["screen"]["uvFlipY"] is False, "Expected uvFlipY=False for top_v≈0"

    # 6. 材质扩展、AO TEXCOORD_1 与嵌入 PNG 图像校验
    ext_used = set(gltf.get("extensionsUsed", []))
    missing_exts = EXPECTED_EXTENSIONS - ext_used
    assert not missing_exts, f"Missing glTF extensions: {missing_exts}"

    for variant in ("White", "Black"):
        materials = gltf["materials"]
        ck_mat = materials[mat_names[f"M_i518_{variant}_CrystalKeycap"]]
        ck_ext = ck_mat.get("extensions", {})
        assert "KHR_materials_transmission" in ck_ext
        assert abs(ck_ext["KHR_materials_ior"]["ior"] - 1.49) < 1e-4
        assert abs(ck_ext["KHR_materials_volume"]["thicknessFactor"] - 0.0005) < 1e-5
        assert ck_ext.get("KHR_materials_clearcoat", {}).get("clearcoatFactor", 0.0) == 0.0, (
            f"{variant} CrystalKeycap should not stack clearcoat over transmission"
        )

        fg_mat = materials[mat_names[f"M_i518_{variant}_FrontGlass"]]
        fg_ext = fg_mat.get("extensions", {})
        assert "KHR_materials_transmission" in fg_ext
        assert abs(fg_ext["KHR_materials_ior"]["ior"] - 1.49) < 1e-4
        assert fg_ext.get("KHR_materials_clearcoat", {}).get("clearcoatFactor", 0.0) == 0.0, (
            f"{variant} FrontGlass should not stack clearcoat over transmission"
        )
        assert fg_mat.get("pbrMetallicRoughness", {}).get("roughnessFactor", 1.0) <= 1e-4, (
            f"{variant} FrontGlass roughnessFactor must be 0.0 to avoid transmission mip blur"
        )

        cg_mat = materials[mat_names[f"M_i518_{variant}_CamCoverGlass"]]
        cg_ext = cg_mat.get("extensions", {})
        assert "KHR_materials_transmission" in cg_ext
        assert abs(cg_ext["KHR_materials_ior"]["ior"] - 1.52) < 1e-4

        verify_camera(gltf, bin_blob, variant)

        dm_mat = materials[mat_names[f"M_i518_{variant}_DarkMatte"]]
        assert "KHR_materials_unlit" in dm_mat.get("extensions", {})

        ac_mat = materials[mat_names[f"M_i518_{variant}_AcousticMesh"]]
        assert "baseColorTexture" in ac_mat.get("pbrMetallicRoughness", {})
        assert "normalTexture" in ac_mat

        for slot in ("BackGraphic", "FrontLogo", "Body", "MidBand", "TrimRim", "Keypad"):
            m = materials[mat_names[f"M_i518_{variant}_{slot}"]]
            occ = m.get("occlusionTexture")
            assert occ is not None, f"Missing occlusionTexture on M_i518_{variant}_{slot}"
            assert occ.get("texCoord", 0) == 1, f"AO texCoord on M_i518_{variant}_{slot} != 1"

        rim_node = nodes[node_idx_by_name[f"i518_{variant}_FrontTrimRim"]]
        rim_mat_idx = gltf["meshes"][rim_node["mesh"]]["primitives"][0]["material"]
        assert materials[rim_mat_idx]["name"] == f"M_i518_{variant}_TrimRim", (
            f"{variant} FrontTrimRim must use metallic M_i518_{variant}_TrimRim material"
        )

        bezel_node = nodes[node_idx_by_name[f"i518_{variant}_ScreenInnerBezel"]]
        bezel_mat_idx = gltf["meshes"][bezel_node["mesh"]]["primitives"][0]["material"]
        bezel_mat = materials[bezel_mat_idx]
        assert bezel_mat["name"] == f"M_i518_{variant}_ScreenBezel", (
            f"{variant} ScreenInnerBezel material mismatch: {bezel_mat['name']}"
        )
        bezel_pbr = bezel_mat.get("pbrMetallicRoughness", {})
        assert bezel_pbr.get("metallicFactor", 0.0) <= 1e-4, f"{variant} ScreenBezel must be non-metallic"
        assert bezel_pbr.get("roughnessFactor", 0.0) >= 0.70, f"{variant} ScreenBezel should be matte"

        back_prim = gltf["meshes"][nodes[node_idx_by_name[f"i518_{variant}_BackCover"]]["mesh"]]["primitives"][0]
        assert "TEXCOORD_0" in back_prim["attributes"] and "TEXCOORD_1" in back_prim["attributes"]

    glb_images = gltf.get("images", [])
    assert len(glb_images) == len(manifest["textures"]), "Manifest texture count mismatch"
    image_raw_by_name = {}
    image_size_by_name = {}
    for idx, (img_info, m_tex) in enumerate(zip(glb_images, manifest["textures"])):
        bv = gltf["bufferViews"][img_info["bufferView"]]
        start = bv.get("byteOffset", 0)
        raw = bin_blob[start : start + bv["byteLength"]]
        assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Image[{idx}] is not valid PNG"
        w, h = struct.unpack_from(">II", raw, 16)
        assert [w, h] == m_tex["size"], f"Image[{idx}] size {[w, h]} != manifest {m_tex['size']}"
        if "name" in img_info:
            image_raw_by_name[img_info["name"]] = raw
            image_size_by_name[img_info["name"]] = [w, h]

    # 防回归校验：CreviceAO / AcousticMesh 贴图清晰度规格与冲孔对比度/法线梯度
    for variant in ("White", "Black"):
        ao_name = f"T_Web_{variant}_CreviceAO"
        assert ao_name in image_size_by_name, f"Missing {ao_name}"
        ao_w, ao_h = image_size_by_name[ao_name]
        assert ao_w >= 1024 and ao_h >= 1024, f"{ao_name} resolution too low: {[ao_w, ao_h]}"

        base_name = f"T_Web_{variant}_AcousticMesh_BaseColor"
        norm_name = f"T_Web_{variant}_AcousticMesh_Normal"
        assert base_name in image_raw_by_name, f"Missing {base_name}"
        assert norm_name in image_raw_by_name, f"Missing {norm_name}"
        assert image_size_by_name[base_name][0] >= 512 and image_size_by_name[norm_name][0] >= 512, (
            f"{variant} AcousticMesh resolution too low: {image_size_by_name[base_name]}"
        )

        _, _, bpp_b, px_b = decode_png_rgb(image_raw_by_name[base_name])
        lums = [px_b[i] for i in range(0, len(px_b), bpp_b)]
        contrast = max(lums) - min(lums)
        # 深黑色细织声学防尘网在单次 sRGB 编码下像素位于深炭黑区间（约 8..45），确保微织孔隙与纤维保留清晰对比度
        assert contrast >= 28, (
            f"{base_name} lacks acoustic perforation contrast: min={min(lums)}, max={max(lums)}"
        )

        _, _, bpp_n, px_n = decode_png_rgb(image_raw_by_name[norm_name])
        assert bpp_n >= 3, f"Expected RGB normal map for {norm_name}, got bpp={bpp_n}"
        rs = px_n[0::bpp_n]
        gs = px_n[1::bpp_n]
        assert min(rs) <= 113 or max(rs) >= 143, f"{norm_name} R channel appears flat: [{min(rs)}, {max(rs)}]"
        assert min(gs) <= 113 or max(gs) >= 143, f"{norm_name} G channel appears flat: [{min(gs)}, {max(gs)}]"

    # 7. Bundle 目录合规与 zip / SHA256SUMS 校验
    for req in ("LICENSE", "ATTRIBUTION.md", "LICENSES/GPL-2.0-or-later.txt", "LICENSES/CC-BY-SA-4.0.txt", "LICENSES/OFL-1.1.txt"):
        assert (out_dir / req).is_file(), f"Missing bundle file: {req}"
    attribution = (out_dir / "ATTRIBUTION.md").read_bytes()
    assert b"CC-BY-SA-4.0 OR GPL-2.0-or-later" in attribution
    assert b"third-party logos" in attribution and b"trademark rights" in attribution
    previews = list((out_dir / "previews").glob("*.png"))
    assert len(previews) == 8, f"Expected 8 preview PNGs, found {len(previews)}"

    if zip_path is not None:
        assert zip_path.is_file(), f"Missing zip archive: {zip_path}"
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            assert zf.read("ATTRIBUTION.md") == attribution
            assert "i518.glb" in names and "manifest.json" in names and "ATTRIBUTION.md" in names
            assert "LICENSE" in names and len([n for n in names if n.startswith("previews/")]) == 8

        if sums_path is not None:
            assert sums_path.is_file(), f"Missing SHA256SUMS: {sums_path}"
            actual = compute_sha256(zip_path)
            lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            expected_line = f"{actual}  {zip_path.name}"
            assert expected_line in lines, f"SHA256SUMS mismatch: expected '{expected_line}', got {lines}"

    print(
        f"PASS: verified {glb_path.name} ({glb_path.stat().st_size} bytes, "
        f"{len(glb_images)} PNGs, 2x{EXPECTED_VARIANT_TRIS} tris, "
        f"{len(manifest['keys'])} key entries, {len(manifest['anchors'])} anchors/variant)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify BBK i518 web export GLB, manifest, and zip")
    parser.add_argument("--dir", default="dist/web", help="Exported bundle directory")
    parser.add_argument("--zip", default=None, help="Exported zip archive path")
    parser.add_argument("--sums", default=None, help="SHA256SUMS path")
    parser.add_argument("--blend", default="i518.blend", help="Source i518.blend path for hash verification")
    args = parser.parse_args()

    out_dir = Path(args.dir)
    zip_path = Path(args.zip) if args.zip else None
    sums_path = Path(args.sums) if args.sums else None
    blend_path = Path(args.blend) if args.blend else None
    verify_export(out_dir, zip_path, sums_path, blend_path)


if __name__ == "__main__":
    main()
