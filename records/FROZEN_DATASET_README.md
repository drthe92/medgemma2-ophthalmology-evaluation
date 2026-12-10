# Frozen Phase 2 image dataset — why, what, and how to compare

## Why runtime download was dropped

The original Phase 2 notebooks downloaded all 95 images at runtime, inside the
Kaggle kernel. That made the evaluated image set depend on the network on the
day of the run:

- **E4B Phase 2 run (2026-12-05, Kaggle): 122/135 cases ran.** 13 fundus cases
  failed to download — Wikimedia returned **429 Too Many Requests** for
  `fundus_amd_02/04/05`, `fundus_dr_01/02/05/06/07`, `fundus_glaucoma_01`,
  `fundus_normal_03/06/07/08`.
- **Same URLs, prep VM:** 25 Wikimedia `Special:FilePath` URLs timed out on
  `commons.wikimedia.org` in a sequential re-check (0/25), then 20/25 succeeded
  on a later retry — throttling is intermittent, not a property of the URLs.
- A 26B run downloading at runtime would therefore lose a **different** set of
  images, and E4B-vs-26B accuracy would be computed on different denominators.
  The user raised exactly this: "each run loses a different set of images, so
  comparison is hard."

The fix: download every image **once**, verify it, freeze the bytes, and make
every future run read the same frozen files from an attached Kaggle dataset.
No URL downloads happen in the frozen notebooks at all.

## What the frozen set contains

- **95/95 images frozen** — nothing missing. Per modality: OCT 35, corneal
  ulcer (slit-lamp) 22, fundus photo 25, visual field (Humphrey) 13.
- **Location:** `phase2/images/` (one file per `case_id`, original bytes —
  no resize, no recompression, extension from the verified PIL format:
  84 `.jpg`, 10 `.png`, 1 `.gif`).
- **Total size:** 39,902,700 bytes (~38 MiB; zip 39,219,798 bytes).
- **Manifest:** `phase2/images_manifest.csv` — `case_id, filename, source_url,
  sha256, width, height, bytes, downloaded_at, download_source, final_url,
  pil_format`. Every file was opened with PIL and its SHA-256 verified
  (verification script output: 0 mismatches).
- **Full case manifest:** `phase2_manifest.csv` (135 cases incl. 30 MCQ +
  10 vignettes, with ground truth, source citation and licence per case).
- **Download routes that worked (2026-12-05, all from this VM):**
  - 69/70 non-Wikimedia images: direct download, first try.
  - 20/25 Wikimedia images: direct download via the `Special:FilePath`
    redirect, which resolves to `upload.wikimedia.org/...` (recorded in
    `final_url`).
  - The first 5 Wikimedia URLs timed out on the first pass, then all 5
    succeeded on retry — transient throttling, not dead links.
  - `vf_glaucoma_03` (eyeguru.org) returned 403 without a Referer header;
    it downloaded fine with `Referer: https://eyeguru.org/` and a browser
    User-Agent (PNG 600×366, 57,013 B).
  - Route (c) via dell5468 was **not needed** — everything was obtained
    from this VM, so no files were staged on the home server.
- **Kaggle package:** `medgemma2-phase2-images.zip` (images/ +
  images_manifest.csv + phase2_manifest.csv + DATASET_README.txt) and
  `kaggle-dataset/` (same contents unzipped + `dataset-metadata.json`,
  id `ngohuuthe/medgemma2-phase2-images`, private). Upload steps:
  `DATASET_UPLOAD.md`.

## The two frozen notebooks

- `phase2/medgemma2_e4b_kaggle_phase2_frozen.ipynb` — E4B/Ollama.
  Changes vs the original: images load from the attached dataset with
  SHA-256 + PIL validation (no downloads); the robust `extract_diagnosis()`
  from the 26B notebook is applied here too (the original E4B regex left 9
  cases with an empty `model_answer`); image paths resolve from
  `images_manifest.csv` (true extension — the originals wrongly assumed
  `.jpg` for every file, including PNG/GIF bytes).
- `phase2-26b/medgemma2_26b_kaggle_llamacpp_frozen.ipynb` — 26B/llama.cpp.
  Changes vs the original: same frozen image loading; the data-URL MIME
  type is now taken from the real image format (the original hard-coded
  `data:image/jpeg` for every image, including PNG/GIF).
- Everything else is identical to the originals: same embedded 135 cases,
  same per-modality prompts, temperature 0, `think: False` (E4B) /
  llama.cpp `--cpu-moe` flags (26B), same result columns, same summary
  cells. The ONLY intended difference between the E4B and 26B frozen runs
  is the model.
- Kernel metadata with the dataset attached:
  `phase2/kernel-metadata-frozen.json` and
  `phase2-26b/kernel-metadata-frozen.json`.

## How the paired E4B-vs-26B comparison MUST be computed

1. **Denominator = cases that ran on BOTH models.** A case counts only if
   it has a non-empty `model_answer` in both the E4B frozen run and the 26B
   frozen run. With the frozen set this should be all 95 image cases; if
   any case still fails on one model (e.g. a server error), exclude it from
   BOTH models' scores — do not compare 95 vs 82.
2. **Per-case pairing:** join on `case_id`. Report the paired table
   (both correct / E4B-only / 26B-only / both wrong) per modality and per
   disease class, plus McNemar's test on the discordant pairs where the
   counts allow it, otherwise per-modality delta with 95% CI (as planned
   in `TEST_PLAN_26B.md`).
3. **Text cases (30 MCQ + 10 vignettes) need no freezing** — they are
   embedded in the notebooks and identical in both runs.
4. **Pilot subset:** the 11 pilot cases (`pilot_included=true`) are a
   subset of the 135; report their paired score separately for continuity
   with the pilot (7/11 E4B) and the original Phase 2 run (6/11 on the
   Kaggle re-run).

## Re-run plan for the 13 failed fundus cases (E4B)

The 13 fundus cases lost to Wikimedia 429 in the original E4B run are all
in the frozen set (their images downloaded fine here, including the 5 that
failed on Kaggle — e.g. `fundus_dr_01/02/05/06/07` and `fundus_amd_02/04/05`).
Do NOT run a separate "13-case" patch job: instead run the **full frozen
E4B notebook** (all 135 cases) after the dataset is uploaded. That gives:

- a complete E4B result set on exactly the same 95 images the 26B run
  will use, and
- the 13 fundus cases re-scored under identical conditions (same prompt,
  same extraction rule), replacing the original run's 122-case result as
  the E4B reference for the paper.

Then run the frozen 26B notebook, and compute the paired comparison as
above. Both runs need the MED-RAG embed run (started 07:30, 2026-12-05)
to be finished first — Kaggle GPU quota is shared (30 h/week, account
ngohuuthe), and the 26B run alone is estimated at ~1.5–3 h.

## If a frozen image ever has to change

Never edit a file in `images/` in place. Replace it, recompute its SHA-256,
update `images_manifest.csv`, bump the Kaggle dataset to a new version
(`kaggle datasets version -p kaggle-dataset`), and record the change here
with the date and reason. The frozen set is versioned by the dataset
version + the SHA-256 list in `images_manifest.csv`.
