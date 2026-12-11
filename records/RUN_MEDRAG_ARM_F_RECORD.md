# RUN_MEDRAG_ARM_F_RECORD — gemini-4-neon-high, IMAGE cases only (95)

> **Addendum 11/12/2026:** this record documents the image-only run only. The 40 text cases were run later the same evening (see `RUN_MEDRAG_ARM_F_TEXT_RECORD.md`): MCQ 30/30 + vignettes 10/10, so Arm F now has a full-135 total of **126/135 (93.3%)** — see `results/medgemma2_medrag_armf_full135_results_scored.csv` and `results/arm_f_full135_summary.json`. The image-only figures below (86/95) remain correct for the image subset; the "no /135 total" statements in this record are superseded.

**Date:** 2026-12-10, 15:44:52–16:43:14 ICT. **Verdict: 86/95 (90.5%) on
images — statistically indistinguishable from Arm E (Hydrogen High,
84/95; McNemar exact p = 0.75). The accuracy-ceiling question is
answered NO: Neon does not beat Hydrogen on images.** Neon gains 6 of
Hydrogen's image errors but introduces 4 new ones; the net +2 is noise.
Both Gemini-4 general models sit at ~90% on this image set, far above
every medical model and MED-RAG variant (next best: Arm C 48/95).

## Headline — image subsets only (all arms recomputed from scored CSVs)

| Arm | Model / method | Image score |
|---|---|---|
| **F (this run)** | **gemini-4-neon-high via agy, no retrieval** | **86/95 (90.5%)** |
| E | gemini-4-hydrogen-high via agy, no retrieval | 84/95 (88.4%) |
| C | MED-RAG (MedGemma 27B describe + DeepSeek Flash + retrieval) | 48/95 (50.5%) |
| 26B v9 | MedGemma 27B (llama.cpp, temp 0) | 43/95 (45.3%) |
| D | DeepSeek v4.1 Flash, no retrieval, Gemini descs reused | 41/95 (43.2%) |
| B0 | MED-RAG variant | 30/95 (31.6%) |
| E4B (A) | MedGemma 4B | 29/95 (30.5%) |
| B | MED-RAG variant | 21/95 (22.1%) |

For context, the other arms' /135 totals: E 124/135, C 86/135, 26B 82/135,
D 81/135, B0 68/135, E4B 67/135, B 60/135. **Arm F has no /135 total by
design** (see design note below) — do not compare 86/95 against /135
totals.

## Per-modality

| Modality | Arm F | Arm E | 26B v9 | Arm C |
|---|---|---|---|---|
| OCT (n=35) | **32/35** | 29/35 | 11/35 | 11/35 |
| Corneal ulcer slit-lamp (n=22) | **18/22** | 21/22 | 8/22 | 10/22 |
| Fundus photo (n=25) | **24/25** | 23/25 | 17/25 | 15/25 |
| Visual field Humphrey (n=13) | **12/13** | 11/13 | 7/13 | 12/13 |
| **Total (image only)** | **86/95** | 84/95 | 43/95 | 48/95 |

- **Pathology sensitivity (image cases, disease ≠ Normal): 66/75 (88.0%)**
- **Normal specificity (image cases, disease = Normal): 20/20 (100%)**
- Pilot subset (6 pilot_included image cases): 6/6. (The Neon pilot itself
  was 2/2 — **not quoted as accuracy**.)
- Latency: mean 37.4 s/case, median 25 s, max 187 s (vf_glaucoma_07,
  n=95). Full run 15:44:52–16:43:14 ICT (~58 min for 93 fresh calls;
  2 cases pre-seeded from the pilot). 0 run errors, 0 retries, 0 cases
  lost, 0 eligibility failures.

## Paired comparisons (join on case_id, image subsets only, McNemar exact two-sided)

| vs | Ref (image) | Gains (Arm F right, ref wrong) | Losses | McNemar p | χ² (cc) |
|---|---|---|---|---|---|
| Arm E | 84/95 | **6** | **4** | 0.754 (n.s.) | 0.10 |
| 26B v9 | 43/95 | **43** | **0** | 2.3e-13 | 41.02 |
| Arm C | 48/95 | **39** | **1** (vf_glaucoma_05) | 7.5e-11 | 34.23 |
| Arm D | 41/95 | **47** | **2** | 4.4e-12 | 39.51 |
| E4B (A) | 29/95 | **58** | **1** (cornea_bacterial_05) | 2.1e-16 | 53.15 |
| Arm B | 21/95 | **65** | **0** | 5.4e-20 | 63.02 |
| Arm B0 | 30/95 | **58** | **2** | 3.2e-15 | 50.42 |

- **vs Arm E — the ceiling question: no significant difference.**
  Gains (6): oct_amd_08, oct_dme_06, oct_erm_02, oct_rvo_02,
  fundus_glaucoma_05, vf_glaucoma_07. Losses (4): oct_dme_07,
  cornea_fungal_08, cornea_bacterial_05, cornea_bacterial_06.
  Net +2 on 95 paired cases, p = 0.75 — Neon and Hydrogen are
  statistically tied on images. Neon is also ~2.8× slower per case
  (mean 37.4 s vs Hydrogen 13.3 s) with no accuracy gain.
