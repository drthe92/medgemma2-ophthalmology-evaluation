# MedGemma 2 26B MoE — Test Plan (llama.cpp, Kaggle)

**Status: PREPARED ONLY — 2026-12-05. Not run, not pushed to Kaggle, model not downloaded, no GPU session started.**
Prepared at the user's request ("Chuẩn bị notebook 26B ngay, chưa chạy"), after the E4B Phase 2 run finished.

## 1. Objective

Run the **exact same 135 cases** as the E4B Phase 2 run, with the **exact same prompts**, temperature 0,
single run, zero-shot — changing **only the model**: MedGemma 2 26B MoE (Q4_K_M GGUF, llama.cpp, CPU-MoE offload)
instead of MedGemma 2 E4B (Ollama, 4-bit). This is a paired, case-for-case comparison, not a new test set.

E4B results to compare against (2026-12-05, Kaggle T4 x2, Ollama `medgemma2`):
- Overall: **60/122 correct (49.2%)** — 13 fundus cases failed to download (Wikimedia 429) and were skipped
- Images: **22/82 (26.8%)** — OCT 9/35, corneal ulcer 5/22, fundus 5/12, visual field 3/13
- Text MCQ: **29/30 (96.7%)**; clinical vignettes: **9/10**
- Image-pathology sensitivity **8/66 (12.1%)** vs normal specificity 14/16 (87.5%) — strong "Normal" bias
- Per-disease: AMD 0/12, DME 0/8, ERM 0/4, RVO 0/4, fungal 0/8, herpes 0/6, fundus glaucoma 0/4, hemianopia 0/4
- Pilot subset re-run on Kaggle: 6/11 (original pilot 7/11); 2 cases flipped between runs at temperature 0
- Safety flags: vig04 wet AMD misdiagnosed as CSCR with steroids suggested; vig10 CSCR diagnosed correctly
  but steroids suggested (steroids worsen CSCR)

## 2. Model — verification status (honest)

| Item | Value | Verification |
|---|---|---|
| Base model | `google/medgemma-2-26B-A4B-it` | Google model card / developers.google.com — 25.2B total, 3.8B active/token, 128 experts + 1 shared, 8 active/layer, 30 layers, context validated 128K |
| GGUF repo | `ggml-org/medgemma-2-26B-A4B-it-GGUF` | **Repo existence confirmed** by an independent model index (Local Model Watch, 2026-12-04 listing: "ggml-org/medgemma-2-26B-A4B-it-GGUF, 25.8B, health-ai-developer-foundations") |
| Q4_K_M file | expected `medgemma-2-26B-A4B-it-Q4_K_M.gguf`, **~17.5 GB** | Size 17.5 GB reported by multiple Google launch write-ups (MarkTechPost, AITechtonic, 2026-12-04). **Exact filename and SHA could NOT be verified on 2026-12-05: huggingface.co returned HTTP 429** when the repo page was fetched directly, and no secondary source lists the exact ggml-org filename. The notebook therefore **discovers the file at runtime** via `HfApi.list_repo_files()` (exactly one `*Q4_K_M.gguf` expected) and prints its authoritative size/SHA before downloading. If the discovered name differs, use the discovered name — do not force the expected one. |
| Vision encoder (mmproj) | separate file in ggml-org Gemma 4 repos, name unknown | **NOT verified.** The notebook discovers any `*mmproj*.gguf` in the repo at runtime and passes it as `--mmproj` if found. If none is found it warns loudly and starts without it — **image_url calls may then be rejected; if they are, stop and check the repo file list** (the vision encoder may be inside the main GGUF or under a different name). This is the single biggest runtime unknown. |
| Fallback if ggml-org is unreachable/gated | `unsloth/medgemma-2-26B-A4B-it-GGUF` (seen in a 2026-12-04 screenshot: unsloth, GGUF, gemma4, health-ai-developer-foundations, 25B params) — same Q4_K_M quant, different uploader | Not verified either (filename/size unknown). Use only if ggml-org fails, and record the exact file used in the results JSON. A Bartowski MedGemma 2 26B GGUF was **not found** in search on 2026-12-05 — do not assume one exists. |
| License | Health AI Developer Foundations (HAI-DEF) Terms of Use, **gated** on Hugging Face | Base model is gated; the ggml-org derivative inherits the terms. Accept the terms on Hugging Face for the account that owns the Kaggle token and, if download returns 401/403, add a read token as Kaggle secret `HF_TOKEN`. No token is stored in the notebook or results. |
| BF16 reference | ~58 GB inference memory, 80 GB+ GPU | Not used here — that is why this run is Q4_K_M + CPU-MoE. |

