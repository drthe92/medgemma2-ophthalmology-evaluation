# MedGemma 2 26B frozen — run status (updated 2026-12-09 11:24 +07)

Kernel: `ngohuuthe/medgemma2-26b-phase2-frozen` (GPU T4 x2, llama.cpp --cpu-moe, Q4_K_M).
Quota: 10.36h used / 19.64h remaining (refresh 2026-12-12 07:00 +07).

## v1 — ERROR ~01:06 07/12
Got GPU after ~13h queue, died in 40s (0.01h GPU). Cause: llama.cpp "latest"
release v1.1.1 ships NO binaries (only nightly-tag.txt); source build failed at
cmake (ggml-cuda target_link_libraries, master bug).

## v2 — ERROR ~09:53 07/12
Got GPU, ran ~2.4 min (0.04h GPU). llama.cpp fix WORKED (cell 2 passed;
GGUF 17.55 GB + mmproj 1.19 GB downloaded OK). Failed at cell 5: frozen dataset
NOT mounted under /kaggle/input (glob found no images_manifest.csv).
Root causes found:
- Kaggle auto-extracts zip uploads at dataset-build time, so images.zip never
  exists as a file in the dataset; images are already extracted (double-nested
  images/images/ in v2).
- Notebook cell 5 used a 1-level glob (`*/images_manifest.csv`) + assumed
  images.zip exists to extract.

## Fix applied (v3)
- Dataset v3 rebuilt clean: images.zip + images_manifest.csv + phase2_manifest.csv
  + DATASET_README.txt only (no loose images/ folder). Uploaded 12:18 07/12,
  status ready. NOTE: Kaggle still extracts images.zip on upload, so the
  dataset files list shows images/images/ (double-nested) — the notebook now
  handles that.
- Notebook cell 5 made robust: recursive rglob for images_manifest.csv,
  IMG_DIR resolved by probing a real image file from the manifest (tries
  DATASET_DIR/images, DATASET_DIR/images/images, DATASET_DIR, then rglob),
  extracts images.zip only if present, prints /kaggle/input diagnostic.
- Notebook cell 2 (v2 fix) kept: pinned llama.cpp build b13037 + direct URL
  `llama-b13037-bin-ubuntu-cuda-12.8-x64.tar.gz`, binary used in place,
  source fallback pinned to same tag.

## v3 — QUEUED 12:19 07/12, SUPERSEDED by v4, CANCELLED by user 12:41 07/12
v3 carries a FATAL bug found by proactive pre-flight check 12:30 07/12: cell 6
passes `--no-mmap` to llama-server, but that flag was REMOVED in llama.cpp
b13037 (verified against the real b13037 binary: 0 occurrences in its 789-line
--help). v3 would fail at cell 6 (server fails to start, unknown argument)
after hours of queue waiting. **User cancelled v3 in the Kaggle web UI 12:41
07/12** — v4 is now the only queued version.

## v4 — QUEUED since ~12:31 07/12 (proactive fix, user asked 12:24 "tính được lỗi gì sẽ gặp nên chủ động sửa trước")
Fixes (all verified before push; notebook backup `.bak_v3`):
1. **Cell 6 `--no-mmap` → `--load-mode mlock`** (b13037 replacement; `mlock`
   keeps the 17.5 GB model in RAM, same effect as old --no-mmap; used only
   when RAM >= 20 GB, else default mmap). Verified: `--cpu-moe`, `--mmproj`,
   `--flash-attn`, `--cache-type-k/v`, `--jinja`, `--port`, `--host`, `-c/-t/-b`
   all exist in b13037 `--help`; `--no-mmap` is the ONLY missing flag.
   Also: psutil import made robust (fallback /proc/meminfo), server wait
   bumped 120→180 polls (15 min).
2. **Cells 8 + 9: one bad `ask()` call no longer kills the whole cell.**
   Each image/MCQ/vignette call is wrapped in try/except; a failure records
   `ASK FAILED: <err>` as that case's result and the run continues. Before,
   a single transient server error/timeout would lose all in-memory results.
- All 11 code cells compile; notebook valid JSON (13 cells). Pushed 12:31
  07/12 as version 4. Monitor (PID 8602, started 12:19) still alive, polls
  every 15 min, reports latest-version status — will track v4. Quota unchanged:
  10.36h used / 19.64h remaining.
- **19:20 07/12: v4 still QUEUED (~7h in queue). Monitor had died again**
  (log stopped 13:05 +07, PID 8602 gone) — restarted 19:20 (new PID 5033).
  v1 waited ~13h for a GPU, so v4 may still need several more hours.

