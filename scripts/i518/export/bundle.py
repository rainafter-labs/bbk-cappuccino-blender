# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""读取导出的 GLB，生成清单、归属声明与校验文件。"""

import json
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

from i518.export.settings import KEY_IDS
from i518.paths import REPO_ROOT
from i518.validation.glb import compute_sha256


def _read_glb(glb_path: Path) -> tuple[dict, bytes]:
    """读取 GLB 的 JSON chunk 与 BIN chunk。"""
    data = glb_path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2:
        raise RuntimeError(f"Invalid GLB header in {glb_path}")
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
    if gltf_json is None:
        raise RuntimeError("Missing JSON chunk in GLB")
    return gltf_json, bin_blob


def _read_accessor_vec(gltf: dict, bin_blob: bytes, accessor_idx: int) -> list[tuple[float, ...]]:
    """从 GLB BIN chunk 中读取指定 accessor 的浮点向量列表。"""
    acc = gltf["accessors"][accessor_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    base_off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    comp_count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    stride = bv.get("byteStride") or (comp_count * 4)
    fmt = "<" + ("f" * comp_count)
    return [
        struct.unpack_from(fmt, bin_blob, base_off + i * stride)
        for i in range(acc["count"])
    ]


def inspect_glb_metadata(glb_path: Path) -> tuple[bool, list[dict]]:
    """从导出的 GLB 中实测 ScreenLCD 的 uvFlipY 与全部嵌入 PNG 贴图尺寸。"""
    gltf, bin_blob = _read_glb(glb_path)

    # 1. 实测 i518_White_ScreenLCD 正面顶点（glTF +Z 朝前）顶部与底部的 V 坐标
    node_map = {n["name"]: n for n in gltf.get("nodes", []) if "name" in n}
    scr_node = node_map["i518_White_ScreenLCD"]
    prim = gltf["meshes"][scr_node["mesh"]]["primitives"][0]
    positions = _read_accessor_vec(gltf, bin_blob, prim["attributes"]["POSITION"])
    normals = _read_accessor_vec(gltf, bin_blob, prim["attributes"]["NORMAL"])
    uvs = _read_accessor_vec(gltf, bin_blob, prim["attributes"]["TEXCOORD_0"])

    front_pts = [
        (pos[1], uv[1])
        for pos, nrm, uv in zip(positions, normals, uvs)
        if nrm[2] > 0.5  # Blender -Y 正面经过 export_yup 后对应 glTF +Z
    ]
    if not front_pts:
        raise RuntimeError("Failed to find front-facing vertices on i518_White_ScreenLCD in GLB")
    top_y = max(y for y, _ in front_pts)
    bot_y = min(y for y, _ in front_pts)
    top_vs = [v for y, v in front_pts if y >= top_y - 0.001]
    bot_vs = [v for y, v in front_pts if y <= bot_y + 0.001]
    avg_top_v = sum(top_vs) / len(top_vs)
    avg_bot_v = sum(bot_vs) / len(bot_vs)
    # Three.js DataTexture 默认 flipY=false（图像第 0 行在 v=0）；若 glTF 顶部 v 接近 0，则 uvFlipY=False
    uv_flip_y = avg_top_v > avg_bot_v

    # 2. 解析所有嵌入 PNG 尺寸与名称
    textures_meta = []
    for idx, img_info in enumerate(gltf.get("images", [])):
        bv = gltf["bufferViews"][img_info["bufferView"]]
        start = bv.get("byteOffset", 0)
        raw = bin_blob[start : start + bv["byteLength"]]
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise RuntimeError(f"Embedded GLB image[{idx}] ({img_info.get('name')}) is not PNG")
        w, h = struct.unpack_from(">II", raw, 16)
        textures_meta.append(
            {
                "name": img_info.get("name", f"image_{idx}"),
                "mimeType": img_info.get("mimeType", "image/png"),
                "size": [w, h],
                "bytes": len(raw),
            }
        )

    print(
        f"[B5] Inspected GLB ScreenLCD UVs: top_v={avg_top_v:.4f}, bot_v={avg_bot_v:.4f} -> "
        f"uvFlipY={uv_flip_y}; {len(textures_meta)} embedded PNG textures"
    )
    return uv_flip_y, textures_meta


def build_manifest(
    version: str,
    source_commit: str,
    blend_sha256: str,
    uv_flip_y: bool,
    textures_meta: list[dict],
) -> dict:
    """构造 manifest.json v1（契约三）。"""
    keys = {
        "OK": {
            "node": "i518_{v}_DpadOK_CrystalCap",
            "baseNode": "i518_{v}_DpadOK_Base",
        },
        "DPAD": {
            "node": "i518_{v}_DpadRing_CrystalCap",
            "baseNode": "i518_{v}_DpadRing_Base",
            "mode": "angular",
            "map": ["RIGHT", "UP", "LEFT", "DOWN"],
        },
        "SOFTKEY_L": {
            "node": "i518_{v}_SoftkeyL_CrystalCap",
            "baseNode": "i518_{v}_SoftkeyL_Base",
            "mode": "rocker_v",
            "map": ["LSK", "SEND"],
        },
        "SOFTKEY_R": {
            "node": "i518_{v}_SoftkeyR_CrystalCap",
            "baseNode": "i518_{v}_SoftkeyR_Base",
            "mode": "rocker_v",
            "map": ["RSK", "POWER"],
        },
    }
    for key_id in KEY_IDS:
        keys[key_id] = {
            "node": f"i518_{{v}}_Key_{key_id}_CrystalCap",
            "baseNode": f"i518_{{v}}_Key_{key_id}_Base",
        }

    return {
        "manifestVersion": 1,
        "device": "bbk-i518",
        "assetVersion": version,
        "sourceCommit": source_commit,
        "blendSha256": blend_sha256,
        "coordinateSystem": {
            "units": "meters",
            "up": "+Y",
            "front": "+Z",
            "anchorOutwardAxis": "+Z",
            "scale": 1.0,
        },
        "variants": {
            "White": "Root_BBK_i518_White",
            "Black": "Root_BBK_i518_Black",
        },
        "keys": keys,
        "screen": {
            "node": "i518_{v}_ScreenLCD",
            "material": "M_i518_{v}_Screen",
            "pixels": [240, 320],
            "uvFlipY": uv_flip_y,
        },
        "anchors": {
            "usb": "i518_{v}_Anchor_USB",
            "jack": "i518_{v}_Anchor_Jack",
            "speaker": "i518_{v}_Anchor_Speaker",
            "earpiece": "i518_{v}_Anchor_Earpiece",
            "camera": "i518_{v}_Anchor_Camera",
        },
        "textures": textures_meta,
    }


def write_attribution_and_licenses(out_dir: Path, version: str, source_commit: str) -> None:
    """复制许可全文并生成符合仓库分层许可与字体要求的 ATTRIBUTION.md。"""
    shutil.copy2(REPO_ROOT / "LICENSE", out_dir / "LICENSE")
    lic_dst = out_dir / "LICENSES"
    lic_dst.mkdir(parents=True, exist_ok=True)
    for txt in sorted((REPO_ROOT / "LICENSES").glob("*.txt")):
        shutil.copy2(txt, lic_dst / txt.name)

    previews_dst = out_dir / "previews"
    previews_dst.mkdir(parents=True, exist_ok=True)
    for img in sorted((REPO_ROOT / "docs" / "assets").glob("*.png")):
        shutil.copy2(img, previews_dst / img.name)

    attribution = f"""# BBK i518 Web Asset Bundle Attribution

- **Asset Version**: `{version}`
- **Upstream Repository**: https://github.com/rainafter-labs/bbk-cappuccino-blender
- **Source Commit**: `{source_commit}`
- **Author / Maintainer**: IceTeacher

## Layered Licensing

1. **3D Model & Baked Textures (`i518.glb`, `previews/`)**
   - Copyright (C) 2026 IceTeacher
   - Dual-licensed under **`CC-BY-SA-4.0 OR GPL-2.0-or-later`**
   - Full texts: `LICENSES/CC-BY-SA-4.0.txt`, `LICENSES/GPL-2.0-or-later.txt`

2. **Fonts Used to Render the Textures**
   - **Liberation Sans** (v2.1.5): Copyright (c) 2010 Google Corporation / Copyright (c) 2012 Red Hat, Inc. — `OFL-1.1`
   - **Noto Sans SC Bold** (v2.002): Copyright (c) 2014-2020 Adobe — `OFL-1.1`
   - The OFL applies to the font software. The rendered artwork follows the asset licenses above.

3. **Third-party rights**
   - The dual license covers the author's original contributions. It grants no trademark rights or rights to third-party logos reproduced on the device.
   - BBK, SRS, WOW HD, and related product marks belong to their respective owners. This package is an independent visual reconstruction of a discontinued feature phone and carries no affiliation or endorsement.
"""
    (out_dir / "ATTRIBUTION.md").write_text(attribution, encoding="utf-8")


def package_zip_and_checksums(out_dir: Path, zip_path: Path) -> Path:
    """打包确定性 release zip 并生成 SHA256SUMS。"""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in out_dir.rglob("*") if p.is_file())
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in files:
            arcname = file_path.relative_to(out_dir).as_posix()
            zi = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, file_path.read_bytes())

    digest = compute_sha256(zip_path)
    sums_path = zip_path.parent / "SHA256SUMS"
    sums_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")
    print(f"[B5] Packaged {zip_path} ({zip_path.stat().st_size} bytes), sha256={digest}")
    return sums_path


def get_git_commit() -> str:
    """获取当前仓库 HEAD 提交哈希。"""
    try:
        out = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return out.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
