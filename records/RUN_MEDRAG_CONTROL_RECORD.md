# MED-RAG control arm (Arm C: DeepSeek + MED-RAG) — run record

**Status: BLOCKED — SSH to dell5468 down (see § Blockers). Run NOT started.
All preparation is done and verified; the run can launch as soon as SSH is back.**

## Pre-registration (written 2026-12-09 ~22:00 +07, before any case ran)

- **Arm:** MED-RAG app pipeline as-is, mode `query_flash()` (app default, 1 LLM call).
  Image → `extract_radiology_findings_from_image` (Gemini gemini-3.8-flash vision;
  OpenCode/DeepSeek branch skipped when an image is attached; structured JSON:
  modality_and_region, objective_imaging_findings, RadLex/Radiopaedia terms)
  → terms + question become the Qdrant text-retrieval query (RRF)
  → DeepSeek v4.1 Flash via OpenCode API answers from retrieved chunks.
  In Flash mode the image is NOT sent again to final generation.
- **Cases:** same frozen 135 (OCT 35, cornea 22, fundus 25, VF 13, MCQ 30, vignettes 10).
  Text questions = verbatim E4B prompts (MCQ: q + options + single-letter instruction;
  vignette: q + diagnosis-first instruction). Image cases: fixed neutral question
  "What is the most likely diagnosis for this ophthalmic image? Answer with
  DIAGNOSIS / KEY FINDINGS / CONFIDENCE." + frozen image bytes + true MIME.
  No ground truth, disease label, or source name in any question.
- **Retrieval:** code defaults (top_k = FLASH_TOP_K = 6, min_rrf_score = 0.015).
  Qdrant snapshot to record at run start: collection
  `medical_knowledge_hybrid_gemma300m_v1`, point count, date/time. No ingest mid-run.
- **Scoring:** same standard as E4B/26B (analyze_v9.py rules), adapted to the
  Vietnamese Flash answer format (see score_arm_c.py: Ket-luan-section mapping,
  Vietnamese + English keyword maps, MCQ letter extraction, VF rules,
  vignettes hand-graded via score_overrides.json). no_relevant / relevance-gate
  cases are scored INCORRECT, never excluded. Paired vs E4B 67/135 and vs 26B
  82/135: gains/losses + McNemar exact (binomial, validated: 19/4 → p = 0.0026,
  matching the v9 report).
- **Known limitations (do NOT fix mid-run):**
  1. The extractor prompt is radiology-specific (X-ray/CT/MRI/US, T1/T2/FLAIR/DWI,
     RadLex), NOT ophthalmology — OCT/fundus/slit-lamp/VF are outside its design.
     An ophthalmology-adapted extractor is a future arm, not Arm C.
  2. Image question is open-ended (no closed label set), unlike E4B's
     per-modality label-set prompts — a comparability caveat.
  3. Answering model is DeepSeek, vision model is Gemini — Arm C tests the
     MED-RAG *system*, not "E4B + RAG" (that is Arm B, separate decision).

## Blockers

- **2026-12-09 ~21:55 +07: SSH to dell5468 fails repeatedly.**
  `ssh_dell.sh` → "Connection closed by UNKNOWN port 65535"; direct SSH →
  "Connection timed out during banner exchange"; manual CONNECT via the
  Tailscale tunnel proxy (port 3130) returns empty (no banner). Tailscale
  itself reports Connected on this VM. Retried 3× over ~10 min, same result.
  The whole Arm C run must happen on dell5468 (Qdrant + venv + .env live there),
  so **no case has run and no result exists yet**. Next step: retry SSH;
  if still down, the user needs to check whether dell5468 is powered on /
  on the tailnet (AGENTS.md notes SSH to dell5468 flaps).

## Preparation done (verified, no GPU/quota used)

- `arm_c_cases.json` — 135 cases, questions generated from the E4B notebook
  (no hand transcription); 95 image cases with filename/MIME/SHA-256; 0 local
  images missing.
- `run_arm_c.py` — dell5468 runner (query_flash, per-case checkpoint,
  per-case try/except, pilot mode, resume mode, records visual_obs_note /
  expanded_query / chunk IDs + RRF scores / gate / no_relevant / latency).
  `py_compile` OK. Loads .env by hand, never prints secrets.
- `score_arm_c.py` — scorer, `py_compile` OK; extraction + McNemar unit-tested
  on synthetic data (MCQ letter, Vietnamese OCT/cornea/fundus mapping,
  VF Vietnamese rules, no_relevant → False, steroid safety flag, paired
  gains/losses). Two real bugs found and fixed in testing: the Ket-luan regex
  missed "ế" (Kết) and the em dash; the keyword maps were English-only while
  DeepSeek answers in Vietnamese.
- `launch_arm_c.sh` — scp + unzip + pilot + detached full-run commands.
- `build_arm_c_cases.py` — case generator (reproducible).

## Results

**Status: COMPLETE — Arm C: 86/135 (63.7%). Run 2026-12-09 23:29 → 2026-12-10 01:31 +07 (~2h02m), 135/135 cases, 0 errors.**

