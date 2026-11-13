#!/usr/bin/env python3
# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Download-extract-delete orchestration for the Nepal AOIs' primary tracks, full manifest.

One granule at a time: download (curl, netrc + cookie-jar for the EDL OAuth redirect chain, proven in the Tonle Sap
pilot) -> extract the AOI window with orion.nisar.reader.read_gcov -> write the stack COG -> delete the raw .h5
immediately. Resumable: skips any date whose stack COG already exists. Processes story-critical dates first within
each AOI (close to the real events), then the rest, so a usable partial app exists long before the full set lands.

Requires a `.netrc` with Earthdata Login credentials in the repo root (gitignored, never committed).

As of 2026-11-13: only nepal_gandak (~54 GB) is authorized to run. nepal_rasuwa (~199 GB) is
deliberately held back pending explicit user instruction — do not add it to the __main__ loop
without that instruction.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from orion.nisar.config import NISAR_DATA, MANIFEST_DIR, aoi  # noqa: E402
from orion.nisar.reader import read_gcov  # noqa: E402
from orion.nisar.stack import write_date  # noqa: E402

SCRATCH = ROOT / "data" / "_scratch"
SCRATCH.mkdir(parents=True, exist_ok=True)
COOKIES = SCRATCH / "cookies.txt"
PRIORITY = {
    "nepal_rasuwa": ["2026-08-19", "2026-08-31", "2026-07-26", "2026-09-12"],   # around the Aug 26 avalanche
    "nepal_gandak": ["2026-09-16", "2026-09-28", "2026-08-23", "2026-10-10"],   # around the Sep 27 flood peak
}


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)


def ordered_dates(aoi_name, dates):
    pri = [d for d in PRIORITY.get(aoi_name, []) if d in dates]
    rest = sorted(d for d in dates if d not in pri)
    return pri + rest


def download(url, dest):
    cmd = ["curl", "--netrc", "--cookie-jar", str(COOKIES), "--cookie", str(COOKIES),
           "-L", "--max-time", "3600", "-o", str(dest), "-s", "-w", "%{http_code} %{size_download}", url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3700)
    code, size = (r.stdout.split() + ["0", "0"])[:2]
    return code, int(size)


def run_aoi(aoi_name, only_dates=None):
    """only_dates restricts this run to a subset of the manifest's dates (e.g. so one AOI's fetch can be
    split across several machines, each taking a disjoint slice) -- resumability/skip-if-exists is unchanged."""
    cfg = aoi(aoi_name)
    manifest = json.loads((MANIFEST_DIR / f"{aoi_name}.json").read_text())
    stack_dir = NISAR_DATA / aoi_name / "stack"
    stack_dir.mkdir(parents=True, exist_ok=True)
    scratch_h5 = SCRATCH / f"{aoi_name}.h5"

    dates = ordered_dates(aoi_name, manifest["dates"])
    if only_dates is not None:
        missing = [d for d in only_dates if d not in dates]
        if missing:
            raise SystemExit(f"{aoi_name}: requested dates not in manifest: {missing}")
        dates = [d for d in dates if d in only_dates]
    log(f"=== {aoi_name}: {len(dates)} dates on track {manifest['track']} ===")
    for date in dates:
        info = manifest["dates"][date]
        out_name = f"{manifest['track']}_{date.replace('-', '')}.tif"
        if (stack_dir / out_name).exists():
            log(f"{aoi_name} {date}: already have {out_name}, skipping")
            continue
        if date in cfg["exclude_dates"]:
            log(f"{aoi_name} {date}: excluded by config, skipping")
            continue

        for attempt in (1, 2):
            log(f"{aoi_name} {date}: downloading {info['size_bytes']/1e9:.2f} GB (attempt {attempt}) ...")
            t0 = time.time()
            code, size = download(info["url"], scratch_h5)
            dt = time.time() - t0
            if code != "200" or size < info["size_bytes"] * 0.95:
                log(f"{aoi_name} {date}: DOWNLOAD FAILED http={code} size={size} (expected ~{info['size_bytes']})")
                scratch_h5.unlink(missing_ok=True)
                continue
            log(f"{aoi_name} {date}: downloaded {size/1e9:.2f} GB in {dt:.0f}s ({size/1e6/dt:.1f} MB/s)")
            try:
                g = read_gcov(str(scratch_h5), cfg["bbox"])
                if g is None:
                    log(f"{aoi_name} {date}: AOI bbox did not intersect this granule's grid — skipping")
                    break
                path = write_date(g, stack_dir)
                log(f"{aoi_name} {date}: wrote {path.name} ({path.stat().st_size/1e6:.2f} MB), "
                    f"maturity={info['maturity']}, mode={info['mode']}")
                break  # success
            except OSError as e:
                # Seen once: gzip/shuffle filter read failure on an otherwise size-correct download —
                # transient corruption, not a code bug (verified: a clean re-download read perfectly). Retry once.
                log(f"{aoi_name} {date}: HDF5 read failed on attempt {attempt} ({e}); "
                    f"{'retrying with a fresh download' if attempt == 1 else 'giving up for this run'}")
            finally:
                scratch_h5.unlink(missing_ok=True)  # ALWAYS delete the raw granule, success or failure


if __name__ == "__main__":
    # Usage: nisar_fetch_all.py <aoi> [date date ...]
    # With no dates given, fetches every non-excluded manifest date for that AOI (full run). With dates
    # given, fetches only those -- used to split one AOI's manifest across multiple machines running in
    # parallel (each machine gets a disjoint slice of dates, same resumable script).
    if len(sys.argv) < 2:
        raise SystemExit(f"usage: {sys.argv[0]} <aoi> [date date ...]")
    aoi_name = sys.argv[1]
    dates_arg = sys.argv[2:] or None
    run_aoi(aoi_name, only_dates=dates_arg)
    log(f"=== {aoi_name} ({'subset: ' + ','.join(dates_arg) if dates_arg else 'full manifest'}) complete ===")
