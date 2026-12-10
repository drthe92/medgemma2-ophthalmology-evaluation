#!/usr/bin/env python3
"""Sequential re-verification of the 25 Wikimedia Special:FilePath URLs in
phase2_manifest.csv (2026-12-05, pre-Kaggle-run check).

SEQUENTIAL on purpose: the parallel HEAD check in Phase 2 prep timed out
on commons.wikimedia.org (throttling, not 404s). One URL at a time, with a
small delay between requests. For each URL: HEAD (follow redirects), then
GET the file, confirm Content-Type is an image and PIL can open it, and
record size/dimensions. Writes verify_wikimedia_20261205.json next to this
script. No tokens/keys involved.
"""
import csv
import json
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "phase2_manifest.csv"
OUT = HERE / "verify_wikimedia_20261205.json"

UA = {"User-Agent": "MedGemma2-Ophthalmology-Eval/1.0 (research; contact: medbooksvn@gmail.com)"}


def main():
    rows = list(csv.DictReader(open(MANIFEST, encoding="utf-8")))
    wik = [r for r in rows if "wikimedia" in r.get("source_url", "").lower()]
    print(f"wikimedia rows: {len(wik)}")
    results = []
    for i, r in enumerate(wik, 1):
        url = r["source_url"]
        rec = {"case_id": r["case_id"], "url": url, "ok": False}
        try:
            h = requests.head(url, headers=UA, allow_redirects=True, timeout=30)
            rec["head_status"] = h.status_code
            rec["head_content_type"] = h.headers.get("Content-Type")
            rec["final_url"] = h.url
            g = requests.get(url, headers=UA, timeout=60)
            rec["get_status"] = g.status_code
            rec["get_content_type"] = g.headers.get("Content-Type")
            rec["bytes"] = len(g.content)
            img = Image.open(BytesIO(g.content))
            img.load()
            rec["pil_format"] = img.format
            rec["pil_size"] = list(img.size)
            rec["ok"] = True
        except Exception as e:  # noqa: BLE001 - record and continue
            rec["error"] = f"{type(e).__name__}: {e}"
        results.append(rec)
        status = "OK" if rec["ok"] else f"FAIL {rec.get('error', rec.get('head_status'))}"
        print(f"[{i}/{len(wik)}] {r['case_id']}: {status}", flush=True)
        if i < len(wik):
            time.sleep(3)
    ok = sum(1 for r in results if r["ok"])
    print(f"RESULT: {ok}/{len(results)} OK")
    OUT.write_text(json.dumps(
        {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.localtime()),
         "n": len(results), "n_ok": ok, "results": results},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
