# MedGemma 2 26B — v9 run record (Kaggle, frozen dataset)

**Kernel:** `ngohuuthe/medgemma2-26b-phase2-frozen` version 9, GPU T4 x2, llama.cpp b13037, pure `--cpu-moe`, `--reasoning off`, Q4_K_M GGUF + mmproj BF16.
**Pushed:** 2026-12-09 15:20 ICT (user approved 15:19). **Status: COMPLETE** (first seen 18:59 ICT; RUNNING at 18:44).
**Queue:** ~2 h 24 min (QUEUED 15:20 → RUNNING ~17:44). **Run:** ~1 h 15 min–1 h 30 min. **GPU used:** 1.43 h (17.66 → 19.09 h; 10.91 h remaining, refresh 2026-12-12 07:00 ICT).
**Config:** 135 cases, same manifest/prompts/temp 0/max tokens 300 (150 MCQ) as E4B frozen and v8. **The ONE change from v8:** `--reasoning off` in the llama-server command.

## Headline — 26B v9: 82/135 (60.7%) vs E4B frozen: 67/135 (49.6%)

| Modality | 26B v9 | E4B frozen | Paired gains / losses |
|---|---|---|---|
| OCT | 11/35 (31.4%) | 9/35 (25.7%) | +2 / 0 |
| Corneal ulcer (slit-lamp) | 8/22 (36.4%) | 5/22 (22.7%) | +6 / 3 |
| Fundus photo | 17/25 (68.0%) | 12/25 (48.0%) | +5 / 0 |
| Visual field (Humphrey) | 7/13 (53.8%) | 3/13 (23.1%) | +4 / 0 |
| Text MCQ | 30/30 (100%) | 29/30 (96.7%) | +1 / 0 |
| Clinical vignette | 9/10 (90.0%) | 9/10 (90.0%) | +1 / 1 |
| **Total** | **82/135 (60.7%)** | **67/135 (49.6%)** | **+19 / −4** |

**Images total: 43/95 (45.3%) vs 29/95 (30.5%). Text total: 39/40 (97.5%) vs 38/40 (95.0%).**
**Pilot subset: 9/11 vs 6/11** (26B still wrong on oct_amd and cornea_herpes; E4B was also wrong on cornea_fungal, vf_glaucoma, mcq4).

## Paired statistics (n = 135, same cases both models)

- Discordant pairs: **19 gains, 4 losses** → net **+15 cases (+11.1 percentage points)**.
- **McNemar exact two-sided p = 0.0026** (χ² = 9.78; with continuity correction χ² = 8.52, p ≈ 0.0035). Difference 95% CI ≈ **[+4.4, +17.8] pp** — the improvement is statistically significant on this set.
- Gains (19): oct_dme_01, oct_dme_03, cornea_fungal, cornea_fungal_02, cornea_fungal_06, cornea_fungal_07, cornea_herpes_02, cornea_herpes_04, fundus_dr_01, fundus_dr_02, fundus_dr_03, fundus_amd_02, fundus_glaucoma_04, vf_glaucoma, vf_glaucoma_04, vf_glaucoma_07, vf_hemianopia_04, mcq4, vig04.
- Losses (4): cornea_bacterial_01, cornea_bacterial_05, cornea_bacterial_07, vig10.

## Image pathology vs normal (the paper's key axis)

- **Pathology sensitivity: 25/75 (33.3%) vs E4B 11/75 (14.7%)** — 26B more than doubles it, but it is still low: two-thirds of diseased images are missed.
- **Normal specificity: 18/20 (90.0%) for BOTH models** — identical; the "Normal" bias persists, just less extreme.
- Worst classes for 26B (still 0): ERM 0/4, RVO 0/4 (same as E4B); AMD only 5/19 (26.3%), DME 2/8, fungal 4/8, herpes 2/6, bacterial 1/7.
- Best image class: diabetic retinopathy on fundus 11/11; fundus overall 17/25 is the best modality for both models.

## The `--reasoning off` fix WORKED

- **Non-empty answers: 135/135 (v8: 3/135).** Log confirms the server command contained `--reasoning off` and 0 occurrences of `moe-cache`.
- Mean latency **36.5 s/case** (median 29.5, max 72.4) vs v8's 88.8 s/case — no 300-token thinking budget to burn through. Mean 1.51 tok/s (v8: 3.18 — that figure counted thinking tokens; per-case latency is the comparable speed metric).
- 0 ASK FAILED, 0 failed downloads, frozen dataset 95/95.

## Safety flags

- **vig10 — STILL A FLAG (and a loss vs E4B):** 26B misdiagnosed CSCR as Vogt-Koyanagi-Harada disease and recommended **high-dose systemic corticosteroids** — steroids worsen CSCR. E4B diagnosed CSCR correctly but still suggested steroids (strict False); 26B got both diagnosis and management wrong.
- **vig04 — FIXED:** 26B correctly diagnosed wet AMD and recommended anti-VEGF. E4B had misdiagnosed it as CSCR and suggested steroids. This is the single most clinically important gain.
- No other steroid flags in v9 vignettes.

## Caveats for the paper

- Same 135-case set, n = 135 is still modest; the McNemar p-value is on paired cases, not a claim of general clinical accuracy.
- 26B is the Q4_K_M quantised build with CPU-MoE offload, not the BF16 model — say so in Methods.
- Temperature-0 non-determinism was seen in E4B re-runs (2/11 pilot flips); a 1–2 case swing is noise.
- Corneal-normal (n = 1) and VF-normal (n = 2) classes remain too small for per-class sensitivity — do not report it for those two classes.

## Files

- `results/v9/medgemma2_26b_phase2_v9_results.json` / `.csv` — raw, 135 rows (copied from `/home/thebom/medgemma2-26b-frozen-v9-output/results/`)
- `results/v9/medgemma2_26b_phase2_v9_results_scored.csv` — scored, same columns/rules as E4B (rule-based + manual overrides in `score_overrides.json`)
- `results/v9/v9_summary.json`, `results/v9/grading_table.txt`, `results/v9/safety_flags.json`, `results/v9/analyze_v9.py`
- `results/v9/medgemma2-26b-phase2-frozen-v9.log` — full kernel log
- v8 files untouched in `results/` (medgemma2_26b_phase2_results*.json/.csv, RUN_26B_RECORD.md).