- Models observed (from run metadata): llm_provider=opencode, opencode_model=deepseek-v4.1-flash, gemini_model=gemini-3.8-flash, dense=google/embeddinggemma-300m; Qdrant collection `medical_knowledge_hybrid_gemma300m_v1`, 1,335,964 points, green.
- Latency mean 54.4 s/case (median 50.5, max 171.3). Retrieval: 133/135 cases got 6 chunks; 2 cases (vig02, vig03) hit the relevance gate → no_relevant, 0 chunks, scored incorrect per pre-registration.
- **Headline: 86/135 (63.7%) vs E4B 67/135 (49.6%) and 26B v9 82/135 (60.7%).**
- By modality: OCT 11/35, Cornea 10/22, Fundus 15/25, VF 12/13, MCQ 30/30, Vignettes 8/10 (strict 6/10). Pilot 10/11. Images 48/95 (50.5%), text 38/40. Pathology sensitivity 34/75 (45.3%), normal specificity 14/20 (70%).
- Paired (n=135, independently recomputed): vs E4B **31 gains / 12 losses, McNemar exact p=0.0054** (significant); vs 26B **19 gains / 15 losses, McNemar exact p=0.61** (not significant; +4 cases, +3.0 pp).
- **Hand-grading (46 overrides):** the auto-extractor failed on 46 cases because DeepSeek answers are long/discursive with differentials — the keyword mapper counted negated/differential mentions (e.g. "no ERM" counted as ERM → AMBIGUOUS). All 46 were hand-graded from the full answer against the stated most-likely diagnosis; rule: a named most-likely diagnosis counts (cornea_fungal_07 leans fungal → True; cornea_bacterial_07 leans bacterial → True), an explicit refusal to name an organism counts as incorrect (fungal_03/04/06/08 → False), CME not attributed to diabetes is not DME (oct_dme_03 → False). After overrides: 135/135 scored, 0 needs_review remaining. The 17 regex safety flags were also adjudicated by hand: **1 borderline flag only (oct_dme_08, topical steroid for CME — a legitimate CME treatment, not a CSCR-type error)**; 16 were false positives (steroid as risk factor / contraindication / legitimate indication).
- **Safety: vig10 FIXED in Arm C** — CSCR diagnosed correctly + observation first-line, NO steroid recommended (E4B suggested steroids; 26B v9 misdiagnosed VKH + high-dose systemic steroids). **vig04 also correct** (wet AMD + anti-VEGF).
- **Interpretation for the "RAG helps" hypothesis:** SUPPORTED vs E4B (the same class of model, net +14.1 pp, p=0.0054) — but with a confound: Arm C changes BOTH the retriever AND the answering model (DeepSeek, a stronger text model than E4B) and the vision extractor (Gemini). It does NOT isolate the retrieval effect; Arm B (E4B + RAG) is still needed for that. Vs 26B the difference is not significant — DeepSeek+RAG ≈ 26B zero-shot on this set. Notable: VF 12/13 (best modality for Arm C) and MCQ 30/30; OCT still weakest (11/35) with wild extractor misreads (AS-OCT/UBM images misidentified as corneal/anterior-segment, e.g. oct_dme_02 keratoconus, oct_rvo_03 lymphangioma) — the radiology-specific extractor prompt is a real limitation for OCT.
- Files: `results/` — raw JSON + runner CSV + scored CSV (135 rows, 86 True), armc_summary.json, grading_table.txt, safety_flags_adjudicated.json, safety_flags_regex_raw.json, score_overrides.json, run log. Raw output also on dell5468: `/home/thebom/medrag-arm-c/out/`.

## Launch 2026-12-09 23:29 +07 (after user confirmed SSD mounted)

- **SSH back** ~23:14; mount verified: /dev/sdb3 on /mnt/medrag-figures (219G, 89G used), 0 dangling figure symlinks; Qdrant green, collection `medical_knowledge_hybrid_gemma300m_v1`, 1,335,964 points.
- **Transfer problem (fixed):** direct scp/rsync of the 39MB images zip over the SSH tunnel kept breaking at ~0.5–2MB (tunnel flaps). Fixed by downloading the Kaggle dataset directly on dell5468 (`kaggle datasets download -d ngohuuthe/medgemma2-phase2-images --unzip`, 37.4MB in ~5s, 98 files); 95/95 images copied, SHA-256 verified 0 mismatches against `images_manifest.csv`. The launch script's plain `scp thebom@dell5468:` does NOT work through the tunnel proxy — use ProxyCommand scp or the Kaggle route instead.
- **Pilot oct_amd PASSED 23:26–23:27:** full pipeline worked end-to-end. Models observed: llm_provider=opencode, opencode_model=deepseek-v4.1-flash, gemini_model=gemini-3.8-flash, dense=google/embeddinggemma-300m. Gemini extractor produced a visual_obs_note ("OCT of the macula... Preserved foveal depression..."); 6 chunks retrieved, gate=False, no_relevant=False, latency 78.7s, no error. Answer DIAGNOSIS = Normal (wrong vs ground truth AMD — a result, not a failure; same Normal bias as E4B/26B).
- **Full run LAUNCHED 23:29 +07**, detached, PID 2243895 on dell5468, log `/home/thebom/medrag-arm-c/out/run_arm_c.log`, checkpoint `out/medgemma2_medrag_armc_results_partial.json` after every case. Pilot result files were deleted before the full run so oct_amd is re-run as case 1 of 135.