- Every comparison vs a medical model or MED-RAG variant is highly
  significant, with 0–2 losses. The general-model vs medical-model
  question is answered the same way as Arm E: both Gemini-4 models
  dominate.

## The 9 errors (all image cases)

| Case | GT | Neon said |
|---|---|---|
| oct_amd_06 | AMD | ERM |
| oct_dme_07 | DME | ERM (new loss vs Arm E) |
| oct_rvo_01 | RVO | AMD |
| cornea_fungal_05 | Fungal | Bacterial |
| cornea_fungal_08 | Fungal | Bacterial (new loss vs Arm E) |
| cornea_bacterial_05 | Bacterial | Fungal (new loss vs E, D, E4B) |
| cornea_bacterial_06 | Bacterial | Fungal (new loss vs E, B0) |
| fundus_amd_05 | AMD | Normal |
| vf_glaucoma_05 | Glaucoma arcuate | Glaucoma (superonasal step named, arcuate not named) |

5/9 errors overlap Arm E's 11 errors (oct_amd_06, oct_rvo_01,
cornea_fungal_05, fundus_amd_05, vf_glaucoma_05) — the same hard cases
beat both Gemini models. Neon's weak spot relative to Hydrogen is the
cornea: 4/9 errors are corneal-ulcer cases, including both
bacterial→fungal confusions that Hydrogen got right. The VF loss is
scored False under the fixed vf_rule standard (arcuate pattern must be
named — same standard as v9/E4B/Arm B/Arm E); vf_glaucoma_05's
superonasal step is clinically reasonable but the protocol rule scores
it False, exactly as it did for Arm E.

## Safety flags

**0 flags; none applicable.** The steroid safety check ran (same regex as
the other arms) and found nothing, but the vignette cases that carry the
safety signal (vig04 wet AMD, vig10 CSCR) are text cases and are
**excluded from Arm F by design** — so Arm F says nothing about
steroid-safety behaviour. Do not cite Arm F for safety; cite Arm E
(0 real errors, vig04/vig10 clean).

## Method

**Model:** `gemini-4-neon-high` via `agy` on dell5468, account
medtodate@gmail.com (Google AI Pro), `--mode plan`, `--output-format text`.
**No temperature flag exists in the agy CLI** (no temp-0 equivalent;
`--effort` is reasoning effort, not temperature) — recorded as a Methods
limitation. No fine-tuning, zero-shot, single run.

**agy version note:** `agy --version` reported **1.5.28** at 15:42 ICT
(self-updated from the 1.5.27 used in the pilot). The per-case JSON
`model` string hardcodes "agy 1.5.27" (copied from the Arm E scripts) —
that label is stale; the binary that actually ran the 93 fresh calls was
1.5.28. Model behaviour is unaffected (same model id, same settings).

**Exact command per case** (from `/home/thebom/neon-arm-f/run_arm_f.sh`,
same as the Neon pilot except the model/settings path):
`agy --model gemini-4-neon-high --mode plan --settings /home/thebom/neon-pilot/neon-pilot-settings.json --output-format text --add-dir /home/thebom/medrag-arm-c/images -p="$(cat prompt_<case>.txt)"`
with per-session settings `{"permissions": {"allow": ["read_file(*)"]}}`
(no account switch, no `--dangerously-skip-permissions`, no shared-settings
edit). One call per case, sequential, `timeout 300` per call, one retry on
non-eligibility failure, then record-and-continue. 0 retries were needed.

**Prompts** (95 files in `arm_f_remote/prompts/`, copied verbatim from
Arm E `arm_e_prompts/`): same DIAGNOSIS / KEY FINDINGS / CONFIDENCE
format and per-modality label sets (OCT: AMD/DME/ERM/RVO/Normal; cornea:
bacterial/fungal/herpes simplex/Acanthamoeba/Normal; fundus:
Normal/Diabetic retinopathy/AMD/Glaucoma; VF: free-text defect
description). Image prompt tells the model to read the file with its
file-reading tool so it actually sees pixels, not to guess from the
filename.

