#!/usr/bin/env python3
"""Download all 95 Phase 2 manifest images to a frozen local package.

Route (a): this VM, requests, sequential, proper UA, sleep between
Wikimedia requests. Wikimedia URLs get a short timeout and are deferred
to the dell5468 route (c) on failure rather than burning 30s each.
Writes images/<case_id>.<ext> (original bytes, no resize/recompress)
and images_manifest.csv (case_id, filename, source_url, sha256, width,
height, bytes, downloaded_at, download_source, final_url, pil_format).
Only the manifest's 95 image rows are attempted. No tokens/keys.
Usage: python3 download_frozen.py [--only-non-wikimedia | --only-wikimedia | --only CASE_ID,...]
"""
import argparse
import csv
import hashlib
import json
import sys
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "phase2_manifest.csv"
OUTDIR = HERE / "images"
OUT_CSV = HERE / "images_manifest.csv"
UA = {"User-Agent": "MedGemma2-Ophthalmology-Eval/1.0 (research; contact: medbooksvn@gmail.com)"}


def download_one(url, timeout=30):
    """GET with redirects; returns (content, final_url). Raises on error."""
    r = requests.get(url, headers=UA, timeout=timeout, allow_redirects=True)
    r.raise_for_status()
    return r.content, r.url


def validate(content):
    """Return (format, width, height). Raises if not a real image."""
    img = Image.open(BytesIO(content))
    img.load()
    return img.format, img.width, img.height


def ext_for(fmt, url):
    # Prefer PIL format; fall back to URL suffix.
    m = {"JPEG": "jpg", "PNG": "png", "GIF": "gif", "WEBP": "webp", "BMP": "bmp"}
    if fmt in m:
        return m[fmt]
    suffix = url.split("?")[0].rsplit(".", 1)[-1].lower()
    return suffix if suffix in ("jpg", "jpeg", "png", "gif", "webp") else "bin"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only-non-wikimedia", action="store_true")
    ap.add_argument("--only-wikimedia", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(MANIFEST, encoding="utf-8")))
    imgs = [r for r in rows if r.get("source_url")]
    if args.only_non_wikimedia:
        imgs = [r for r in imgs if "wikimedia" not in r["source_url"].lower()]
    if args.only_wikimedia:
        imgs = [r for r in imgs if "wikimedia" in r["source_url"].lower()]
    if args.only:
        wanted = set(args.only.split(","))
        imgs = [r for r in imgs if r["case_id"] in wanted]

    OUTDIR.mkdir(parents=True, exist_ok=True)
    # Load existing manifest so re-runs don't re-download good files.
    existing = {}
    if OUT_CSV.exists():
        for rec in csv.DictReader(open(OUT_CSV, encoding="utf-8")):
            existing[rec["case_id"]] = rec

    results = []
    for i, r in enumerate(imgs, 1):
        cid, url = r["case_id"], r["source_url"]
        is_wiki = "wikimedia" in url.lower()
        # Skip if already downloaded and valid.
        if cid in existing:
            p = OUTDIR / existing[cid]["filename"]
            if p.exists():
                try:
                    fmt, w, h = validate(p.read_bytes())
                    results.append({**existing[cid], "status": "already_present"})
                    print(f"[{i}/{len(imgs)}] {cid}: already present {p.name}", flush=True)
                    continue
                except Exception:
                    print(f"[{i}/{len(imgs)}] {cid}: existing file invalid, re-downloading", flush=True)
        rec = {
            "case_id": cid, "filename": "", "source_url": url, "sha256": "",
            "width": "", "height": "", "bytes": "", "downloaded_at": "",
            "download_source": "this-vm-curl-requests", "final_url": "",
            "pil_format": "", "status": "failed", "error": "",
        }
        timeout = 15 if is_wiki else 30
        try:
            content, final_url = download_one(url, timeout=timeout)
            fmt, w, h = validate(content)
            ext = ext_for(fmt, url)
            fname = f"{cid}.{ext}"
            p = OUTDIR / fname
            p.write_bytes(content)
            rec.update({
                "filename": fname,
                "sha256": hashlib.sha256(content).hexdigest(),
                "width": w, "height": h, "bytes": len(content),
                "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.localtime()),
                "final_url": final_url, "pil_format": fmt, "status": "ok",
            })
            print(f"[{i}/{len(imgs)}] {cid}: OK {fname} {fmt} {w}x{h} {len(content)}B via {final_url[:60]}", flush=True)
        except Exception as e:  # noqa: BLE001
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
            print(f"[{i}/{len(imgs)}] {cid}: FAIL {rec['error']}", flush=True)
        results.append(rec)
        time.sleep(3 if is_wiki else 0.5)

    # Merge with existing manifest, keep ok rows.
    merged = {rec["case_id"]: rec for rec in existing.values()}
    for rec in results:
        if rec["status"] in ("ok", "already_present"):
            merged[rec["case_id"]] = {k: rec[k] for k in
                ("case_id", "filename", "source_url", "sha256", "width", "height",
                 "bytes", "downloaded_at", "download_source", "final_url", "pil_format")}
        else:
            merged.pop(rec["case_id"], None)
    # Write manifest sorted by case_id.
    fields = ["case_id", "filename", "source_url", "sha256", "width", "height",
              "bytes", "downloaded_at", "download_source", "final_url", "pil_format"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for cid in sorted(merged):
            w.writerow(merged[cid])
    ok = sum(1 for r in results if r["status"] in ("ok", "already_present"))
    print(f"RESULT this run: {ok}/{len(results)} OK; frozen total now {len(merged)}/95")
    # Also write a failures file for the next route.
    fails = [r for r in results if r["status"] == "failed"]
    (HERE / "download_failures.json").write_text(
        json.dumps({"checked_at": time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.localtime()),
                    "n_failed": len(fails), "failures": fails}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print("failures:", [r["case_id"] for r in fails])


if __name__ == "__main__":
    main()
