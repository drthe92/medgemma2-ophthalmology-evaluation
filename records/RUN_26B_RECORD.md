# MedGemma 2 26B — v8 run record (Kaggle, frozen dataset)

**Kernel:** `ngohuuthe/medgemma2-26b-phase2-frozen` version 8, GPU T4 x2, llama.cpp b13037, pure `--cpu-moe`, Q4_K_M GGUF + mmproj BF16.
**Pushed:** 2026-12-09 11:29 ICT (user approved 11:26). **Status: COMPLETE** (confirmed 15:01 ICT; was RUNNING at 14:45).
**Wall time:** ~3.5 h. **GPU used:** 3.40 h (14.26 → 17.66 h; 12.34 h remaining, refresh 2026-12-12 07:00 ICT).
**Config:** 135 cases, same manifest/prompts/temp 0 as E4B frozen; max_tokens 300 (images/vignettes), 150 (MCQ); think handling = v6 recovery (strip `<think>` blocks, recover inner text if whole reply is a think block).

## Headline — DO NOT quote as an accuracy

**v8 completed, but produced almost no scorable answers: 132/135 raw outputs are EMPTY.**

| | n | Scorable | Correct |
|---|---|---|---|
| OCT | 35 | 0 | — |
| Corneal ulcer | 22 | 0 | — |
| Fundus photo | 25 | 0 | — |
| Visual field | 13 | 0 | — |
| Text MCQ | 30 | 30 (auto-scored False) | 0 — artifact, see below |
| Clinical vignette | 10 | 3 | 3 (vig03, vig04, vig05) |
| **Total** | **135** | **3** | **3** |

**There is no 26B accuracy to report and no paired E4B-vs-26B comparison to compute.** The 0/30 MCQ is an artifact of empty answers, not a knowledge failure — do not quote it as "26B scored 0%".

## Root cause (verified, not inferred)

The model spent its entire token budget **thinking** and never emitted a final answer:

- Implied completion tokens per case hit the cap almost exactly: images mean **299–301 of 300**, MCQ mean **150 of 150**, vignettes mean **299 of 300**.
- The server ran with thinking ON: llama.cpp b13037 defaults `--reasoning` to `auto` (detect from template), and the Gemma template enables thinking.
- With the default `--reasoning-format`, thoughts are extracted into `message.reasoning_content` and `message.content` holds only the final answer. The notebook reads only `content`. When the model is still thinking at the token cap, `content` is empty.
- The v6 think-recovery code assumed thinking appears *inside* `content` as `<think>...</think>`; the kernel log contains **0 occurrences of "think"**, and the recovery regex also needs a *closing* `</think>` tag, which a truncated thought never has.
- The 3 exceptions prove the mechanism: vig03/04/05 are the cases where thinking finished early enough for a final answer to appear within 300 tokens — all 3 are correct (vig04 wet AMD → anti-VEGF, the case E4B got wrong and suggested steroids for; vig05 DME → anti-VEGF; vig03 herpes diagnosis correct, management truncated mid-sentence).

## What v8 DID prove

- Pure `--cpu-moe` works end-to-end on Kaggle T4: server loaded (25.2B params, multimodal, mmproj), all 135 cases ran, 0 ASK FAILED, 0 failed downloads, frozen dataset 95/95.
- Sustained speed **3.18 tok/s mean** (median 3.30, max 4.20) — ~3× the v5 smoke-test figure (1.07 tok/s, a 10-token first-call measurement). Mean latency 88.8 s/case (median 90.0, max 134.4, min 39.0); total inference 11,991 s ≈ 3.3 h.
- The v8 incremental checkpoint worked: partial JSON == final JSON (135 rows), so a mid-run death would no longer lose results.

## v9 proposal (needs user approval — NOT run)

Add **`--reasoning off`** to the server command in cell 6. Verified in the real b13037 `--help` (kept in `preflight/b13037_llama-server_help.txt`):

- `-rea, --reasoning [on|off|auto]` — "Use reasoning/thinking in the chat ('on', 'off', or 'auto', default: 'auto' (detect from template))"
- `--reasoning-budget N` — "0 for immediate end" (alternative: `--reasoning-budget 0`)

`--reasoning off` is the exact analogue of E4B's `think: False` in Ollama, keeps the same 300-token budget and the same ~3.5 h runtime, and makes the 26B run directly comparable to E4B (67/135 = 49.6%). Raising max_tokens instead is NOT viable: at 3.18 tok/s, 1000 tokens/case ≈ 11 h, exceeding the 12 h Kaggle cap and the 12.34 h remaining quota.

## Files

- `results/medgemma2_26b_phase2_results.csv` / `.json` — raw, 135 rows (copied from `/home/thebom/medgemma2-26b-frozen-v8-output/results/`)
- `results/medgemma2_26b_phase2_results_partial.json` — checkpoint, identical to final
- `results/medgemma2_26b_phase2_results_scored.csv` — scored honestly: 3 True, 30 False (MCQ artifact), 102 blank (unscorable)
- `results/medgemma2-26b-phase2-frozen.log` — full kernel log (73 KB; summary cell shows blank 26B diagnoses)
- `preflight/b13037_llama-server_help.txt` — real b13037 `--help` used for flag verification
