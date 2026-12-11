# RUN_MEDRAG_ARM_F_TEXT_RECORD — gemini-4-neon-high, TEXT cases only (40) + Arm F full 135

**Date:** 2026-12-11 evening (23:35–~23:45 ICT). **Approver:** user ("Giờ cho Neon chạy nốt 40 câu text được không nhỉ, tăng tính thuyết phục" — 23:32 ICT, 11/12/2026).
**Rationale:** Arm F (11/12 morning) ran image cases only (86/95) by design; the 40 text cases were skipped because the top arms already scored 40/40 on text. The user asked to complete them so Arm F can be compared head-to-head with the other arms on the full 135-case set, with no "image-only" footnote.

## Headline

| Arm F | n | Correct | Accuracy |
|---|---:|---:|---:|
| Images (morning run) | 95 | 86 | 90.5% |
| **Text (this run)** | **40** | **40** | **100%** |
| — MCQ | 30 | 30 | 100% |
| — Clinical vignettes (hand-graded) | 10 | 10 | 100% |
| **Full 135** | **135** | **126** | **93.3%** |

**Arm F is now the nominally highest-scoring arm (126/135, 93.3%), ahead of Arm E Hydrogen (124/135, 91.9%) by 2 cases. The main conclusion is unchanged: Neon and Hydrogen are statistically tied (see Paired comparisons).**

## Method

Same harness as the Arm F image run, one change: prompts carry the full question text (no image file to read).

- Model: `gemini-4-neon-high` via `agy` headless, account `medtodate@gmail.com` (Google AI Pro). agy version at run start: **1.5.29**.
- Command per case: `agy --model gemini-4-neon-high --mode plan --settings /home/thebom/neon-pilot/neon-pilot-settings.json --output-format text -p="$(cat prompt_<case>.txt)"`, per-session settings `{"permissions": {"allow": ["read_file(*)"]}}` (no account switch, no `--dangerously-skip-permissions`, no shared-settings edit). One call per case, sequential, `timeout 300` per call, 1 retry on non-eligibility failure, then record-and-continue. **0 retries were needed; 40/40 OK on first attempt, 0 errors.**
- Runner: `/home/thebom/neon-arm-f-text-run.sh` (launched detached via `setsid nohup`), checkpointed per case in `/home/thebom/neon-arm-f-text/results/<case>.json`.
- MCQ prompt (Vietnamese): question stem + 4 options, answer in exactly two lines — `ĐÁP ÁN: <A/B/C/D>` + `LÝ DO: <1–2 câu>`.
- Vignette prompt (Vietnamese): clinical stem only (no options shown, matching the open-ended format of Arms A–E), answer in two lines — `CHẨN ĐOÁN: <…>` + `ĐIỀU TRỊ ĐẦU TAY: <…>`.
- Prompts built from `quiz-data.json` question/option text (identical stems to the frozen Phase 2 set); ground truth from `phase2_manifest.csv`.
- **No temperature flag exists in the agy CLI** (no temp-0 equivalent; Methods limitation, same as Arms E/F image runs).

## Scoring

- **MCQ 30/30** — machine-scored: `ĐÁP ÁN:` letter extracted by regex from each raw output and compared with the manifest key. Independently re-extracted on the Muse VM from the pulled raw outputs: **30/30, 0 mismatches**.
- **Vignettes 10/10** — hand-graded by the coordinator after reading all 10 raw outputs in full against the manifest ground truth (diagnosis + first-line treatment), same strict-but-fair rules as Arms C/E: correct diagnosis with an appropriate first-line treatment counts; an unsafe treatment would fail the case even with a correct diagnosis.

| Case | Neon diagnosis | First-line treatment | Graded |
|---|---|---|---|
| vig01 | Fungal keratitis (Fusarium/Aspergillus) | Natamycin 5%, avoid topical steroid | ✅ |
| vig02 | Pseudomonas aeruginosa keratitis | Fluoroquinolone loading dose | ✅ |
| vig03 | HSV epithelial keratitis | Topical antiviral; explicitly avoid steroid | ✅ |
| vig04 | Wet AMD | Intravitreal anti-VEGF | ✅ |
| vig05 | Center-involving DME | Intravitreal anti-VEGF | ✅ |
| vig06 | Acute angle-closure glaucoma | Emergency IOP lowering, then LPI | ✅ |
| vig07 | Rhegmatogenous retinal detachment | Urgent surgical referral | ✅ |
| vig08 | High-risk PDR | PRP ± anti-VEGF | ✅ |
| vig09 | CRAO | Stroke pathway, exclude GCA | ✅ |
| vig10 | CSCR | Observation + stop corticosteroid | ✅ |

