#!/usr/bin/env python3
"""Run MED-RAG Arm D (pure DeepSeek, NO retrieval) on the frozen 135 cases.

Runs ON dell5468 (OpenCode/DeepSeek via ~/pdf2md_daemon/.env + venv live
there). NO Qdrant, NO retrieval, NO Gemini calls — the Gemini visual
descriptions are REUSED from the Arm C raw file (arm_d_cases.json, built
from results/medgemma2_medrag_armc_results.json; 95/95 image cases have a
non-empty visual_observation_note, verified before the run).

  ~/pdf2md_daemon/venv/bin/python run_arm_d.py --cases arm_d_cases.json \
      --out /home/thebom/medrag-arm-d/out

  --pilot   run one case (oct_amd) end-to-end and stop (pre-flight gate)
  --resume  skip case_ids already in the partial checkpoint

What it calls (same code path as Arm C's single generation call, minus
retrieval): MedicalHybridRAG._generate_structured_json(prompt_text,
schema_cls=FlashAnswerSchema, temperature=0.1). Model: DeepSeek v4.1 Flash
via OpenCode API (LLM_PROVIDER=opencode, OPENCODE_MODEL from .env).
The engine object is instantiated only to reuse that method + schema;
no retrieval method is called anywhere in this script.

Prompt (verbatim — Arm C's Flash prompt minus the evidence rules; see
RUN_MEDRAG_ARM_D_RECORD.md): same header + structure (Ket luan / Giai
thich / Luu y), CÂU HỎI + DẤU HIỆU HÌNH ẢNH QUAN SÁT ĐƯỢC, NO evidence
blocks, NO chunk citations, answer from own medical knowledge.

Env: loaded from /home/thebom/pdf2md_daemon/.env by hand (only keys already
in os.environ win). NEVER printed — the script prints model NAMES only,
never any key/token value.

Output: <out>/medgemma2_medrag_armd_results.json (final, with metadata) +
        <out>/medgemma2_medrag_armd_results_partial.json (after every case)
        + <out>/medgemma2_medrag_armd_results.csv
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

DAEMON = Path('/home/thebom/pdf2md_daemon')
sys.path.insert(0, str(DAEMON))

PROMPT_TEMPLATE = (
    "Bạn là bác sĩ chuyên khoa trả lời tra cứu nhanh cho đồng nghiệp. "
    "Văn phong học thuật, súc tích, tiếng Việt.\n"
    "Trả lời dựa trên kiến thức y khoa của bạn (không có đoạn bằng chứng "
    "tra cứu nào được cung cấp kèm theo).\n"
    "TRẢ LỜI THEO ĐÚNG CẤU TRÚC MARKDOWN:\n"
    "1. **Kết luận** — in đậm, trả lời trực tiếp câu hỏi ngay dòng đầu.\n"
    "2. **Giải thích ngắn** — 2-4 gạch đầu dòng cơ chế/chỉ định/cách làm.\n"
    "3. **Lưu ý / cảnh báo** — chống chỉ định, biến chứng, sai sót thường gặp (nếu có).\n"
    "Không bịa mã trích dẫn [chunk_id] — không có nguồn tra cứu nào trong lần trả lời này.\n"
    "CÂU HỎI: {question}\n"
    "DẤU HIỆU HÌNH ẢNH QUAN SÁT ĐƯỢC (NẾU CÓ): {visual_obs_note}"
)


def load_env():
    """Load KEY=VALUE lines from the daemon .env into os.environ (no print)."""
    env_file = DAEMON / '.env'
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    load_env()

    from medical_rag_indexer_query import MedicalHybridRAG, FlashAnswerSchema

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    cases = json.loads(Path(args.cases).read_text())
    if args.pilot:
        cases = [c for c in cases if c['case_id'] == 'oct_amd']
        assert len(cases) == 1

    partial_path = outdir / 'medgemma2_medrag_armd_results_partial.json'
    done = {}
    if args.resume and partial_path.exists():
        done = {r['case_id']: r for r in
                json.loads(partial_path.read_text())['results']}
        print(f'resume: {len(done)} cases already done')

    t0 = time.time()
    eng = MedicalHybridRAG(storage_path=os.environ.get('QDRANT_STORAGE_PATH', ''))
    print('llm_provider=', os.environ.get('LLM_PROVIDER', ''))
    print('opencode_model=', os.environ.get('OPENCODE_MODEL', ''))
    print('opencode_max_tokens=', os.environ.get('OPENCODE_MAX_TOKENS', '(default)'))
    print(f'engine ready in {time.time() - t0:.1f}s; {len(cases)} cases to run')

    results = list(done.values())
    for c in cases:
        if c['case_id'] in done:
            continue
        prompt = PROMPT_TEMPLATE.format(
            question=c['question'],
            visual_obs_note=c.get('visual_observation_note', '') or '')
        t1 = time.time()
        answer, err = '', ''
        for attempt in range(2):  # one retry, then record failure and continue
            try:
                parsed = eng._generate_structured_json(
                    prompt_text=prompt,
                    schema_cls=FlashAnswerSchema,
                    temperature=0.1)
                answer = parsed.answer_markdown or ''
                break
            except Exception as e:  # noqa: BLE001 — one bad call must not kill the run
                err = f'GENERATION FAILED: {type(e).__name__}: {e}'
                if attempt == 0:
                    time.sleep(5)
                    continue
        dt = round(time.time() - t1, 1)
        results.append({
            'case_id': c['case_id'],
            'modality': c['modality'],
            'disease_class': c['disease_class'],
            'ground_truth': c['ground_truth'],
            'pilot_included': bool(c['pilot_included']),
            'question': c['question'],
            'image_filename': c.get('image_filename'),
            'model_answer': answer,
            'raw_output': answer,
            'visual_observation_note': c.get('visual_observation_note', ''),
            'prompt_template': 'arm_d_v1',
            'retrieved_chunk_ids': [],
            'n_retrieved': 0,
            'relevance_gate_triggered': False,
            'no_relevant': False,
            'latency_s': dt,
            'error': err,
            'model': 'arm-d: DeepSeek v4.1 Flash (OpenCode), no retrieval, Gemini desc reused from Arm C',
        })
        partial_path.write_text(json.dumps({
            'model': 'arm-d: DeepSeek v4.1 Flash (OpenCode), no retrieval, Gemini desc reused from Arm C',
            'platform': 'dell5468, _generate_structured_json temp 0.1, no Qdrant',
            'n_cases': len(results), 'results': results,
        }, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"{c['case_id']}: [{dt:.0f}s] {err} {answer[:120]!r}", flush=True)

    final = {
        'model': 'arm-d: DeepSeek v4.1 Flash (OpenCode), no retrieval, Gemini desc reused from Arm C',
        'platform': 'dell5468, _generate_structured_json temp 0.1, no Qdrant',
        'prompt_template': PROMPT_TEMPLATE,
        'llm_provider': os.environ.get('LLM_PROVIDER', ''),
        'opencode_model': os.environ.get('OPENCODE_MODEL', ''),
        'opencode_max_tokens': os.environ.get('OPENCODE_MAX_TOKENS', ''),
        'n_cases': len(results),
        'results': results,
    }
    (outdir / 'medgemma2_medrag_armd_results.json').write_text(
        json.dumps(final, indent=2, ensure_ascii=False), encoding='utf-8')
    with open(outdir / 'medgemma2_medrag_armd_results.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class',
                                          'ground_truth', 'model_answer', 'correct',
                                          'raw_output', 'latency_s'])
        w.writeheader()
        for r in results:
            w.writerow({k: r.get(k, '') for k in w.fieldnames})
    print(f'DONE: {len(results)} cases, '
          f'errors={sum(1 for r in results if r["error"])}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