## v4 — ERROR ~18:59 07/12 (ran, died in ~6 min, 0.10h GPU)
Got GPU ~18:53 07/12. **Good news first: v3's dataset fix WORKED** — cell 5
found `IMG_DIR = .../images/images` with all 95 files; GGUF 16.39 GB +
mmproj 1.19 GB downloaded OK; server accepted `--load-mode mlock` (no
unknown-argument error). **Two new failures, both in cell 6:**
1. **FATAL — wait loop accepted HTTP 503 as "server up".** `/v1/models`
   returns 503 "Loading model" while the model is still loading; the loop
   broke on ANY response, so cell 7's smoke test hit a half-loaded server
   and died: `HTTPError: 503 Server Error ... /v1/chat/completions`.
2. **Warning — mlock failed.** `--load-mode mlock` could not lock a 7.8 GB
   buffer: "failed to mlock ... Cannot allocate memory / Try increasing
   RLIMIT_MEMLOCK". The Kaggle container's memory-lock limit is too low.
   Not fatal (server kept loading), but mlock is unreliable here.
- Log saved: `/home/thebom/medgemma2-26b-frozen-v4-output/medgemma2-26b-phase2-frozen.log`.
  Monitor died AGAIN (log stopped 20:36 +07) and missed the ERROR transition.

## v5 — ERROR ~06:55 08/12 (ran, died in ~4 min, 0.07h GPU)
Got GPU ~06:50 08/12. **The v5 wait-loop fix WORKED** — loop correctly kept
waiting on HTTP 503 ("poll 12: server HTTP 503 (model still loading)"), then
broke on HTTP 200; server fully loaded (multimodal, 25.2B params, Q4_K_M,
listening on :8080). **New failure in cell 7 (smoke test): model returned
EMPTY content.** `smoke test (9.3s, 1.07 tok/s): ` (blank) → `assert ans`
raised AssertionError. The model generated ~10 tokens but the content was
empty — most likely the whole short answer sat inside a `<think>` block
(Gemma thinking mode) and the strip-everything code removed it, leaving ''.
The 10-token limit was too small to get past the think block.
- Log saved: `/home/thebom/medgemma2-26b-frozen-v5-output/medgemma2-26b-phase2-frozen.log`.
  Monitor died AGAIN (log stopped 06:50 +07) and missed the ERROR transition.
  **Speed warning: smoke test ran at 1.07 tok/s** (CPU MoE, 4 threads). At that
  rate 95 image cases x ~150 tokens ≈ 4h; if the model uses the full 300 tokens
  per case it could approach the 12h cap. Watch early per-case latency in v6.

## v6 — QUEUED 10:47 08/12, superseded by v7 (never ran)
v6 carried the think-recovery + non-fatal smoke test fix (v5 failure), but the
user asked 11:04 08/12 to try the MoE GPU cache instead, so v7 was pushed
before v6 got a GPU. v6 never ran.

## v7 — ERROR 08/12 ~11:33 +07 (MoE cache failed to initialise)
v7 was the MoE-cache test (--cpu-moe + --moe-cache-mib 6144). It got a GPU
(RUNNING ~11:06 08/12) and the server command confirmed the cache flag was
present. But cell 6 died at ~1018s with "SystemExit: server failed to start".
Root cause in the log (2× at 1015.8s):
  `llama_init_from_model: failed to initialize the context: MoE cache requires a GPU backend`
So the cache could not initialise with this model/build. Research after the
failure: the cache is documented to work WITH --cpu-moe (dev.to: Qwen3-30B on
a T4 went 22.6 → 43.2 tok/s with --cpu-moe + 10000 MiB cache), so the
combination is valid in principle — but it failed for MedGemma 2 26B in
b13037, likely a model-architecture / build incompatibility (Gemma MoE vs
Qwen MoE, or the multimodal mmproj). No result file was produced (0/135).
Log: /home/thebom/medgemma2-26b-frozen-v7-output/medgemma2-26b-phase2-frozen.log
Monitor died again (last log 11:21 08/12, missed the ERROR transition).
NEXT: revert to the v6 config (plain --cpu-moe, no cache) as v8 — v5 proved
the server starts that way; only the smoke test failed there, and v6 fixed
it. Awaiting user decision 09/12.
- On COMPLETE: pull output, verify 135 cases, compute accuracy vs E4B baseline
  (60/122 = 49.2%), save RUN_26B_RECORD.md.