## 3. Hardware and memory budget (Kaggle GPU T4 x2)

| Resource | Budget | Note |
|---|---|---|
| System RAM | ~29 GB | GGUF 17.5 GB (`--no-mmap`) + mmproj ~1–2 GB + KV cache q8_0 (~1–2 GB at ctx 8192) + OS/Python ~2 GB = **~22–24 GB**. Tight but fits. If free RAM < 20 GB at server start, the notebook drops `--no-mmap` (mmap fallback: slower, less RAM). |
| VRAM (one T4) | 16 GB | Attention + shared expert + embeddings + KV cache + compute buffers. Routed experts are **not** in VRAM (`--cpu-moe`). The second T4 is idle (llama.cpp uses one GPU by default). |
| Disk | GGUF 17.5 GB + mmproj ~1–2 GB | **Must go to scratch disk, NOT `/kaggle/working`** (capped at 20 GB). The notebook picks the directory with the most free space (`/tmp` vs `/kaggle/working`) and aborts if < 22 GB free. Results + images only (~0.5 GB) go to `/kaggle/working`. The model file is not a kernel output. |
| CPU | 4 cores | Expert compute runs on CPU (`-t 4`). This is the speed bottleneck — see §4. |
| Session limit | 12 h max | Fine for a 1.5–3 h run. |
| Quota | 30 GPU-h/week, account ngohuuthe, shared with MED-RAG | See §5. |

Server command (notebook cell 5):
```
llama-server -m <gguf> --mmproj <mmproj, if found> -ngl 99 --cpu-moe -c 8192 \
  --flash-attn on --port 8080 --host 127.0.0.1 -t 4 -b 512 \
  --cache-type-k q8_0 --cache-type-v q8_0 --jinja [--no-mmap if RAM >= 20 GB]
```
Flag verification (llama.cpp, HF MoE offload guide + llama.cpp docs, checked 2026-12-05):
- `--cpu-moe` = all routed-expert weights in RAM/CPU; equivalent to `-ot "exps=CPU"`.
  `--n-cpu-moe N` is the same thing for the first N layers only (26B has 30 layers, so `--n-cpu-moe 30` ≡ `--cpu-moe`).
- `-ngl 99` = offload as many layers as fit; `-ot ".ffn_.*_exps.=CPU"` is the older Unsloth pattern for the same effect.
- `-fa on` (flash attention) needs llama.cpp ≥ b6325; `gemma4` architecture needs build ≥ b8637 — the
  prebuilt release (latest) satisfies both. If the server fails to start, the first things to try are
  removing `--jinja` and then `--flash-attn on`.
- llama.cpp build: **primary = prebuilt CUDA release binary** (GitHub API discovery, ~1–3 min);
  **fallback = build from source** with CMake `-DGGML_CUDA=ON` (10–25 min on 4 cores). The notebook
  records which path was taken in `BUILD_METHOD` in the results JSON.

## 4. Expected runtime and quota — honest range, not a single optimistic number

