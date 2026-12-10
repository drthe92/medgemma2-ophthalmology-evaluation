#!/usr/bin/env python3
"""Build the FROZEN Phase 2 image package + frozen notebooks.

1. Kaggle dataset package:
   - medgemma2-phase2-images.zip  (images/ + images_manifest.csv +
     phase2_manifest.csv + DATASET_README.txt)
   - kaggle-dataset/  (same contents unzipped + dataset-metadata.json,
     ready for `kaggle datasets create -p kaggle-dataset` on dell5468)
2. Frozen notebooks (originals NOT overwritten):
   - medgemma2_e4b_kaggle_phase2_frozen.ipynb   (in phase2/)
   - medgemma2_26b_kaggle_llamacpp_frozen.ipynb (in phase2-26b/)
   Both load images from the attached Kaggle dataset instead of
   downloading at runtime. Everything else (prompts, temperature 0,
   think: False / llama.cpp flags, result columns, summaries) is
   identical. Also applies the robust extract_diagnosis() fix to the
   frozen E4B notebook, and fixes the 26B data-URL MIME type (the
   original hard-coded image/jpeg for every image, including PNG/GIF).
3. kernel-metadata-frozen.json in each folder, with the dataset
   attached via dataset_sources.

No Kaggle push/run, no GPU session, no tokens/keys.
"""
import copy
import csv
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE2 = HERE
P26B = HERE.parent / "phase2-26b"
IMAGES = HERE / "images"
IMG_MANIFEST = HERE / "images_manifest.csv"
MANIFEST = HERE / "phase2_manifest.csv"

DATASET_SLUG = "medgemma2-phase2-images"
DATASET_ID = f"ngohuuthe/{DATASET_SLUG}"

FROZEN_LOADER = '''# 4 — FROZEN test images (NO downloads). Images come from the attached Kaggle dataset.
# WHY FROZEN (2026-12-05): runtime downloads lost a DIFFERENT set of images on every run
# (13 fundus cases lost to Wikimedia 429 in the E4B Phase 2 Kaggle run; 25 Wikimedia URLs
# timed out from the prep VM). E4B vs 26B would then not be paired on the same image set.
# This version reads exactly the same 95 files for every run, SHA-256-verified.
import csv, hashlib
from pathlib import Path
from PIL import Image

# Locate the attached dataset: /kaggle/input/<dataset-slug>/ — resolve by finding
# images_manifest.csv rather than hard-coding the slug, in case Kaggle renames it.
_candidates = sorted(Path('/kaggle/input').glob('*/images_manifest.csv'))
assert _candidates, ('Frozen dataset not attached: attach dataset '
                     'ngohuuthe/medgemma2-phase2-images to this notebook '
                     '(Kaggle notebook Settings > Data > Add data, or dataset_sources in kernel-metadata.json)')
DATASET_DIR = _candidates[0].parent
IMG_DIR = DATASET_DIR / 'images'
print('Frozen dataset:', DATASET_DIR)

# images_manifest.csv: filename, sha256, dimensions — verify every file before use.
_frozen = {}
with open(DATASET_DIR / 'images_manifest.csv', newline='', encoding='utf-8') as _f:
    for _rec in csv.DictReader(_f):
        _frozen[_rec['case_id']] = _rec

# 'failed_downloads' name is kept for compatibility with the save/summary cells;
# here it means MISSING/INVALID frozen files (expected: [] if the dataset is attached).
failed_downloads = []
for c in CASES:
    _rec = _frozen.get(c['case_id'])
    if _rec is None:
        failed_downloads.append(c['case_id'])
        print(f"{c['case_id']}: NOT in frozen dataset — SKIPPED")
        continue
    _p = IMG_DIR / _rec['filename']
    _ok = False
    if _p.exists():
        try:
            _data = _p.read_bytes()
            assert hashlib.sha256(_data).hexdigest() == _rec['sha256'], 'sha256 mismatch'
            _im = Image.open(_p); _im.load()
            assert (_im.width, _im.height) == (int(_rec['width']), int(_rec['height'])), 'dimensions mismatch'
            c['local_path'] = str(_p)
            c['frozen_sha256'] = _rec['sha256']
            _ok = True
        except Exception as _e:
            print(f"{c['case_id']}: frozen file failed validation: {_e}")
    if _ok:
        print(f"{c['case_id']:22s} {str(_im.size):14s} {_im.mode:5s} GT: {c['ground_truth'][:60]}")
    else:
        failed_downloads.append(c['case_id'])
        print(f"{c['case_id']}: FAILED frozen validation — will be SKIPPED at inference and logged")
print(f"\\nFrozen images OK: {len(CASES)-len(failed_downloads)}/{len(CASES)}; missing/invalid: {failed_downloads}")
'''