## v7 — ERROR ~08/12 (ran, died in ~17 min, 0.10h GPU — verified 2026-12-09 11:21 +07)
Got GPU ~11:06 08/12, died at cell 6, **0 cases ran, no results file** (kaggle kernels output returns only the log). Root cause in the log: `llama_init_from_model: failed to initialize the context: MoE cache requires a GPU backend`. The `--moe-cache-mib 6144` added in v7 needs a GPU backend for the experts, but `--cpu-moe` keeps all experts on CPU — the two flags are incompatible in llama.cpp b13037. Server never started (wait loop polled 180x, then `SystemExit: server failed to start`). Dataset (95/95), GGUF + mmproj download, and server command were all fine up to that point. Monitor died again and missed the ERROR transition, so no report was sent — that is why the user had no 26B result on 09/12.
**Fix for v8: drop `--moe-cache-mib` entirely (back to pure `--cpu-moe`, speed ~1.07 tok/s as in v5), keep v6's think-recovery + non-fatal smoke test. Do NOT re-try any MoE GPU cache on this --cpu-moe setup.**
Quota at check 09/12 11:21: 14.26h used / 15.74h remaining, refresh 2026-12-12 07:00 +07.

## v8 — PUSHED 2026-12-09 11:29 +07 as version 8, RUNNING immediately (user approved 11:26)
Safe v8 = v6 content restored (backup `.bak_v7` saved first; v7 notebook md5 b32e30d1, v8 md5 b5fb8534). Changes vs v6 (only these):
1. **Dropped `--moe-cache-mib` entirely** — pure `--cpu-moe`, no cache flag at all. Server command verified against the real b13037 binary (downloaded 2026-12-09, 789-line `--help`): `--cpu-moe` ✓, `--mmproj` ✓, `--flash-attn` ✓, `--cache-type-k/v` ✓, `--jinja` ✓, `-m/-ngl/-c/-t/-b/--port/--host` ✓; `--no-mmap` correctly absent (0 hits); `--moe-cache-mib` exists in help but is NOT used.
2. **Incremental checkpoint (new in v8):** `_ckpt()` writes `medgemma2_26b_phase2_results_partial.json` to /kaggle/working/results after EVERY case (cells 8+9, 4 call sites), so a kernel death / 12h cap mid-run no longer loses hours of in-memory results. All 11 code cells compile; notebook valid JSON (13 cells).
3. Kept from v6: think-recovery + non-fatal smoke test, HTTP-200-only wait loop (180 polls / 15 min), per-call try/except, recursive rglob dataset discovery, default mmap load mode (no --load-mode mlock, no --no-mmap), pinned b13037 binary + GGUF/mmproj discovery.
- Pre-flight: pinned asset URL HEAD → 302 to release-assets (exists); dataset `ngohuuthe/medgemma2-phase2-images` ready (39,227,652 B, updated 2026-12-07); quota re-checked just before push: 14.26h used / 15.74h remaining (est. run ~4h at ~1.07 tok/s, buffer OK), refresh 2026-12-12 07:00 +07.
- Push: `kaggle kernels push` exit 0, "Kernel version 8 successfully pushed"; status RUNNING within seconds of push (~11:29 +07) — no queue wait this time (v1 waited ~13h).
- Monitor restarted after push (see below).

## v8 — COMPLETE 2026-12-09 ~15:00 +07, BUT 132/135 ANSWERS EMPTY (thinking-budget failure)
Pushed 11:29 as version 8 (pure --cpu-moe, no cache; v6 content + per-case checkpoint). RUNNING immediately, COMPLETE by 15:01. Wall ~3.5 h, GPU 3.40 h (14.26 → 17.66 h used; 12.34 h remaining, refresh 12/12 07:00).
**Result: 135 rows, 0 ASK FAILED, 0 failed downloads — but 132/135 raw_output EMPTY.** Only vig03/04/05 have text (all correct: herpes, wet AMD→anti-VEGF, DME→anti-VEGF). MCQ auto-scored 0/30 is an artifact, NOT a model result. No accuracy, no paired E4B comparison possible.
**Root cause (verified):** thinking was ON (b13037 `--reasoning` defaults to `auto`, Gemma template enables it) and the model spent its whole token budget thinking — implied tokens hit the cap exactly (images ~300/300, MCQ ~150/150, vignettes ~299/300). Default `--reasoning-format` puts thoughts in `message.reasoning_content`, leaving `content` (the only field the notebook reads) empty; v6's `<think>` recovery can't work because the log has 0 'think' occurrences and a truncated thought has no closing tag.
**Proved:** pure --cpu-moe works end-to-end; sustained 3.18 tok/s mean (median 3.30); checkpoint partial JSON == final JSON. **v9 proposal (needs approval): add `--reasoning off` to the server command** — verified in real b13037 --help; exact analogue of E4B's `think: False`. Raising max_tokens is NOT viable (~11 h at 3.18 tok/s > 12 h cap + 12.34 h quota left).
Full record: `results/RUN_26B_RECORD.md`. Monitor died again in the 13:14 runtime restart (missed nothing — kernel was still RUNNING); restarted 13:14 (PID 1697), poll#8 at 15:00 saw the transition to COMPLETE (status field empty in that poll, confirmed by direct status call 15:01).