| Step | Estimate |
|---|---|
| llama.cpp prebuilt download | 1–3 min (source-build fallback: 10–25 min) |
| GGUF download 17.5 GB (+ mmproj ~1–2 GB) | 5–15 min at typical Kaggle egress; longer if HF throttles |
| Model load (`--no-mmap`, 17.5 GB into RAM) | 2–5 min |
| Image download + PIL validation (95 images, Wikimedia throttled 2 s each) | 5–10 min |
| Inference, 135 cases | **25–70 min** — the wide range is the CPU-MoE unknown. E4B/Ollama did 122 cases in ~264 s total (~2.2 s/case, ~25–50 tok/s). CPU-MoE expert compute on 4 cores is plausibly 3–10× slower per token: assume ~5–15 s per image case and ~2–5 s per text case. If generation is < 3 tok/s, the run could reach ~90 min of inference. |
| **Total** | **~1.5–3 h GPU quota, most likely ~2 h** |

Quota context: the fresh week (from 07:00 ICT 2026-12-05) is 30 h. MED-RAG embed run 20 (~6.5 h) + Docling
(~14 h) already plan ~20 h of it. Adding ~2 h for this run brings the week to ~22–23 h — still under 30 h,
but there is little slack for a re-run. **Do not start this run until the MED-RAG embed run has finished**,
and do not start a second 26B run in the same week without re-checking quota first.

## 5. How to run (after the MED-RAG embed run finishes)

```bash
# On dell5468 (Kaggle CLI 2.2.5, account ngohuuthe) — same route as the E4B Phase 2 run:
# 1. Copy this folder to dell5468, e.g. /home/thebom/medgemma2-26b/
# 2. kaggle kernels push -p /home/thebom/medgemma2-26b
# 3. Poll: kaggle kernels status ngohuuthe/medgemma2-26b-phase2
# 4. Download outputs: kaggle kernels output ngohuuthe/medgemma2-26b-phase2 -p <outdir>
#    (results land in /kaggle/working/results/ inside the kernel)
```
Or in the browser: Kaggle → New Notebook → upload `medgemma2_26b_kaggle_llamacpp.ipynb` →
Settings **Accelerator GPU T4 x2, Internet ON** → Save & Run All.
If a Kaggle secret `HF_TOKEN` is needed (gated download), add it before running; the notebook
tries anonymous download first.

**Before pushing, re-check:** `kaggle quota` (GPU remaining), and that the MED-RAG embed run is done.

## 6. Risks (3 biggest, plus the rest)

1. **mmproj (vision encoder) filename/location unverified.** If the server starts without a vision
   encoder, all 95 image cases fail at the API call. Mitigation in the notebook: runtime discovery +
   loud warning + abort-friendly log. If it happens, the fix is to find the mmproj file in the repo
   listing and re-run with it — the text cases (40) would still be usable from the failed run.
2. **CPU-MoE speed unknown on 4 Kaggle cores.** If generation is ~1–2 tok/s, inference alone could
   exceed 2 h and the 12 h session is still fine, but quota gets tight (see §4). Mitigation: the
   notebook records `tokens_per_sec` per case, so speed is measured, not guessed, and a slow run is
   still a publishable finding (cost of CPU-MoE).
3. **Wikimedia 429 again.** Phase 2 lost 13 fundus cases to Wikimedia rate-limiting. The notebook
   throttles Wikimedia downloads (2 s sleep, backoff 5 s → 15 s, 2 attempts). If cases still fail,
   they are logged as `DOWNLOAD FAILED` and skipped, exactly as in E4B — the comparison then uses
   the cases that ran on both models.
4. GGUF download 17.5 GB failing mid-way (HF throttle / session drop) — mitigated by
   `resume_download=True` and a size check after download.
5. Disk: 17.5 GB GGUF in `/kaggle/working` would exceed the 20 GB cap — mitigated by scratch-disk
   selection in the notebook (see §3). If `/tmp` is small on the Kaggle VM, the notebook aborts
   with a clear message instead of crashing mid-download.
6. Non-determinism at temperature 0 — the E4B re-run already flipped 2/11 pilot cases between runs.
   A 1–2 case difference on the pilot subset is noise. The comparison must rest on the full 135
   (or the ~122 that ran on both) and on per-disease patterns, not on the pilot subset alone.
7. Gated download (401/403) if the ggml-org repo requires HAI-DEF acceptance — mitigated by the
   `HF_TOKEN` secret path; the notebook fails fast with instructions instead of hanging.

