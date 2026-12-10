MedGemma 2 ophthalmology Phase 2 — FROZEN image dataset (2026-12-05)
=====================================================================
95 public, de-identified ophthalmic images (OCT 35, corneal ulcer 22,
fundus 25, visual field 13) for the MedGemma 2 E4B vs 26B evaluation.
One file per case_id, original bytes (no resize/recompress).
images_manifest.csv: case_id, filename, source_url, sha256, width,
height, bytes, downloaded_at, download_source, final_url, pil_format.
phase2_manifest.csv: the full 135-case manifest (95 images + 30 MCQ +
10 vignettes) with ground truth, source citation and license per case.
Why frozen: runtime downloads lost a different set of images on every
run (13 fundus cases to Wikimedia 429 in the E4B Phase 2 Kaggle run),
so E4B vs 26B results were not paired on the same image set.
Upload as a PRIVATE Kaggle dataset (id ngohuuthe/medgemma2-phase2-images)
and attach it to the frozen notebooks; see DATASET_UPLOAD.md.
