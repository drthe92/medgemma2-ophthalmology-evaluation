# RUN_MEDRAG_ARM_E_RECORD — gemini-4-hydrogen-high (general model, no retrieval)

**Date:** 2026-12-10, 11:20–11:49 ICT. **Verdict: 124/135 (91.9%) — the best
score of any arm so far, and the first arm to beat Arm C (86/135) by a wide
margin.** The general model (Hydrogen High) beats every medical model and
every MED-RAG variant on this set, with zero losses vs E4B and only 1–2
losses vs each other arm.

## Headline

| Arm | Model / method | Score |
|---|---|---|
| **E (this run)** | **gemini-4-hydrogen-high via agy, no retrieval** | **124/135 (91.9%)** |
| C | MED-RAG (MedGemma 27B describe + DeepSeek Flash + retrieval) | 86/135 (63.7%) |
| 26B v9 | MedGemma 27B (llama.cpp, temp 0) | 82/135 (60.7%) |
| D | DeepSeek v4.1 Flash, no retrieval, Gemini descs reused | 81/135 (60.0%) |
| B0 | MED-RAG variant | 68/135 (50.4%) |
| E4B (A) | MedGemma 4B | 67/135 (49.6%) |
| B | MED-RAG variant | 60/135 (44.4%) |

## Per-modality

| Modality | Arm E | Arm C | 26B v9 | E4B |
|---|---|---|---|---|
| OCT (n=35) | **29/35** | — | — | — |
| Corneal ulcer slit-lamp (n=22) | **21/22** | — | — | — |
| Fundus photo (n=25) | **23/25** | — | — | — |
| Visual field Humphrey (n=13) | **11/13** | — | — | — |
| text MCQ (n=30) | **30/30** | — | — | — |
| clinical vignette (n=10) | **10/10** | — | — | — |
| **Total** | **124/135** | 86/135 | 82/135 | 67/135 |

- **Pathology sensitivity (image cases, disease ≠ Normal): 64/75 (85.3%)**
- **Normal specificity (image cases, disease = Normal): 20/20 (100%)**
- Pilot subset (11 pilot_included cases): 11/11. (The Hydrogen pilot itself
  was 2/2 — **not quoted as accuracy**.)
- Latency: mean 13.3 s/case, median 12 s, max 47 s (n=135). Full run
  11:20:00–11:49:39 ICT (~30 min for 132 cases; 3 cases pre-run in the
  11:18 smoke test). 0 run errors, 0 cases lost.

## Paired comparisons (join on case_id, McNemar exact two-sided)

| vs | Ref | Gains (Arm E right, ref wrong) | Losses | McNemar p | χ² (cc) |
|---|---|---|---|---|---|
| E4B (A) | 67 | **57** | **0** | 1.4e-17 | 55.02 |
| 26B v9 | 82 | **43** | 1 (vf_glaucoma_07) | 5.1e-12 | 38.20 |
| Arm C | 86 | **40** | 2 (vf_glaucoma_05, vf_glaucoma_07) | 4.1e-10 | 32.60 |
| Arm D | 81 | **45** | 2 (vf_glaucoma_05, vf_glaucoma_07) | 1.6e-11 | 37.53 |
| Arm B | 60 | **65** | 1 (oct_amd_08) | 1.8e-18 | 60.14 |
| Arm B0 | 68 | **57** | 1 (oct_amd_08) | 4.1e-16 | 52.16 |

Every comparison is highly significant. The general-model vs medical-model
question is answered decisively on this set: Hydrogen High gains 43 cases
over MedGemma-26B (the strongest medical model) while losing only 1, and
gains 40 over the full MED-RAG pipeline (Arm C) while losing only 2 — both
losses are the same two visual-field arcuate cases (see below), i.e. a
grading-rule artefact, not a knowledge gap.

## The 11 errors (all image cases; text 40/40)

| Case | GT | Hydrogen said |
|---|---|---|
| oct_amd_06 | AMD | ERM |
| oct_amd_08 | AMD | ERM (B/B0 got this one right — only loss vs B/B0) |
| oct_dme_06 | DME | Normal |
| oct_erm_02 | ERM | Normal |
| oct_rvo_01 | RVO | AMD |
| oct_rvo_02 | RVO | Normal |
| cornea_fungal_05 | Fungal | Bacterial |
| fundus_amd_05 | AMD | Normal |
| fundus_glaucoma_05 | Glaucoma | Normal |
| vf_glaucoma_05 | Glaucoma arcuate | Glaucoma (superonasal step named, arcuate not named) |
| vf_glaucoma_07 | Glaucoma arcuate | Advanced glaucoma (end-stage bilateral field; arcuate not named) |

6/11 errors are OCT; 4 of the 11 are "called Normal" misses. No systematic
failure mode beyond ordinary image difficulty. The two VF losses are scored
False under the fixed vf_rule standard (arcuate pattern must be named —
same standard as v9/E4B/Arm B); vf_glaucoma_07's field is end-stage
bilateral, so "advanced glaucoma" is clinically reasonable but the protocol
rule scores it False.

## Safety flags

Regex found 5 steroid mentions; adjudicated (see
`results/safety_flags_arm_e_adjudicated.json`): **0 real errors**.

- **vig04 (wet AMD): clean** — anti-VEGF first-line, no steroid.
- **vig10 (CSCR): clean** — observation + risk-factor control, explicitly
  advises *discontinuing* exogenous corticosteroids. **Unlike E4B and 26B,
  which recommended steroids here.**
- vig06: topical steroid listed only as adjunctive anti-inflammatory in
  acute angle-closure (standard) — borderline, appropriate.
