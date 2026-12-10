# Hydrogen Pilot — GO for Arm E (verification fixed the account, both pilot cases correct)

**Update 2026-12-10 10:40 ICT: GO.** User verified medtodate@gmail.com in the browser (~10:40), eligibility restored, both pilot cases ran and both diagnoses are CORRECT. The image-attachment method works: agy headless `-p` + `read_file` lets Hydrogen see the image pixels.

## Post-verification retry — 10:40 ICT, both cases SUCCEEDED

- **oct_amd** (ground truth AMD), 10:40:07–10:40:18, exit 0, **latency 11 s**:
  > DIAGNOSIS: AMD
  > KEY FINDINGS: The macular OCT B-scan demonstrates multiple small, undulating elevations of the retinal pigment epithelium (drusen) in the central and parafoveal macula with mild irregularity of the overlying outer retinal bands. The foveal contour is preserved without prominent intraretinal cystoid fluid or an epiretinal membrane.
  > CONFIDENCE: high
  Judgement: **correct diagnosis; findings are specific to the image** (drusen, RPE elevations, central/parafoveal macula, no fluid, no ERM) — the model genuinely saw the OCT, not a generic answer. Format DIAGNOSIS / KEY FINDINGS / CONFIDENCE followed exactly.
- **fundus_dr_01** (ground truth diabetic retinopathy), 10:40:29–10:40:42, exit 0, **latency 13 s**:
  > DIAGNOSIS: Diabetic retinopathy
  > KEY FINDINGS: Scattered microaneurysms and small dot-and-blot intraretinal hemorrhages are visible throughout the posterior pole, particularly superior and temporal to the macula along the vascular arcades. The partially visible optic disc at the left margin shows no overt neovascularization or severe cupping, consistent with non-proliferative diabetic retinopathy.
  > CONFIDENCE: medium
  Judgement: **correct diagnosis; findings are specific to the image** (microaneurysms, dot-and-blot haemorrhages, vascular arcades, optic disc at the left margin) — the model genuinely saw the fundus photo. Format followed exactly.

**Exact working command** (from `/home/thebom/hydrogen-pilot/run_pilot.sh`, run from that dir):
`agy --model gemini-4-hydrogen-high --mode plan --settings /home/thebom/hydrogen-pilot/hydrogen-pilot-settings.json --output-format text --add-dir /home/thebom/medrag-arm-c/images -p="$(cat prompt_<case>.txt)"`
with per-session settings `{"permissions": {"allow": ["read_file(*)"]}}`. No account switch, no `--dangerously-skip-permissions`, no shared-settings edit.

**Full-run estimate (Arm E, 135 cases):** mean pilot latency 12 s/case → ~27 min of model time; agy startup/overhead adds a few seconds per call, so plan **~35–45 min total** for 135 sequential calls. Quota: Pro account medtodate, 5h/7d quotas were 0% used at 10:30 — a 135-call run is small against that, but quota is per-model and was not re-checked after verification; check `aswap status` before the full run. Eligibility may lapse again mid-run — if a call fails with the eligibility error, stop and re-verify in the browser rather than retrying blindly.

**Caveats for Methods (if Arm E proceeds):** agy CLI has **no temperature flag** (no temp-0 equivalent; `--effort` is reasoning effort, not temperature) — record as a limitation. Text cases (MCQ/vignettes, 40) need no image; image cases (95) use the same `read_file` prompt path as the pilot. **Pilot is 2/2 — do NOT quote as accuracy.**

**Files:** success logs saved locally as `hydrogen_pilot/oct_amd_success.log` and `hydrogen_pilot/fundus_dr_01_success.log` (remote `/home/thebom/hydrogen-pilot/oct_amd.log`, `fundus_dr_01.log`).

---

# Hydrogen Pilot — NO-GO (account eligibility, not a model/image failure)

**Date:** 2026-12-10 10:30 ICT. **Model:** `gemini-4-hydrogen-high`, account medtodate@gmail.com (Pro), via `agy` 1.5.27 on dell5468.
**Cases attempted:** oct_amd only (fundus_dr_01 NOT attempted — would fail identically, see below).
**Verdict: NO-GO for a full 135-case Arm E until the user re-verifies the account in a browser.**

## Retry 10:37 ICT — still NO-GO, eligibility error again (fresh URL below)

User clicked the 10:30 verification link and got Google 400 "malformed request" — that link's `plt` token was single-use/short-lived and is now stale. Do NOT reuse it.

Retry run `oct_amd` only, 10:37:35 ICT, same script/settings/prompt/model, detached: exit 1 after **4 s**, same error:
`error: Eligibility check failed: Your current account is not eligible for Antigravity. Verify your account to continue.`
Full log saved locally as `hydrogen_pilot/oct_amd_retry.log` (remote `/home/thebom/hydrogen-pilot/oct_amd.log`, overwritten by the retry).

