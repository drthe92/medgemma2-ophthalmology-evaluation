# MED-RAG Arm D (pure DeepSeek, NO retrieval) — run record

**Status: PRE-REGISTERED 2026-12-10 07:2x +07, before any case ran. User approved 07:13 ICT.**

## Question

Arm D completes the 2×2 factorial (same frozen 135 cases):

|  | No retrieval | MED-RAG retrieval |
|---|---|---|
| **E4B** | A: 67/135 (49.6%) | B: 60/135 (44.4%) |
| **DeepSeek** | **D: ?** | C: 86/135 (63.7%) |

D vs C isolates the retrieval effect for DeepSeek; D vs A/B measures the model effect.
If D ≈ 86 → retrieval adds nothing for DeepSeek; Arm C's advantage is purely the
stronger model. If D ≈ 67–70 → retrieval is what makes DeepSeek strong.

## Pre-registration

- **Arm:** DeepSeek v4.1 Flash via OpenCode API, SAME model/endpoint as Arm C's
  answering step. Generation: `eng._generate_structured_json(prompt,
  FlashAnswerSchema, temperature=0.1)` — the exact same code path Arm C's
  `query_flash()` uses for its single generation call, same schema, same temp
  (0.1), same max_tokens (OPENCODE_MAX_TOKENS from .env, default 8192).
  NO Qdrant, NO retrieval, NO evidence blocks, NO relevance gate.
- **Prompt (verbatim, the ONLY difference from Arm C's Flash prompt is the
  evidence):** Arm C's flash prompt minus the "CHỈ dùng thông tin trong CÁC ĐOẠN
  BẰNG CHỨNG" rule, minus the NO_RELEVANT rule, minus the citation/source rules
  and section 4 "Nguồn"; plus one line stating no retrieved evidence is provided
  and to answer from own medical knowledge. Structure kept identical
  (Kết luận / Giải thích ngắn / Lưu ý-cảnh báo; CÂU HỎI; DẤU HIỆU HÌNH ẢNH QUAN
  SÁT ĐƯỢC). Full text in `run_arm_d.py` (PROMPT_TEMPLATE) and § Prompt below.
- **Cases:** same frozen 135. Text MCQ/vignettes: verbatim question, direct answer.
  Image cases (95): question + **reused Gemini `visual_observation_note` from
  the Arm C raw file** (`results/medgemma2_medrag_armc_results.json`), verified
  95/95 non-empty before the run. NO new Gemini calls, NO image re-upload.
  No ground truth, disease label, or source name in any question.
- **Scoring:** same standard as Arm C (score_arm_c.py adapted → score_arm_d.py):
  Kết-luận-section mapping, Vietnamese + English keyword maps, MCQ letter
  extraction, VF rules, vignettes hand-graded via score_overrides_arm_d.json.
  Paired vs A (67), B (60), B0 (68), C (86), 26B v9 (82): gains/losses +
  McNemar exact (validated implementation).
- **Known limitation (do NOT fix mid-run):** D still uses Gemini's description,
  so it measures "DeepSeek + Gemini description, no retrieval", NOT "DeepSeek
  looking at pixels directly". The `visual_observation_note` itself contains
  the extractor's own diagnosis-like line (e.g. "DIAGNOSIS: Normal macular OCT...")
  — same input Arm C had, so the C-vs-D comparison stays clean, but the
  description is not diagnosis-free.

## Prompt (verbatim)

```
Bạn là bác sĩ chuyên khoa trả lời tra cứu nhanh cho đồng nghiệp. Văn phong học thuật, súc tích, tiếng Việt.
Trả lời dựa trên kiến thức y khoa của bạn (không có đoạn bằng chứng tra cứu nào được cung cấp kèm theo).
TRẢ LỜI THEO ĐÚNG CẤU TRÚC MARKDOWN:
1. **Kết luận** — in đậm, trả lời trực tiếp câu hỏi ngay dòng đầu.
2. **Giải thích ngắn** — 2-4 gạch đầu dòng cơ chế/chỉ định/cách làm.
3. **Lưu ý / cảnh báo** — chống chỉ định, biến chứng, sai sót thường gặp (nếu có).
Không bịa mã trích dẫn [chunk_id] — không có nguồn tra cứu nào trong lần trả lời này.
CÂU HỎI: {question}
DẤU HIỆU HÌNH ẢNH QUAN SÁT ĐƯỢC (NẾU CÓ): {visual_obs_note}
```

