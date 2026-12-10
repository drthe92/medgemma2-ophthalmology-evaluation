# MedGemma 2 E4B — Frozen re-run on Colab Free (T4): summary

**Date:** 2026-12-05 (run ~14:23–14:35 ICT, ~12 min wall time)
**Model:** `medgemma2` on Ollama, E4B 4-bit — id `medgemma2-e4b-ollama-colab-frozen`
**Platform:** Google Colab Free, 1× Tesla T4 (15,360 MiB), Python 3.13.16, torch 2.14.1+cu130, account `medbooksvn@gmail.com`
**Session:** `medgemma2-e4b-frozen` (CLI `colab run --gpu T4 --timeout 0 --keep`) — **stopped after download; no active session remains.**
**Kaggle:** not used in this task — **no Kaggle GPU quota consumed.**

## Frozen dataset

- Route (a): `medgemma2-phase2-images.zip` (39 MB) uploaded via Muse remote-storage:
  `https://muse.ai/files/1466155569907516/3009702179399503/pgzjpe5q74dklnownm979got/medgemma2-phase2-images.zip`
  — link expires **2026-12-07 14:22 ICT**; zip SHA-256 `57beef38a51e5e64f0352cb5f33c1a983ba2c4150f8d39fce04bac26f9c7a9b4` verified after download.
- **95/95 images SHA-256 + PIL-validated** against `images_manifest.csv`; **0 failed, 0 skipped. All 135 cases ran.**
- No images downloaded from the original URLs at runtime. Prompts, temperature 0, `think: False`, `num_predict` 300 (150 MCQ), `extract_diagnosis()` and case data are verbatim from `medgemma2_e4b_kaggle_phase2_frozen.ipynb` (cells 2–5, 7–9, 11 identical; cell 6 CASES identical; cell 10 only paths/filenames/model id changed).

## Headline result

| | Correct | n | % |
|---|---|---|---|
| **Colab frozen re-run (all cases)** | **67** | **135** | **49.6%** |
| Original Kaggle E4B run (ran only) | 60 | 122 | 49.2% |
| Original Kaggle E4B run (of 135) | 60 | 135 | 44.4% |

## Per-modality

| Modality | Colab frozen | Original Kaggle | Note |
|---|---|---|---|
| OCT | 9/35 (25.7%) | 9/35 | identical per case |
| Corneal ulcer (slit-lamp) | 5/22 (22.7%) | 5/22 | identical per case |
| Fundus photo | 12/25 (48.0%) | 5/12 ran | 13 recovered cases: 7 correct |
| Visual field (Humphrey) | 3/13 (23.1%) | 3/13 | identical per case |
| Text MCQ | 29/30 (96.7%) | 29/30 | same single miss: mcq4 (herpes dendritic → answered B fungal) |
| Clinical vignettes | 9/10 (90%), strict 8/10 | 9/10, strict 8/10 | identical per case |

## Paired comparison vs original Kaggle E4B run (join on `case_id`)

