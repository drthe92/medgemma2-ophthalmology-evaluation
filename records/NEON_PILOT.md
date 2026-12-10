# Neon Pilot — 2/2 correct, Neon sees the images, but quota does NOT fit a full 135-case run in one window

**Date:** 2026-12-10 12:54–12:57 ICT. **Model:** `gemini-4-neon-high`, account medtodate@gmail.com (Pro), via `agy` 1.5.27 on dell5468.
**Cases:** oct_amd (ground truth AMD), fundus_dr_01 (ground truth diabetic retinopathy).
**Verdict: GO on correctness — CONDITIONAL / NO-GO on quota for a full 135-case Arm F in a single window.** Neon answers correctly and genuinely sees the images, but 2 calls burned 1 pp weekly + 2 pp of the 5 h quota; a 135-case run needs ~67.5 pp weekly (73 pp left — barely fits, within rounding error) and ~135 pp of 5 h quota (85 pp left — does NOT fit). A full run would have to be split across the 15:40 ICT 5 h reset today, and even then would span two 5 h windows. Do NOT start Arm F until the user decides on the split-run / timing.

## Quota — `agy usage` before vs after (measured, not estimated)

| | Before (12:54:27 ICT) | After (12:57:02 ICT) | Burn for 2 calls |
|---|---|---|---|
| Gemini weekly remaining | 74% (reset 2026-12-13 01:00:39Z = 08:00:39 ICT) | 73% | **1 pp** |
| Gemini 5 h remaining | 87% (reset 2026-12-10 08:40:11Z = 15:40:11 ICT today) | 85% | **2 pp** |
| Claude/GPT weekly / 5 h | 100% / 100% | 100% / 100% | 0 (unaffected) |

**Per-case burn (point estimate):** 0.5 pp weekly, 1 pp 5 h.
**135-case extrapolation:** ~67.5 pp weekly, ~135 pp 5 h.

**Does a full run fit?**
- **Weekly: marginally, and not certainly.** 67.5 pp needed vs 73 pp remaining → leaves ~5.5 pp headroom. But `agy usage` reports whole percentages, so the true 2-call burn is 0.5–1.5 pp weekly (per-case 0.25–0.75 pp), giving a 135-case range of **34–101 pp** — the upper end exceeds the 73 pp remaining. Cannot certify it fits.
- **5 h window: NO.** 135 pp needed vs 85 pp remaining in the current window (resets 15:40 ICT today). Even the optimistic rounding bound (~101 pp) exceeds 85 pp. At 1 pp/case, at most **~85 cases** fit before the 15:40 reset (range 68–113). After the reset the 5 h budget refills to 100 pp, still short of the ~135 pp a full run needs — so a full Arm F would span **two 5 h windows** regardless of start time (e.g. start ~15:40, ~85 cases, pause, resume after the next 5 h reset ~20:40 ICT), and would consume nearly the entire weekly budget before its 13/12 reset.
- **No Hydrogen-vs-Neon burn comparison is possible from recorded data:** the Arm E Hydrogen run's Gemini quota was never measured with `agy usage` (the "0% used at 10:30" note in HYDROGEN_PILOT.md was the aswap Claude/GPT quota, not Gemini), so do not quote a per-call Hydrogen figure.

## Results — both correct, format exact, findings image-specific

- **oct_amd** (ground truth AMD), 12:54:57–12:55:34, exit 0, **latency 37 s**:
  > DIAGNOSIS: AMD
  > KEY FINDINGS: Multiple dome-shaped subfoveal and parafoveal elevations of the retinal pigment epithelium (drusen) with moderately reflective sub-RPE material and irregularity of the overlying ellipsoid zone are visible. The foveal contour is preserved without obvious intraretinal cysts, large subretinal fluid pockets, or an epiretinal membrane.
  > CONFIDENCE: high
  Judgement: **correct diagnosis; findings are specific to the image** (dome-shaped subfoveal/parafoveal drusen, sub-RPE material, ellipsoid-zone irregularity, no cysts/fluid/ERM) — Neon genuinely saw the OCT, not a generic answer. Format DIAGNOSIS / KEY FINDINGS / CONFIDENCE followed exactly.
- **fundus_dr_01** (ground truth diabetic retinopathy), 12:56:03–12:56:27, exit 0, **latency 24 s**:
  > DIAGNOSIS: Diabetic retinopathy
  > KEY FINDINGS: Multiple scattered microaneurysms and small dot-and-blot intraretinal hemorrhages are visible across the posterior pole, most prominently along the superotemporal vascular arcade and in the perifoveal region. No prominent hard exudates, drusen, or neovascularization are evident, and the partially visible optic disc shows no overt neovascularization.
  > CONFIDENCE: medium
  Judgement: **correct diagnosis; findings are specific to the image** (microaneurysms, dot-and-blot haemorrhages, superotemporal arcade, perifoveal region, optic disc) — Neon genuinely saw the fundus photo. Format followed exactly.

**Pilot is 2/2 — do NOT quote as accuracy.**

## Latency / full-run time estimate

Mean pilot latency **30.5 s/case** (37 s + 24 s) vs Hydrogen pilot mean 12 s/case — Neon is ~2.5× slower. 135 cases → ~69 min of model time; with agy startup/overhead, plan **~75–90 min total** for 135 sequential calls (plus the enforced pause at the 5 h reset if split).

## Exact working command

(from `/home/thebom/neon-pilot/run_pilot.sh`, run from that dir):
`agy --model gemini-4-neon-high --mode plan --settings /home/thebom/neon-pilot/neon-pilot-settings.json --output-format text --add-dir /home/thebom/medrag-arm-c/images -p="$(cat prompt_<case>.txt)"`
with per-session settings `{"permissions": {"allow": ["read_file(*)"]}}`. No account switch, no `--dangerously-skip-permissions`, no shared-settings edit. Same DIAGNOSIS / KEY FINDINGS / CONFIDENCE prompt as the Hydrogen pilot. Runs launched detached (`setsid nohup ./run_pilot.sh <case> … & disown`) because SSH flaps; one launch hit a broken pipe after printing "launched" but the detached run still completed.

## Pre-run checks

- Images SHA-256 verified before the run: `oct_amd.jpg` = `d7a9dd2b…`, `fundus_dr_01.jpg` = `75c839c9…`, both match the frozen manifest exactly.
- No eligibility error on either call — the ~10:40 browser re-verification still holds. No new verification URL was issued (none needed). bsthe92 stays removed; no account switch.
- agy CLI has **no temperature flag** (no temp-0 equivalent; `--effort` is reasoning effort, not temperature) — record as a Methods limitation if Arm F proceeds.

## Files

- This record: `~/workspace/medgemma2-test/phase2-medrag/NEON_PILOT.md`
- Pilot scripts/prompts/logs (local): `~/workspace/medgemma2-test/phase2-medrag/neon_pilot/` — `run_pilot.sh`, `neon-pilot-settings.json`, `prompt_oct_amd.txt`, `prompt_fundus_dr_01.txt`, `oct_amd.log`, `fundus_dr_01.log`
- Remote: `/home/thebom/neon-pilot/` — same files; logs `oct_amd.log`, `fundus_dr_01.log`