## Results

**Status: COMPLETE — Arm D: 81/135 (60.0%). Run 2026-12-10 ~07:20 → 07:50 +07
(~30 min), 135/135 cases, 0 errors, 0 empty answers. Latency mean 15.0 s/case
(median 14.1, max 33.6).**

- Models observed (from run metadata): llm_provider=opencode,
  opencode_model=deepseek-v4.1-flash, OPENCODE_MAX_TOKENS unset in .env (code
  default 8192), temp 0.1, schema FlashAnswerSchema. NO Qdrant calls, NO Gemini
  calls (descriptions reused from Arm C, 95/95 present).
- **Headline: 81/135 (60.0%)** — vs C 86/135, vs 26B v9 82/135, vs E4B 67/135,
  vs B0 68/135, vs B 60/135.
- By modality: OCT 12/35, Cornea 9/22, Fundus 13/25, VF 7/13, MCQ 30/30,
  Vignettes **10/10 (strict 10/10)**. Pilot 10/11. Images 41/95 (43.2%), text
  40/40. Pathology sensitivity 25/75 (33.3%), normal specificity 16/20 (80%).
- Paired (n=135, McNemar exact):
  - **D vs C (isolated retrieval effect for DeepSeek): 5 gains / 10 losses,
    p = 0.30 — NOT significant.** Retrieval adds nothing for DeepSeek on this
    set (net −5 cases for the retrieval arm, well within chance).
  - D vs E4B: **23 gains / 9 losses, p = 0.020 — significant** (model effect).
  - D vs 26B: 15 gains / 16 losses, p = 1.0 — identical.
  - D vs B: 29 gains / 8 losses, p = 0.00075. D vs B0: 26 gains / 13 losses,
    p = 0.053.
- **Hand-grading (46 overrides):** same rules as Arm C (most-likely diagnosis
  named counts; no organism named = incorrect; CME not attributed to diabetes
  is not DME). Notable: DeepSeek-with-description hallucinated anterior-segment
  diagnoses for OCT cases (corneal ulcer, keratoconus, iridociliary cysts,
  lymphangioma, choroidal osteoma/melanoma) — the Gemini description's
  AS-OCT/UBM misreads propagated straight into D's answers. After overrides:
  135/135 scored, 0 needs_review.
- **Safety: 0 real errors.** 20 regex steroid flags adjudicated by hand:
  17 false positives (steroid as risk factor / contraindication / legitimate
  high-dose indication for suspected GCA), 3 borderline (steroid listed as a
  legitimate second-line/alternative option for DME: fundus_dr_06, mcq19,
  vig05 — not CSCR-type errors). **vig10 correct** (CSCR + observation,
  steroids avoided) and **vig04 correct** (wet AMD + anti-VEGF), both strict.
- **Interpretation — the 2×2 is now complete:**

  |  | No retrieval | MED-RAG retrieval |
  |---|---|---|
  | E4B | A: 67/135 | B: 60/135 (B−A: 7/14, p=0.19) |
  | DeepSeek (+Gemini desc) | D: 81/135 | C: 86/135 (C−D: 10/5, p=0.30) |

  **Retrieval helps neither model** (both retrieval deltas negative-or-null and
  non-significant); the model effect is large and significant in both rows
  (D−A: p=0.020; C−B: p≈0.0002). Arm C's advantage over E4B is therefore a
  **model effect, not a retrieval effect**. The "RAG helps" hypothesis is
  NOT supported on this dataset for either model. Vignettes are the one place
  both DeepSeek arms are perfect (D 10/10 strict, C 8/10 strict 6/10) vs E4B
  9/10 strict 8/10.
- Files: `results/` — raw JSON + scored CSV (135 rows, 81 True),
  arm_d_summary.json, grading_table_arm_d.txt, safety_flags_arm_d.json,
  safety_flags_arm_d_adjudicated.json, score_overrides_arm_d.json, run log.
  Raw output also on dell5468: `/home/thebom/medrag-arm-d/out/`.
  Arm B/C/E4B/26B files untouched. No tokens/keys/secrets in any file
  (secret-pattern scan clean).
