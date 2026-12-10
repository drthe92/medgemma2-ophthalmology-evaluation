# Upload the frozen image dataset to Kaggle

**Dataset:** `ngohuuthe/medgemma2-phase2-images` (private)
**Contents:** 95 frozen images (39.9 MB uncompressed, 39.2 MB zipped) + `images_manifest.csv` + `phase2_manifest.csv`
**Files here:** `medgemma2-phase2-images.zip`, `kaggle-dataset/` (same contents unzipped, ready for the CLI)

## Option A — Kaggle CLI on dell5468 (recommended, same route as the Phase 2 runs)

```bash
# 1. Copy the dataset folder to dell5468 (from this VM; the ssh helper is
#    ~/workspace/goals/daily-morning-paper/hidden_files/ssh_dell.sh,
#    and scp goes through the same Tailscale proxy — use that helper's
#    ProxyCommand setup, do not invent a new SSH route)
scp -r ~/workspace/medgemma2-test/phase2/kaggle-dataset thebom@dell5468:/home/thebom/medgemma2-phase2-images/

# 2. On dell5468, create the dataset (private, id ngohuuthe/medgemma2-phase2-images)
#    The folder already contains dataset-metadata.json.
kaggle datasets create -p /home/thebom/medgemma2-phase2-images
# Expected output: a URL like https://www.kaggle.com/datasets/ngohuuthe/medgemma2-phase2-images

# 3. Verify it landed
kaggle datasets status ngohuuthe/medgemma2-phase2-images
kaggle datasets files ngohuuthe/medgemma2-phase2-images   # should list images/ + the two CSVs
```

Notes:
- `dataset-metadata.json` marks the dataset-level licence as `unknown` on purpose:
  the 95 images have MIXED licences (CC0 / CC-BY / public domain, per source —
  see the `license` column in `phase2_manifest.csv`). Do not change it to a
  single licence; if the CLI rejects `unknown`, set the licence in the Kaggle
  web UI to "Unknown" and keep the per-image licences in the manifest.
- Do NOT upload the images as a public dataset. Private only.
- If a file ever needs replacing, use `kaggle datasets version -p <dir>`
  (new version) — never edit the frozen files in place without bumping the
  version and recording it in `FROZEN_DATASET_README.md`.

## Option B — Browser upload

1. Kaggle → Datasets → New Dataset → upload `medgemma2-phase2-images.zip`
   (the zip contains `images/`, `images_manifest.csv`, `phase2_manifest.csv`).
2. Title: "MedGemma 2 ophthalmology Phase 2 — frozen images (95 cases)".
3. Visibility: **Private**. Licence: Unknown (mixed per-image licences, see manifest).
4. Create, then check the dataset page lists 95 image files.

## Attach the dataset to a frozen kernel

- **CLI:** the frozen kernel metadata files already list it:
  `phase2/kernel-metadata-frozen.json` (`ngohuuthe/medgemma2-e4b-phase2-frozen`)
  and `phase2-26b/kernel-metadata-frozen.json` (`ngohuuthe/medgemma2-26b-phase2-frozen`),
  both with `"dataset_sources": ["ngohuuthe/medgemma2-phase2-images"]`.
  Copy the frozen notebook + its `kernel-metadata-frozen.json` to dell5468 as
  `kernel-metadata.json` in the kernel folder, then `kaggle kernels push -p <dir>`.
- **Browser:** Kaggle notebook → Settings → Data → Add data → search
  `medgemma2-phase2-images` → Add. The notebook then finds it at
  `/kaggle/input/medgemma2-phase2-images/` (it actually resolves the folder by
  searching `/kaggle/input/*/images_manifest.csv`, so a renamed mount still works).
- **Sanity check in the kernel:** the frozen loader cell asserts the dataset is
  attached and prints `Frozen dataset: /kaggle/input/...` plus
  `Frozen images OK: 95/95`. If it prints anything less, STOP — do not run
  inference on a partial set, or the comparison will not be paired.

## What the frozen notebooks are

- `phase2/medgemma2_e4b_kaggle_phase2_frozen.ipynb` — E4B/Ollama, frozen images
- `phase2-26b/medgemma2_26b_kaggle_llamacpp_frozen.ipynb` — 26B/llama.cpp, frozen images

Both write results to `/kaggle/working/results/` with the same columns as the
original Phase 2 run. The ONLY intended difference between the two frozen runs
is the model.