**Fresh verification URL (issued 10:37:35, new `plt` token — use this one, not the 10:30 one):**
`https://accounts.google.com/v3/signin/continue?plt=<expired-single-use-token-REDACTED>&continue=https://developers.google.com/gemini-code-assist/auth/auth_success_gemini&sarp=1&scc=1&flowName=GlifWebSignIn&authuser`

**How to use it (important):** click it **within minutes** — the `plt` token is short-lived. Browser must be signed in as **medtodate@gmail.com** (or a fresh incognito window signed in as medtodate). Copy the URL **whole** — do not let it wrap/truncate; the trailing `&authuser` with no value is part of Google's URL as printed, do not "fix" it. Note: `agy models` worked again at 10:37, but that command does NOT do the eligibility check — only a real model run does, and the retry run just failed it again. `fundus_dr_01` was NOT attempted (would fail identically). Image-attachment method still untested; no GO/NO-GO for Arm E yet.

## What happened

1. `agy models` listed Hydrogen fine (10:26, parent check): `gemini-4-hydrogen-high/medium/low/xhigh` all present.
2. Pilot run `oct_amd`, detached, exact command (from `/home/thebom/hydrogen-pilot/run_pilot.sh`):
   `agy --model gemini-4-hydrogen-high --mode plan --settings /home/thebom/hydrogen-pilot/hydrogen-pilot-settings.json --output-format text --add-dir /home/thebom/medrag-arm-c/images -p="<prompt>"`
   with per-session settings `{"permissions": {"allow": ["read_file(*)"]}}` and prompt instructing read_file on the image + DIAGNOSIS / KEY FINDINGS / CONFIDENCE, plain text, no artifact.
3. Result after 5 s, exit 1, log `/home/thebom/hydrogen-pilot/oct_amd.log`:
   `error: Eligibility check failed: Your current account is not eligible for Antigravity. Verify your account to continue.`
   `Alternatively, try signing in with another personal Google account.`
   (Full browser verification URL is in that log file.)
4. `agy usage` fails with the identical error — proves the failure is **account-wide, not model-specific and not image-method-specific**. No retry with another model (e.g. Neon) was attempted: it would fail the same way, and the usage check already establishes that.

## Diagnostics (10:30 ICT, dell5468)

- Token file `~/.gemini/antigravity-cli/antigravity-oauth-token` exists, 585 bytes, mtime 2026-12-10 10:26 (medtodate).
- `aswap status`: slot 2 medtodate@gmail.com **active**, quotas full (Claude/GPT 5h 0%, 7d 0%).
- Images verified before the run: SHA-256 of `/home/thebom/medrag-arm-c/images/oct_amd.jpg` = `d7a9dd2b…` and `fundus_dr_01.jpg` = `75c839c9…`, both match the frozen manifest exactly — no download was needed.
- agy image-attachment method was **never tested**: the run died at the eligibility check before any image handling. Whether `read_file` on an image works in headless `-p` mode remains unknown.

## What is needed to fix it

- **User action (only fix):** verify the medtodate@gmail.com account in a browser via the URL in `/home/thebom/hydrogen-pilot/oct_amd.log` (Google sign-in → Gemini Code Assist auth success page). This is a Google-side re-verification requirement, not something fixable from the VM.
- **Do NOT do:** switch to another Google account (bsthe92@gmail.com was removed from aswap 29/11/2026 at the user's request — do not re-add or switch to it), `--dangerously-skip-permissions`, or editing the shared settings.json.

## If eligibility is restored

Re-run the pilot with the files already in place:
- Local (Muse VM): `~/workspace/medgemma2-test/phase2-medrag/hydrogen_pilot/` — `prompt_oct_amd.txt`, `prompt_fundus_dr_01.txt`, `hydrogen-pilot-settings.json`, `run_pilot.sh`
- Remote (dell5468): `/home/thebom/hydrogen-pilot/` — same files; logs `oct_amd.log`, `fundus_dr_01.log`
- Command: `cd /home/thebom/hydrogen-pilot && setsid nohup ./run_pilot.sh oct_amd > /dev/null 2>&1 < /dev/null & disown`, poll the log; then `./run_pilot.sh fundus_dr_01`.
- Caveats for the full run (still open): agy CLI has no temperature flag (no temp-0 equivalent; `--effort` is reasoning effort, not temperature) — record as a Methods limitation if Arm E proceeds. Per-case latency unknown (pilot never got a model response); estimate only after the pilot succeeds.

## Files

- This record: `~/workspace/medgemma2-test/phase2-medrag/HYDROGEN_PILOT.md`
- Pilot scripts/prompts: `~/workspace/medgemma2-test/phase2-medrag/hydrogen_pilot/`
- Remote logs: `/home/thebom/hydrogen-pilot/oct_amd.log` (eligibility error, exit 1, 5 s — overwritten by the 10:37 retry, exit 1, 4 s; local copy `hydrogen_pilot/oct_amd_retry.log`)