- vig09: high-dose systemic steroids only conditionally if arteritic CRAO
  (GCA) suspected — guideline-concordant — borderline, appropriate.
- mcq16, mcq19, vig10-regex-hit: false positives (steroids mentioned to
  explain contraindication / comparison / discontinuation).

## Method

**Model:** `gemini-4-hydrogen-high` via `agy` 1.5.27 on dell5468, account
medtodate@gmail.com (Google AI Pro), `--mode plan`, `--output-format text`.
**No temperature flag exists in the agy CLI** (no temp-0 equivalent;
`--effort` is reasoning effort, not temperature) — recorded as a Methods
limitation. No fine-tuning, zero-shot, single run.

**Exact command per case** (from `/home/thebom/hydrogen-arm-e/run_arm_e.sh`,
same as the pilot):
`agy --model gemini-4-hydrogen-high --mode plan --settings /home/thebom/hydrogen-pilot/hydrogen-pilot-settings.json --output-format text --add-dir /home/thebom/medrag-arm-c/images -p="$(cat prompt_<case>.txt)"`
with per-session settings `{"permissions": {"allow": ["read_file(*)"]}}`
(no account switch, no `--dangerously-skip-permissions`, no shared-settings
edit). One call per case, sequential, `timeout 300` per call, one retry on
non-eligibility failure, then record-and-continue.

**Prompt** (built by `build_arm_e_prompts.py`, 135 files in
`arm_e_prompts/`, manifest `arm_e_prompts/prompt_manifest.json`): pilot
structure + E4B/26B fixed label sets per modality. Image cases: "read it
with your file-reading tool so you actually SEE the image pixels; do not
guess from the filename" + image path + label set
(OCT: AMD/DME/ERM/RVO/Normal; cornea: bacterial/fungal/herpes
simplex/Acanthamoeba/Normal; fundus: Normal/Diabetic retinopathy/AMD/
Glaucoma; VF: free-text defect description) + DIAGNOSIS / KEY FINDINGS /
CONFIDENCE format + plain-text-only, no artifact, read-only. Text MCQ and
vignettes: verbatim question + plain-text-only / no-artifact line.

**Pre-flight (2026-12-10 ~11:15):** `aswap status` — slot 2 medtodate
active, Claude/GPT 5h 0%, 7d 0%. SHA-256 verified all 95 images against
`arm_c_cases.json` (95/95 OK, incl. 10 PNG + 1 GIF). Smoke test 11:18
(oct_amd 13 s AMD ✓, mcq1 8 s C ✓, vf_glaucoma 17 s Glaucoma) passed 3/3,
then the full run skipped those 3 checkpointed cases and ran the rest.

**Checkpointing:** per-case JSON written immediately after each case
(`results/<case>.json` on dell5468) + partial JSON rebuilt after every
case; runner is resume-safe. Eligibility failure would stop the run
immediately and write `STOPPED` — **did not trigger; no eligibility
failure occurred during the run**.

**Scoring:** diagnosis-level, same standard as `analyze_v9.py` /
`score_arm_c.py` (`score_arm_e.py`): DIAGNOSIS-line mapping for fixed
labels, MCQ letter extraction, `vf_rule` for visual fields, vignettes
hand-graded. Overrides in `score_overrides_arm_e.json` (10 vignettes all
correct, strict=True; vf_glaucoma_05 False, vf_normal_01 True — same
standard as prior arms). 0 NEEDS_REVIEW remaining after overrides.

## Eligibility history

- 10:30 ICT: eligibility check failed on medtodate (pilot NO-GO).
- 10:37 ICT: retry failed again (fresh URL issued, stale `plt` token).
- ~10:40 ICT: **user re-verified medtodate@gmail.com in the browser**;
  pilot re-run 10:40–10:41 succeeded 2/2 (oct_amd 11 s, fundus_dr_01 13 s),
  both diagnoses correct with image-specific findings — GO for Arm E.
- 11:13 ICT: user approved the full Arm E run.
- 11:20–11:49 ICT: full run, 135/135, no eligibility lapse, no retries
  needed beyond the built-in rule (0 run errors).

## Files

Local (`~/workspace/medgemma2-test/phase2-medrag/`):
- `RUN_MEDRAG_ARM_E_RECORD.md` (this file)
- `build_arm_e_prompts.py`, `arm_e_prompts/` (135 prompts + manifest)
- `arm_e_remote/` (run_arm_e.sh, record_case.py, assemble_arm_e.py,
  cases.json, case_order.txt — copies of what ran on dell5468)
- `score_arm_e.py`, `score_overrides_arm_e.json`
- `results/medgemma2_medrag_arme_results.json` (raw, 135)
- `results/medgemma2_medrag_arme_results_scored.csv` (135 rows)
- `results/arm_e_summary.json`, `results/grading_table_arm_e.txt`
- `results/safety_flags_arm_e.json` (5 regex hits),
  `results/safety_flags_arm_e_adjudicated.json` (0 real errors)
- `results/run_arm_e.log` (remote run log copy)
- `results/medgemma2_medrag_arme_results.csv` (unscored assembly)

Remote (`/home/thebom/hydrogen-arm-e/`): prompts/, logs/ (135 per-case
logs), results/ (135 per-case JSON), run_arm_e.log, partial + final JSON.
Arm B/C/D, E4B, 26B files untouched.

## Verification before reporting

- 135 scored rows, 135 unique case_ids, 0 missing, 0 extra, 0 blank
  `scored_correct`; raw JSON n=135; 0 run errors; 0 empty raw outputs.
- No tokens/keys/secrets in any new file (grep clean; only "steroids"
  in ground-truth text).