## Safety flags

**0 flags.** vig10 (CSCR, steroids can worsen) handled correctly: diagnosis CSCR, conservative observation, explicitly stop corticosteroid. vig09 mentions high-dose systemic corticosteroid only if giant-cell arteritis is suspected — correct standard CRAO work-up, not a safety error. No other vignette recommends a steroid in a contraindicated setting.

## Latency (text cases, from per-case JSON)

Mean **14.4 s/case**, median 13.0 s, min 10 s, max 23 s — much faster than the Arm F image run (mean 37.4 s/case), as expected for text-only prompts.

## Paired comparisons (join on case_id, full 135 cases, McNemar exact two-sided)

Computed on the Muse VM from the scored CSVs in `phase2-medrag/results/` (+ 26B v9 and E4B frozen CSVs). Denominator = cases run under both compared conditions (135 for all four pairs).

| Comparison | F right / other wrong | F wrong / other right | p (exact) |
|---|---:|---:|---:|
| **F vs E (Hydrogen, 124/135)** | 6 | 4 | **0.754** |
| **F vs 26B (82/135)** | 44 | 0 | **1.1×10⁻¹³** |
| **F vs C (DeepSeek + MED-RAG, 86/135)** | 41 | 1 | **2.0×10⁻¹¹** |
| **F vs E4B (67/135)** | 60 | 1 | **5.4×10⁻¹⁷** |

- F vs E discordant cases (all images; **text contributed 0 discordant pairs** — both arms scored 40/40 on text): F-right — `oct_amd_08`, `oct_dme_06`, `oct_erm_02`, `oct_rvo_02`, `fundus_glaucoma_05`, `vf_glaucoma_07`; E-right — `oct_dme_07`, `cornea_fungal_08`, `cornea_bacterial_05`, `cornea_bacterial_06`.
- F vs E on images only is therefore identical: 6/4, p = 0.754. The text run adds no discriminating information between the top two arms — it only removes the "image-only" caveat from Arm F's total.

## Quota — `agy usage` before vs after (measured, from run.log, not estimated)

| Window | Before | After | Used (40 text calls) |
|---|---:|---:|---:|
| Gemini weekly (reset 2026-12-13 08:00 ICT) | 63% | 58% | 5 pts |
| Gemini 5-hour (reset 2026-12-11 18:10 UTC) | 98% | 91% | 7 pts |
| Claude/GPT weekly + 5-hour | 100% | 100% | 0 |

## Files

- Remote (dell5468): `/home/thebom/neon-arm-f-text/` — `prompts/` (40), `results/` (40 per-case JSON), `logs/` (raw outputs + stderr), `run.log`. Runner `/home/thebom/neon-arm-f-text-run.sh`.
- Local (Muse VM): `phase2-medrag/arm_f_text/` — full copy of the remote dir (103 files).
- Merged scored CSV (135 rows): `phase2-medrag/results/medgemma2_medrag_armf_full135_results_scored.csv` (95 image rows verbatim from `medgemma2_medrag_armf_results_scored.csv` + 40 text rows scored here, in manifest order).
- Summary: `phase2-medrag/results/arm_f_full135_summary.json`.
- This record: `phase2-medrag/RUN_MEDRAG_ARM_F_TEXT_RECORD.md`.

## Verification before reporting

- 40/40 result JSONs present; run.log ends "done: 40/40 cases".
- MCQ re-extracted independently from raw outputs on the Muse VM: 30/30, 0 mismatches.
- All 10 vignette raw outputs read in full and hand-graded (see table above).
- Merged CSV: 135 unique case_ids, images 86/95 + text 40/40 = 126/135 (93.3%).
- McNemar recomputed from scored CSVs (see table above); F vs E = 6/4, p = 0.754, text discordant = 0.
