# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""Make a small, deployable copy of data/nisar (the original is never modified).

  PYTHONPATH=. uv run python scripts/nisar_slim_deploy.py data/nisar data/deploy/nisar

- stack/*.tif (float32 dB, the bulk): resampled to 20 m (40 m for the two large-area places) and written as
  deflate + floating-point-predictor COGs. Summaries, events and check points were computed at full resolution
  beforehand and are copied unchanged; only live spot charts / region timelines read the 20 m stack.
- products/*.tif (uint8 masks, stored uncompressed): same pixels, deflate COGs.
- everything else under each AOI is copied as is; *.h5 leftovers, _scratch, _tmp* and hidden files (e.g. a
  saved Earthdata login cookie) are skipped.
Then the bundle manifest (checksums) is rebuilt for the new files.
"""
import filecmp
import os
import shutil
import subprocess
import sys
from pathlib import Path

import rasterio
from rasterio.enums import Resampling

TARGET_RES_M = 20.0
# Large-area places (70-90 km scenes, 25-28 passes) at 40 m in the deploy copy so the bundle stays well under
# R2's 10 GB free tier; the full-resolution data stays on the processing machine.
DEPLOY_RES_M = {"lake_poopo": 40.0, "vatnajokull": 40.0}
SKIP = ("_scratch", "_tmp")


def cog(src: Path, dst: Path, resample: bool, target_m: float = TARGET_RES_M):
    with rasterio.open(src) as r:
        f = max(1, round(target_m / abs(r.res[0]))) if resample else 1
        h, w = -(-r.height // f), -(-r.width // f)
        data = r.read(out_shape=(r.count, h, w), resampling=Resampling.average)
        prof = r.profile.copy()
        prof.update(driver="COG", height=h, width=w, transform=r.transform * r.transform.scale(r.width / w, r.height / h),
                    compress="DEFLATE", predictor=3 if data.dtype.kind == "f" else 2, level=9, blocksize=256,
                    overview_resampling="average" if data.dtype.kind == "f" else "nearest", BIGTIFF="IF_SAFER")
        for k in ("blockxsize", "blockysize", "tiled", "interleave"):
            prof.pop(k, None)
        descriptions = r.descriptions
        tags = r.tags()
    with rasterio.open(dst, "w", **prof) as out:
        out.write(data)
        if any(descriptions):
            out.descriptions = descriptions
        if tags:
            out.update_tags(**tags)


def reusable(src: Path, rel: Path, reuse_root):
    """A previous release's copy of the same file, if it can stand in for a fresh one: converted rasters older than
    that copy, or byte-identical plain files. Never top-level files (bundle.json, provenance.json are rewritten
    in place, which would change the previous release through a hard link)."""
    if reuse_root is None or len(rel.parts) < 2:
        return None
    old = Path(reuse_root) / rel
    if not old.is_file():
        return None
    converted = src.suffix == ".tif" and len(rel.parts) == 3 and rel.parts[1] in ("stack", "products")
    if converted:
        return old if src.stat().st_mtime <= old.stat().st_mtime else None
    return old if filecmp.cmp(src, old, shallow=False) else None


def main(src_root, dst_root, reuse_root=None):
    src_root, dst_root = Path(src_root), Path(dst_root)
    dst_root.mkdir(parents=True, exist_ok=True)
    for path in sorted(src_root.rglob("*")):
        rel = path.relative_to(src_root)
        if path.is_dir() or any(part.startswith(SKIP) for part in rel.parts) or path.suffix == ".h5":
            continue
        if any(part.startswith(".") for part in rel.parts):  # hidden files, e.g. an Earthdata login cookie
            continue
        dst = dst_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        old = reusable(path, rel, reuse_root)
        if old is not None:  # hard link: same bytes, no extra disk (neither copy is ever rewritten in place)
            dst.unlink(missing_ok=True)
            os.link(old, dst)
            continue
        in_stack, in_products = rel.parts[1:2] == ("stack",), rel.parts[1:2] == ("products",)
        if path.suffix == ".tif" and len(rel.parts) == 3 and (in_stack or in_products):
            cog(path, dst, resample=in_stack, target_m=DEPLOY_RES_M.get(rel.parts[0], TARGET_RES_M))
        else:
            shutil.copy2(path, dst)
    subprocess.run([sys.executable, str(Path(__file__).parent / "nisar_make_real_bundle.py"),
                    "--data-root", str(dst_root), "--output-root", str(dst_root)], check=True)
    total = sum(p.stat().st_size for p in dst_root.rglob("*") if p.is_file())
    print(f"{dst_root}: {total / 1e9:.2f} GB")


if __name__ == "__main__":
    main(*sys.argv[1:4])  # src dst [reuse: a previous release folder to hard-link unchanged files from]