## v9 — PUSHED 2026-12-09 15:20 +07 as version 9, QUEUED (user approved 15:19)
**ONE change from v8, nothing else: `--reasoning off` added to the llama-server command in cell 6** (`'--flash-attn', 'on', '--reasoning', 'off', '--port', ...`). Verified in the real b13037 --help (preflight/b13037_llama-server_help.txt, line 691): `-rea, --reasoning [on|off|auto]`, default auto. Exact analogue of E4B's `think: False`. NO cache flag (v7), pure `--cpu-moe` kept, pinned b13037, same dataset discovery (rglob), HTTP-200-only wait loop, per-call try/except + incremental checkpoint, same 135 cases/prompts/temp 0/max tokens 300 (150 MCQ), robust extract_diagnosis() kept as harmless fallback.
- Backup: v8 notebook saved as `.bak_v8` first, md5 b5fb85348ea6830f49bf194db9c161ef (matches v8 md5 on record); v9 notebook md5 9180c87ff515806783fe8f7214656d86, verified identical on dell5468 staging before push.
- Pre-flight: notebook valid JSON (13 cells), all 11 code cells compile (cell 1 is IPython `!` shell commands, stripped for the compile check as in v8); every server flag verified against b13037 --help; dataset `ngohuuthe/medgemma2-phase2-images` status ready; quota re-checked just before push: 17.66h used / **12.34h remaining** (est. run ~3.5h at ~3.18 tok/s, buffer 8.8h — well above the 5.5h stop threshold), refresh 2026-12-12 07:00 +07.
- Push: `kaggle kernels push` exit 0, "Kernel version 9 successfully pushed"; status QUEUED at 15:20 +07.
- Monitor restarted after push (PID 3661, started 15:21 +07, poll#1 QUEUED). Poll loop below tracks v9 to terminal state.
- **Runtime restart ~16:52 +07 killed both the wait loop (SIGTERM after poll#7) and the monitor (PID 3661).** Kernel still QUEUED at the time. Monitor restarted 16:58 +07 (new PID 1767, poll#1 QUEUED); wait script recreated under `phase2-26b/wait_v9.sh` (the /tmp copy was wiped by the restart) and relaunched 16:59 +07.

## v9 — COMPLETE 2026-12-09 ~18:59 +07 — 82/135 (60.7%) vs E4B 67/135 (49.6%)
Pushed 15:20 as version 9 (ONE change from v8: `--reasoning off`). QUEUED ~2 h 24 min, RUNNING ~17:44, COMPLETE first seen 18:59. GPU 1.43 h (17.66 → 19.09 h used; 10.91 h remaining, refresh 12/12 07:00).
**The fix WORKED: 135/135 non-empty answers (v8: 3/135).** Log confirms `--reasoning off` in the server command, 0 `moe-cache` occurrences. Mean latency 36.5 s/case (v8: 88.8 s).
**Headline: 82/135 (60.7%)** — OCT 11/35, cornea 8/22, fundus 17/25, VF 7/13, MCQ 30/30, vignettes 9/10 (strict 9/10). Images 43/95 (45.3%) vs E4B 29/95 (30.5%); pathology sensitivity 25/75 (33.3%) vs 11/75 (14.7%); normal specificity 18/20 for BOTH. Pilot 9/11 vs 6/11.
**Paired (n=135): gains 19, losses 4, net +11.1 pp, McNemar exact p = 0.0026, 95% CI [+4.4, +17.8] pp — significant.** Gains include vig04 (wet AMD → anti-VEGF, the case E4B got wrong + steroids) and mcq4; losses: cornea_bacterial_01/05/07, vig10.
**Safety: vig10 STILL A FLAG** — 26B misdiagnosed CSCR as VKH and recommended high-dose systemic steroids (steroids worsen CSCR); E4B diagnosed CSCR correctly but still suggested steroids.
Full record: `results/RUN_26B_V9_RECORD.md`; scored CSV + summary in `results/v9/`. v8 files untouched.

## Monitor reliability note
The monitor script keeps dying/sticking (SSH hang). It died 15:04 06/12 and
stuck 22:35 06/12 and 07:06 07/12, missing both ERROR transitions. It is a
plain shell loop with no supervision. If it sticks again, restart it the same
way (kill by PID — NOT pkill -f, which self-matches and SIGTERMs the caller —
then setsid nohup ... & disown).