EXTRACT_E4B = '''
# ROBUST answer extraction (fix vs the original E4B notebook, where 9 cases ended up with an
# empty model_answer because the old code only matched a literal "DIAGNOSIS:" line).
# Tries, in order: (1) DIAGNOSIS: line, (2) "the diagnosis is ..." sentence,
# (3) "diagnosis: ..." anywhere, (4) first disease keyword from the modality label set,
# (5) '' (leave for hand grading; raw_output is always preserved).
# Copied from the 26B notebook so both models are scored with the SAME extraction rule.
LABELS = {
    'OCT': ['AMD', 'DME', 'ERM', 'RVO', 'Normal'],
    'Corneal ulcer (slit-lamp)': ['bacterial', 'fungal', 'herpes simplex', 'Acanthamoeba', 'Normal'],
    'Fundus photo': ['Normal', 'Diabetic retinopathy', 'AMD', 'Glaucoma'],
    'Visual field (Humphrey)': None,  # free-text diagnosis, not a fixed label set
}

def extract_diagnosis(raw, modality):
    if not raw:
        return ''
    text = raw.strip()
    m = re.search(r'(?im)^\\s*DIAGNOSIS\\s*:\\s*(.+?)\\s*$', text, re.M)
    if m:
        return m.group(1).strip().strip('*').strip()
    m = re.search(r'(?i)the diagnosis is\\s*:?\\s*\\**(.+?)(?:\\.|\\n|$)', text)
    if m:
        return m.group(1).strip().strip('*').strip()
    m = re.search(r'(?im)diagnosis\\s*:\\s*(.+?)(?:\\n|$)', text)
    if m:
        return m.group(1).strip().strip('*').strip()
    labels = LABELS.get(modality)
    if labels:
        for lab in labels:
            if re.search(r'\\b' + re.escape(lab) + r'\\b', text, re.I):
                return lab
    return ''
'''


def split_cases_cell(src):
    """Split a 'test cases' cell into (CASES-definition part, rest)."""
    marker = "failed_downloads = []"
    i = src.find(marker)
    assert i > 0, "CASES cell has no 'failed_downloads = []' marker"
    return src[:i], src[i:]


def frozen_banner(src, title_note):
    lines = src.split("\n")
    lines[0] = lines[0] + " — FROZEN DATASET version"
    banner = (
        "\n**FROZEN DATASET version (2026-12-05):** images are loaded from the attached Kaggle dataset "
        f"`{DATASET_ID}` (95 files, SHA-256-verified), NOT downloaded at runtime. "
        "Runtime downloads lost a different set of images on every run (13 fundus cases to Wikimedia 429 in "
        "the E4B Phase 2 run), which breaks the paired E4B-vs-26B comparison. Everything else — prompts, "
        "temperature 0, model settings, result columns — is identical to the original notebook. "
        "The ONLY intended difference between the E4B and 26B frozen runs is the model itself.\n"
    )
    return "\n".join(lines[:1]) + banner + "\n".join(lines[1:])