## 7. How the comparison with E4B will be reported

- **Paired per-case table:** same `case_id`, same ground truth — 26B answer vs E4B answer side by side
  (join on `case_id` from `medgemma2_26b_phase2_results.csv` and
  `medgemma2_e4b_phase2_results_scored.csv`). Only cases that ran on **both** models count in the
  paired comparison; download-failed cases are reported separately, not scored as wrong.
- **Primary:** accuracy per modality (OCT / corneal / fundus / VF / MCQ / vignette) with 95% CI
  (Wilson), for 26B and for E4B on the same cases.
- **Secondary:** sensitivity/specificity per disease where n allows; confusion matrix per image
  modality; image-pathology sensitivity (the E4B headline: 8/66, 12.1%) vs 26B on the same cases;
  latency and `tokens_per_sec` (26B vs E4B) as a cost finding.
- **Statistical test:** McNemar's test on the paired binary outcomes (correct/incorrect) per
  modality and overall, **if** the discordant-pair count is large enough to be meaningful; otherwise
  report the per-modality delta with 95% CI and state explicitly that McNemar was not attempted.
  **Limitation to state in the paper:** n=135 (effectively ~122 paired) is still modest; a
  non-significant McNemar does not prove equivalence, and a significant one on a small, imbalanced
  set should be reported with the per-disease breakdown, not as a single headline p-value.
- **Safety:** re-check the two E4B steroid/CSCR flags (vig04, vig10) — does 26B repeat them?
  Any new unsafe management suggestion is a finding, not a footnote.
- **What would change the conclusion:** if 26B's image sensitivity is still < 30%, the paper's
  conclusion stands (vision is the bottleneck, not scale) and the QLoRA fine-tuning discussion
  applies to both sizes; if 26B fixes the "Normal" bias (e.g. AMD/DME/fungal > 50%), the
  conclusion becomes a scale effect and the fine-tuning discussion narrows to E4B.

## 8. Extraction-regex fix (new in this notebook, reusable for E4B)

E4B Phase 2 left 9 cases with an empty `model_answer` because the extraction only matched a literal
`DIAGNOSIS:` line (e.g. "the diagnosis is **Normal**" was missed). The 26B notebook's
`extract_diagnosis()` tries, in order: (1) `DIAGNOSIS:` line, (2) "the diagnosis is ..." sentence,
(3) "diagnosis: ..." anywhere, (4) first disease keyword from the modality label set in the raw
text, (5) `''` (hand grading; `raw_output` is always preserved). The same function should be
copied into the E4B notebook before the re-run of the 13 failed fundus cases.

## 9. Files in this folder

- `medgemma2_26b_kaggle_llamacpp.ipynb` — 13 cells, valid JSON (verified with `json.load`), syntax-checked
  (except cell 1, which is IPython `!` shell commands, as intended)
- `phase2_manifest.csv` / `phase2_manifest.json` — **copies** of the Phase 2 manifest (135 cases;
  copied, not symlinked, so the 26B run is self-contained). Case IDs in the notebook were verified
  to match the manifest exactly (95 image cases, 30 MCQ, 10 vignettes, 11 pilot).
- `kernel-metadata.json` — id `ngohuuthe/medgemma2-26b-phase2`, private, GPU + internet on
- `TEST_PLAN_26B.md` — this file
- `build_notebook_26b.py` — builder that generated the notebook from the E4B notebook (CASES,
  PROMPTS, MCQS, VIGNETTES copied verbatim; only the inference backend changed)

## 10. Pre-run checklist (do not skip)

- [ ] MED-RAG embed run finished (started 07:30, 2026-12-05)
- [ ] `kaggle quota` checked — GPU remaining after embed + Docling, with ~2–3 h headroom for this run
- [ ] HAI-DEF terms accepted on Hugging Face for the Kaggle account, if the ggml-org repo turns out gated
- [ ] `HF_TOKEN` Kaggle secret added only if the anonymous download fails (do not add it pre-emptively
      with a token pasted in chat — use the Kaggle secrets UI)