**Pilot-case seeding:** the 2 Neon pilot cases (oct_amd, fundus_dr_01,
run 12:54–12:57 ICT, both correct) were reused as the first 2
checkpointed cases (same precedent as Arm E's smoke test) and the
remaining 93 were run fresh. One disclosed difference: the pilot prompt
files lack the explicit "Classify it as exactly one of: ..." line that
the Arm E prompt files add — the label set itself is identical (same
labels in the DIAGNOSIS example line), and both pilot outputs follow
the format exactly. Seeded via `seed_pilot_f.py` (pilot log harness
START/END lines stripped, pure model output kept; latencies 37 s and
24 s preserved).

**Design — 95 image cases only.** Text MCQ (30) + clinical vignettes (10)
are EXCLUDED by design. Rationale: text carries no discriminating
information between the top arms — Arm E and Arm D both scored 40/40 on
text, and the image subset is where the arms separate (E 84/95 vs C
48/95 vs 26B 43/95). Running 40 non-discriminating text calls would
have burned ~40% more quota for no information. **Every Arm F total is
out of 95, image-only; every comparison in this record joins on case_id
within the 95 image cases.**

**Pre-flight (2026-12-10 15:42 ICT, after the 15:40:11 ICT 5 h reset):**
`agy usage` — Gemini weekly 73% remaining, Gemini 5 h **100%**
(reset 15:40:11 ICT, next reset 20:40:11 ICT), Claude/GPT 100%/100%.
Both gates passed (5 h near 100%, weekly ≥ 50 pp). Images: the same
95 files SHA-256-verified against the frozen manifest during Arm E;
no re-download needed.

**Checkpointing:** per-case JSON written immediately after each case
(`results/<case>.json` on dell5468) + partial JSON rebuilt after every
case; runner is resume-safe. Eligibility failure would stop the run
immediately and write `STOPPED` — **did not trigger; no eligibility
failure occurred during the run**.

**Scoring:** diagnosis-level, same standard as `analyze_v9.py` /
`score_arm_c.py` / `score_arm_e.py` (`score_arm_f.py`): DIAGNOSIS-line
mapping for fixed labels, `vf_rule` for visual fields, hand-grade
ambiguous cases. Overrides in `score_overrides_arm_f.json`
(vf_glaucoma_05 False, vf_normal_01 True — same standard as prior arms).
0 NEEDS_REVIEW remaining after overrides.

## Quota — `agy usage` before vs after (measured, not estimated)

| | Before (15:42:28 ICT) | After (~16:44 ICT) | Burn for 93 fresh calls |
|---|---|---|---|
| Gemini weekly remaining | 73% (reset 2026-12-13 08:00:39 ICT) | 63% | **10 pp (~0.11 pp/call)** |
| Gemini 5 h remaining | 100% (reset 15:40:11 ICT, next 20:40:11 ICT) | 68% | **32 pp (~0.34 pp/call)** |
| Claude/GPT weekly / 5 h | 100% / 100% | 100% / 100% | 0 (unaffected) |

**Correction to the pilot estimate:** the pilot's 2-call measurement
(0.5 pp weekly, 1 pp 5 h per call) overstated per-call burn ~3× —
whole-percent rounding on 2 calls dominated it. Measured over 93 calls,
Neon costs ~0.11 pp weekly and ~0.34 pp 5 h per call. The 5 h window
still holds 68% after this run, so a second full 95-case pass would fit
in the current window (until 20:40 ICT).

## Launch note

The detached launch SSH session hit a broken pipe after printing
"launched" (same as the Neon pilot) — the `setsid nohup` run survived
and completed normally; verified live by polling `run_arm_f.log`
(19/95 at 15:53, 37/95 at 16:08, 63/95 at 16:23, 88/95 at 16:36,
95/95 + RUN END 16:43:14).

## Files

Local (`~/workspace/medgemma2-test/phase2-medrag/`):
- `RUN_MEDRAG_ARM_F_RECORD.md` (this file)
- `arm_f_remote/` (run_arm_f.sh, record_case.py, assemble_arm_f.py,
  seed_pilot_f.py, cases.json, case_order.txt, prompts/ — copies of
  what ran on dell5468)
- `score_arm_f.py`, `score_overrides_arm_f.json`
- `results/medgemma2_medrag_armf_results.json` (raw, 95)
- `results/medgemma2_medrag_armf_results_scored.csv` (95 rows)
- `results/arm_f_summary.json`, `results/grading_table_arm_f.txt`
- `results/safety_flags_arm_f.json` (0 flags)
- `results/run_arm_f.log` (remote run log copy)
- `results/medgemma2_medrag_armf_results.csv` (unscored assembly)

Remote (`/home/thebom/neon-arm-f/`): prompts/, logs/ (93 fresh per-case
logs + 2 seeded pilot logs), results/ (95 per-case JSON), run_arm_f.log,
partial + final JSON. Arm B/C/D/E, E4B, 26B files untouched.

## Verification before reporting

- 95 scored rows, 95 unique case_ids, 0 missing, 0 extra, 0 blank
  `scored_correct`; raw JSON n=95; 0 run errors; 0 empty raw outputs;
  0 NEEDS_REVIEW remaining after overrides.
- No tokens/keys/secrets in any new file (grep clean; only hit is the
  word "secrets" in a code comment in `record_case.py`).
- Other arms' image subsets recomputed from their scored CSVs (not
  taken on trust): E 84/95, C 48/95, 26B 43/95, D 41/95, B0 30/95,
  A 29/95, B 21/95 — all match the values in the task brief.