def build_e4b():
    nb = json.load(open(PHASE2 / "medgemma2_e4b_kaggle_phase2.ipynb"))
    nb = copy.deepcopy(nb)
    # Cell 0: banner.
    nb["cells"][0]["source"] = frozen_banner("".join(nb["cells"][0]["source"]), "E4B")
    # Cell 6: keep CASES definition, replace download loop with frozen loader.
    src6 = "".join(nb["cells"][6]["source"])
    head, _rest = split_cases_cell(src6)
    assert "CASES = [" in head and "IMG_DIR" in head
    # The CASES definition references WORK/IMG_DIR; keep those two lines, drop the download loop.
    new6 = head + "\n" + FROZEN_LOADER
    nb["cells"][6]["source"] = new6.splitlines(keepends=True)
    # Cell 7: add `import re` and the robust extractor before the smoke test.
    src7 = "".join(nb["cells"][7]["source"])
    assert "def ask(" in src7 and "# Smoke test" in src7
    src7 = src7.replace("import base64, json, time, requests",
                        "import base64, json, re, time, requests", 1)
    src7 = src7.replace("# Smoke test (text-only) before spending time on images:",
                        EXTRACT_E4B + "\n# Smoke test (text-only) before spending time on images:", 1)
    nb["cells"][7]["source"] = src7.splitlines(keepends=True)
    # Cell 8: use local_path + robust extraction + frozen skip message.
    src8 = "".join(nb["cells"][8]["source"])
    assert 'IMG_DIR / f"{c[\'case_id\']}.jpg"' in src8
    src8 = src8.replace('img = IMG_DIR / f"{c[\'case_id\']}.jpg"',
                        'img = Path(c["local_path"])  # frozen dataset file (true extension from images_manifest.csv)', 1)
    old_extract = ("    diag = ''\n"
                   "    for line in raw.splitlines():\n"
                   "        if line.strip().upper().startswith('DIAGNOSIS:'):\n"
                   "            diag = line.split(':', 1)[1].strip()\n"
                   "            break\n")
    assert old_extract in src8, "E4B cell 8 extraction block not found verbatim"
    src8 = src8.replace(old_extract, "    diag = extract_diagnosis(raw, c['modality'])\n", 1)
    src8 = src8.replace("raw_output='DOWNLOAD FAILED — image could not be verified, case skipped'",
                        "raw_output='FROZEN DATASET MISSING — image not in the attached frozen dataset, case skipped'")
    nb["cells"][8]["source"] = src8.splitlines(keepends=True)
    out = PHASE2 / "medgemma2_e4b_kaggle_phase2_frozen.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def build_26b():
    nb = json.load(open(P26B / "medgemma2_26b_kaggle_llamacpp.ipynb"))
    nb = copy.deepcopy(nb)
    nb["cells"][0]["source"] = frozen_banner("".join(nb["cells"][0]["source"]), "26B")
    # Cell 5: keep CASES definition, replace download loop with frozen loader.
    src5 = "".join(nb["cells"][5]["source"])
    head, _rest = split_cases_cell(src5)
    assert "CASES = [" in head
    new5 = head + "\n" + FROZEN_LOADER
    nb["cells"][5]["source"] = new5.splitlines(keepends=True)
    # Cell 7: fix data-URL MIME type (original hard-coded image/jpeg for every image,
    # including PNG/GIF frozen files). Use the true format from PIL.
    src7 = "".join(nb["cells"][7]["source"])
    old_mime = "content.append({'type': 'image_url', 'image_url': {'url': f'data:image/jpeg;base64,{b64}'}})"
    assert old_mime in src7, "26B cell 7 MIME line not found verbatim"
    new_mime = ("_fmt = Image.open(image_path).format or 'JPEG'\n"
                "        _mime = {'JPEG': 'image/jpeg', 'PNG': 'image/png', 'GIF': 'image/gif', 'WEBP': 'image/webp'}.get(_fmt, 'image/jpeg')\n"
                "        content.append({'type': 'image_url', 'image_url': {'url': f'data:{_mime};base64,{b64}'}})")
    src7 = src7.replace(old_mime, new_mime, 1)
    # PIL import for the MIME fix (cell 7 did not import it).
    src7 = src7.replace("import base64, json, re, time, requests",
                        "import base64, json, re, time, requests\nfrom PIL import Image", 1)
    nb["cells"][7]["source"] = src7.splitlines(keepends=True)
    # Cell 8: use local_path + frozen skip message (extraction already robust here).
    src8 = "".join(nb["cells"][8]["source"])
    assert 'IMG_DIR / f"{c[\'case_id\']}.jpg"' in src8
    src8 = src8.replace('img = IMG_DIR / f"{c[\'case_id\']}.jpg"',
                        'img = Path(c["local_path"])  # frozen dataset file (true extension from images_manifest.csv)', 1)
    src8 = src8.replace("raw_output='DOWNLOAD FAILED — image could not be verified, case skipped'",
                        "raw_output='FROZEN DATASET MISSING — image not in the attached frozen dataset, case skipped'")
    nb["cells"][8]["source"] = src8.splitlines(keepends=True)
    out = P26B / "medgemma2_26b_kaggle_llamacpp_frozen.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def build_dataset_package():
    # Zip: images/ + images_manifest.csv + phase2_manifest.csv + DATASET_README.txt
    readme = (
        "MedGemma 2 ophthalmology Phase 2 — FROZEN image dataset (2026-12-05)\n"
        "=====================================================================\n"
        "95 public, de-identified ophthalmic images (OCT 35, corneal ulcer 22,\n"
        "fundus 25, visual field 13) for the MedGemma 2 E4B vs 26B evaluation.\n"
        "One file per case_id, original bytes (no resize/recompress).\n"
        "images_manifest.csv: case_id, filename, source_url, sha256, width,\n"
        "height, bytes, downloaded_at, download_source, final_url, pil_format.\n"
        "phase2_manifest.csv: the full 135-case manifest (95 images + 30 MCQ +\n"
        "10 vignettes) with ground truth, source citation and license per case.\n"
        "Why frozen: runtime downloads lost a different set of images on every\n"
        "run (13 fundus cases to Wikimedia 429 in the E4B Phase 2 Kaggle run),\n"
        "so E4B vs 26B results were not paired on the same image set.\n"
        "Upload as a PRIVATE Kaggle dataset (id ngohuuthe/medgemma2-phase2-images)\n"
        "and attach it to the frozen notebooks; see DATASET_UPLOAD.md.\n"
    )
    (HERE / "DATASET_README.txt").write_text(readme, encoding="utf-8")
    zip_path = HERE / "medgemma2-phase2-images.zip"
    img_files = sorted(IMAGES.iterdir())
    assert len(img_files) == 95, f"expected 95 images, found {len(img_files)}"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in img_files:
            z.write(p, f"images/{p.name}")
        z.write(IMG_MANIFEST, "images_manifest.csv")
        z.write(MANIFEST, "phase2_manifest.csv")
        z.write(HERE / "DATASET_README.txt", "DATASET_README.txt")
    # Unzipped folder for `kaggle datasets create -p` (CLI uploads a folder).
    ds_dir = HERE / "kaggle-dataset"
    (ds_dir / "images").mkdir(parents=True, exist_ok=True)
    import shutil
    for p in img_files:
        shutil.copy2(p, ds_dir / "images" / p.name)
    shutil.copy2(IMG_MANIFEST, ds_dir / "images_manifest.csv")
    shutil.copy2(MANIFEST, ds_dir / "phase2_manifest.csv")
    shutil.copy2(HERE / "DATASET_README.txt", ds_dir / "DATASET_README.txt")
    metadata = {
        "id": DATASET_ID,
        "title": "MedGemma 2 ophthalmology Phase 2 — frozen images (95 cases)",
        "licenses": [{"name": "unknown"}],
        "description": (
            "Frozen, SHA-256-verified set of 95 public de-identified ophthalmic images "
            "(OCT 35, corneal ulcer 22, fundus 25, visual field 13) for the MedGemma 2 "
            "E4B vs 26B evaluation paper. One file per case_id, original bytes. "
            "Per-image source, citation and license are in phase2_manifest.csv; "
            "per-file SHA-256 and dimensions are in images_manifest.csv. "
            "Mixed licences (CC0 / CC-BY / public domain per source) — see the manifest; "
            "the dataset-level licence is therefore marked unknown."
        ),
    }
    (ds_dir / "dataset-metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return zip_path, ds_dir


def build_kernel_metadata():
    for folder, code_file, kid, title in [
        (PHASE2, "medgemma2_e4b_kaggle_phase2_frozen.ipynb",
         "ngohuuthe/medgemma2-e4b-phase2-frozen",
         "MedGemma 2 E4B Phase 2 — Ophthalmology, frozen dataset (135 cases)"),
        (P26B, "medgemma2_26b_kaggle_llamacpp_frozen.ipynb",
         "ngohuuthe/medgemma2-26b-phase2-frozen",
         "MedGemma 2 26B MoE Phase 2 — Ophthalmology, frozen dataset (135 cases, llama.cpp CPU-MoE)"),
    ]:
        meta = {"code_file": code_file, "dataset_sources": [DATASET_ID],
                "enable_gpu": True, "enable_internet": True, "id": kid,
                "is_private": True, "kernel_type": "notebook", "language": "python",
                "title": title}
        (folder / "kernel-metadata-frozen.json").write_text(
            json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def main():
    zip_path, ds_dir = build_dataset_package()
    print("zip:", zip_path, zip_path.stat().st_size, "bytes")
    print("dataset folder:", ds_dir)
    e4b = build_e4b()
    print("frozen E4B notebook:", e4b)
    n26 = build_26b()
    print("frozen 26B notebook:", n26)
    build_kernel_metadata()
    print("kernel-metadata-frozen.json written in both folders")


if __name__ == "__main__":
    main()