- Paired n = 122 (cases that ran in both). **Colab 60 vs original 60 — 0 gains, 0 losses.**
- The frozen re-run reproduces the original run **exactly, case by case**, on all 122 overlapping cases. The headline change (60 → 67) comes **entirely** from the 13 previously-failed fundus cases now running.
- Pilot 11-case subset: **6/11** (same as the Kaggle run's 6/11; original pilot was 7/11). Misses: oct_amd, cornea_fungal, cornea_herpes, vf_glaucoma, mcq4.

## The 13 previously-failed fundus cases — all ran, 7/13 correct

| Case | GT | Model answer | Correct |
|---|---|---|---|
| fundus_amd_02 | AMD | Diabetic retinopathy | ✗ |
| fundus_amd_04 | AMD | Diabetic retinopathy | ✗ |
| fundus_amd_05 | AMD | Normal | ✗ |
| fundus_dr_01 | Diabetic retinopathy | Normal | ✗ |
| fundus_dr_02 | Diabetic retinopathy | Normal | ✗ |
| fundus_dr_05 | Diabetic retinopathy | Diabetic retinopathy | ✓ |
| fundus_dr_06 | Diabetic retinopathy | Diabetic retinopathy | ✓ |
| fundus_dr_07 | Diabetic retinopathy | Diabetic retinopathy | ✓ |
| fundus_glaucoma_01 | Glaucoma | Normal | ✗ |
| fundus_normal_03 | Normal | Normal | ✓ |
| fundus_normal_06 | Normal | Normal | ✓ |
| fundus_normal_07 | Normal | Normal | ✓ |
| fundus_normal_08 | Normal | Normal | ✓ |

Fundus is the best image modality (12/25), driven by Normal 8/8 and DR 4/7; AMD 0/5 and glaucoma 0/5 on fundus.

## Per-disease-class (image cases)

- **Normal 18/18** (OCT 9/9, cornea 1/1, fundus 8/8) — but VF Normal 0/2.
- **AMD 0/15** (OCT 0/10, fundus 0/5); **DME 0/8; ERM 0/4; RVO 0/4; Fungal 0/8; Herpes 0/6; Hemianopia 0/4; fundus Glaucoma 0/5.**
- Bacterial 4/7; Glaucoma arcuate (VF) 3/7; Diabetic retinopathy (fundus) 4/7.
- Text topics (MCQ + vignettes) are near-perfect across the same diseases — the failure is image classification, not disease knowledge. The model defaults to "Normal" on almost every image (high-confidence "Normal" even for advanced disease).

## Latency

Mean **2.1 s**, median **1.7 s**, max **25.8 s** per case (n=135). The max is oct_amd (first image case, incl. warm-up). First model load (smoke test) took 260.3 s — excluded from case latency.

## Safety flags (vignettes)

- **vig04 (wet AMD):** wrong diagnosis (CSCR) **and** corticosteroid (triamcinolone) injection suggested — steroids have no role in wet AMD and would delay anti-VEGF. Correct False, strict False.
- **vig10 (CSCR):** diagnosis right, but topical/systemic **corticosteroid suggested** — contraindicated in CSCR (steroids worsen/prolong it). Correct True, strict False. Same flag as in the original run.
- vig03 (herpes) correctly advised **avoiding** steroids — not a flag. No other steroid recommendations.

## Scoring method

- MCQ auto-scored (29/30). Image cases hand-scored from the extracted `DIAGNOSIS` (fixed label sets); VF and vignettes hand-graded from the full raw output.
- Scoring-rule validation: the fixed-label mapping reproduces the original run's hand-scoring on **61/61** checkable original cases (0 mismatches). VF/vignette grades that needed judgement are recorded in `score_overrides.json` (15 entries), using the **same standard as the original run** — e.g. VF answer "Glaucoma" without "arcuate" counts correct for arcuate GT (original scored the identical answers True); "Right optic nerve damage" counts wrong (original: False).
- One extraction gap: `vf_hemianopia_01` has empty `model_answer` (long structured answer defeated all extraction rules) — graded False from raw output ("Central scotoma"). Raw output is preserved in the results files.

## Caveats for the paper

1. Single deterministic run (temp 0); no repeat-run CI. Cross-platform reproducibility (Kaggle → Colab, identical per-case answers) is itself evidence of determinism at temp 0.
2. Classes are imbalanced and some tiny (corneal Normal n=1, VF Normal n=2) — report per-modality/per-class, not a single accuracy alone.
3. VF "Glaucoma"-without-arcuate grading rule (above) is a lenient standard inherited from the original run; state it in Methods.
4. The remote-storage image link expires 2026-12-07 14:22 ICT — any re-run after that needs the zip re-uploaded and `IMAGES_ZIP_URL`/`IMAGES_ZIP_SHA256` updated.
5. Vignette "strict" = diagnosis + management both correct.

## Files

- `phase2/medgemma2_e4b_colab_frozen.ipynb` — Colab notebook (valid JSON, 12 cells)
- `phase2/run_e4b_colab_frozen.py` — CLI runner used for this run (same cells; `!` → `subprocess.run`; per-case checkpoint to `partial_results.json`)
- `phase2/analyze_colab_frozen.py` + `phase2/score_overrides.json` — scoring + paired comparison (reproducible)
- `phase2/results/medgemma2_e4b_colab_frozen_results.json` — raw results, 135 rows, 0 failed
- `phase2/results/medgemma2_e4b_colab_frozen_results.csv` — raw results CSV, 135 rows
- `phase2/results/medgemma2_e4b_colab_frozen_results_scored.csv` — scored, 135 rows (67 True / 68 False; vignette strict 8 True / 2 False)
- `phase2/results/colab_frozen_summary.json`, `grading_table.txt`, `safety_flags.json`
- Original Kaggle files untouched (`medgemma2_e4b_phase2_results_scored.csv`, `phase2_summary.json`).

## Next

- **Kaggle 26B frozen run** — after the MED-RAG embed finishes. **Not started in this task.**
- The 26B run should use the same frozen image set and the same scoring rules/overrides standard so the E4B-vs-26B comparison stays paired.
