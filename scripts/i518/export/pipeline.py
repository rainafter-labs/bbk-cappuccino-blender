# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""协调两款机型的导出，临时烘焙文件只在本次导出中有效。"""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import bpy

from i518.export.bundle import (
    build_manifest,
    get_git_commit,
    inspect_glb_metadata,
    package_zip_and_checksums,
    write_attribution_and_licenses,
)
from i518.export.materials import rebuild_variant_materials
from i518.export.scene import (
    cleanup_studio_and_zero_roots,
    create_variant_anchors,
    split_numeric_keys_and_recenter_buttons,
)
from i518.export.settings import VARIANTS
from i518.paths import BLEND_FILE, REPO_ROOT
from i518.validation.glb import compute_sha256


def export_glb(glb_path: Path) -> None:
    """仅选中两个变体集合并导出原始未压缩 GLB。"""
    bpy.ops.object.select_all(action="DESELECT")
    for variant in VARIANTS:
        for ob in bpy.data.collections[f"BBK_i518_{variant}"].objects:
            ob.hide_viewport = False
            ob.hide_render = False
            ob.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
        export_meshopt_compression_enable=False,
    )
    print(f"[B5] Exported {glb_path} ({glb_path.stat().st_size} bytes)")


def main() -> None:
    args = parse_args()
    out_dir = resolve_path(args.out)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    zip_path = (
        resolve_path(args.zip_out) if args.zip_out else out_dir.parent / f"bbk-i518-web-{args.version}.zip"
    )

    source_commit = get_git_commit()
    blend_sha256 = compute_sha256(BLEND_FILE)

    cleanup_studio_and_zero_roots()

    for variant in VARIANTS:
        split_numeric_keys_and_recenter_buttons(variant)
        create_variant_anchors(variant)

    with tempfile.TemporaryDirectory(prefix="bbk_i518_bake_") as tmp_str:
        tmp_dir = Path(tmp_str)
        for variant in VARIANTS:
            rebuild_variant_materials(variant, args, tmp_dir)

        glb_path = out_dir / "i518.glb"
        export_glb(glb_path)

    uv_flip_y, textures_meta = inspect_glb_metadata(out_dir / "i518.glb")
    manifest = build_manifest(args.version, source_commit, blend_sha256, uv_flip_y, textures_meta)
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_attribution_and_licenses(out_dir, args.version, source_commit)

    if not args.skip_zip:
        package_zip_and_checksums(out_dir, zip_path)

    print("Web asset export completed successfully.")


def parse_args() -> argparse.Namespace:
    """解析 Blender `--` 之后的脚本参数。"""
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export BBK i518 web asset bundle (GLB + manifest)")
    parser.add_argument("--out", default="dist/web", help="Output directory relative to repo root or absolute")
    parser.add_argument("--version", default="1.0.0", help="Asset package semver string")
    parser.add_argument("--zip-out", default=None, help="Output zip archive path")
    parser.add_argument("--ao-size", type=int, default=2048, help="Crevice AO atlas resolution in pixels")
    parser.add_argument("--ao-samples", type=int, default=32, help="Cycles samples for crevice AO baking")
    parser.add_argument(
        "--acoustic-size", type=int, default=1024, help="Acoustic mesh bake resolution in pixels"
    )
    parser.add_argument(
        "--noise-size", type=int, default=256, help="Tileable roughness noise resolution in pixels"
    )
    parser.add_argument("--skip-ao", action="store_true", help="Skip crevice AO baking (debug only)")
    parser.add_argument(
        "--skip-zip", action="store_true", help="Skip creating release zip archive and SHA256SUMS"
    )
    return parser.parse_args(argv)


def resolve_path(raw: str) -> Path:
    """将相对路径解析为基于仓库根目录的绝对路径。"""
    p = Path(raw)
    return p if p.is_absolute() else (REPO_ROOT / p)
