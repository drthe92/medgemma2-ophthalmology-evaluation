#!/usr/bin/env python3
"""Run MED-RAG Arm C (DeepSeek + MED-RAG, query_flash) on the frozen 135 cases.

Runs ON dell5468 (Qdrant + venv + .env live there). Query-only: no state
writes, no ingest/scan, Streamlit app stays OFF.

  ~/pdf2md_daemon/venv/bin/python run_arm_c.py --cases arm_c_cases.json \
      --images /home/thebom/medrag-arm-c/images --out /home/thebom/medrag-arm-c/out

  --pilot   run one case (oct_amd) end-to-end and stop (pre-flight gate)
  --resume  skip case_ids already in the partial checkpoint

What it calls (verified in medical_rag_indexer_query.py, 2026-12-09):
  MedicalHybridRAG(storage_path=os.environ.get("QDRANT_STORAGE_PATH", ""))
  eng.query_flash(question, uploaded_image_bytes, uploaded_image_mime,
                  task_mode="flash")   # code defaults: top_k=FLASH_TOP_K (6),
                                        # min_rrf_score=0.015
  query_flash = app default: RRF retrieval -> exactly 1 LLM call.
  With an image: extract_radiology_findings_from_image runs FIRST
  (Gemini gemini-3.8-flash vision; OpenCode/DeepSeek branch skipped when an
  image is attached) and its RadLex terms + question become the retrieval
  query. The image is NOT sent again to final generation in Flash mode.
  Answering model: DeepSeek v4.1 Flash via OpenCode API (LLM_PROVIDER=opencode).
  Retrieval: Qdrant collection from .env (Gemma
  medical_knowledge_hybrid_gemma300m_v1), text vectors only.

Env: loaded from /home/thebom/pdf2md_daemon/.env by hand (only keys already
in os.environ win). NEVER printed — the script prints model/collection NAMES
only, never any key/token value.

Output: <out>/medgemma2_medrag_armc_results.json (final, with metadata) +
        <out>/medgemma2_medrag_armc_results_partial.json (after every case)
        + <out>/medgemma2_medrag_armc_results.csv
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
    ap.add_argument('--images', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    load_env()

    from medical_rag_indexer_query import MedicalHybridRAG

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    cases = json.loads(Path(args.cases).read_text())
    if args.pilot:
        cases = [c for c in cases if c['case_id'] == 'oct_amd']
        assert len(cases) == 1

    partial_path = outdir / 'medgemma2_medrag_armc_results_partial.json'
    done = {}
    if args.resume and partial_path.exists():
        done = {r['case_id']: r for r in
                json.loads(partial_path.read_text())['results']}
        print(f'resume: {len(done)} cases already done')

    t0 = time.time()
    eng = MedicalHybridRAG(storage_path=os.environ.get('QDRANT_STORAGE_PATH', ''))
    collection = os.environ.get(
        'QDRANT_COLLECTION_NAME', 'medical_knowledge_hybrid_gemma300m_v1')
    try:
        coll = eng.client.get_collection(collection)
        points = coll.points_count
        qdrant_status = 'green'
    except Exception as e:  # noqa: BLE001 — pre-flight must fail loudly
        print(f'FATAL: cannot read Qdrant collection {collection}: {e}')
        return 2
    print(f'Qdrant collection={collection} points={points} status={qdrant_status}')
    print('llm_provider=', os.environ.get('LLM_PROVIDER', ''))
    print('opencode_model=', os.environ.get('OPENCODE_MODEL', ''))
    print('gemini_model=', os.environ.get('GENERATION_LLM_MODEL', ''))
    print('dense_embed_model=', os.environ.get('DENSE_EMBED_MODEL', ''))
    print(f'engine ready in {time.time() - t0:.1f}s; {len(cases)} cases to run')

    results = list(done.values())
    for c in cases:
        if c['case_id'] in done:
            continue
        img_bytes, img_mime = None, 'image/png'
        if c.get('image_filename'):
            p = Path(args.images) / c['image_filename']
            img_bytes = p.read_bytes()
            img_mime = c['image_mime']
        t1 = time.time()
        try:
            res = eng.query_flash(
                question=c['question'],
                uploaded_image_bytes=img_bytes,
                uploaded_image_mime=img_mime,
                task_mode='flash',
            )
            err = ''
        except Exception as e:  # noqa: BLE001 — one bad call must not kill the run
            res, err = {}, f'QUERY FAILED: {type(e).__name__}: {e}'
        dt = round(time.time() - t1, 1)
        cands = res.get('all_retrieved_sources') or []
        results.append({
            'case_id': c['case_id'],
            'modality': c['modality'],
            'disease_class': c['disease_class'],
            'ground_truth': c['ground_truth'],
            'pilot_included': bool(c['pilot_included']),
            'question': c['question'],
            'image_filename': c.get('image_filename'),
            'model_answer': res.get('answer', ''),
            'raw_output': res.get('answer', ''),
            'visual_observation_note': res.get('visual_observation_note', ''),
            'expanded_query': res.get('expanded_query', ''),
            'retrieved_chunk_ids': [ch.get('chunk_id') for ch in cands],
            'retrieved_rrf_scores': [ch.get('rrf_score') for ch in cands],
            'retrieved_titles': [ch.get('title') for ch in cands],
            'n_retrieved': len(cands),
            'relevance_gate_triggered': bool(res.get('relevance_gate_triggered', False)),
            'no_relevant': bool(res.get('no_relevant', False)),
            'cited_chunk_ids': [s.get('chunk_id') for s in (res.get('cited_sources') or [])],
            'latency_s': dt,
            'error': err,
            'model': 'medrag-flash: DeepSeek v4.1 Flash (OpenCode) + Gemini vision extractor',
        })
        partial_path.write_text(json.dumps({
            'model': 'medrag-flash: DeepSeek v4.1 Flash (OpenCode) + Gemini vision extractor',
            'platform': 'dell5468, MED-RAG query_flash (1 LLM call), Qdrant Gemma collection',
            'collection': collection, 'collection_points': points,
            'n_cases': len(results), 'results': results,
        }, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"{c['case_id']}: gate={results[-1]['relevance_gate_triggered']} "
              f"no_relevant={results[-1]['no_relevant']} "
              f"n_chunks={len(cands)} [{dt:.0f}s] {err} "
              f"{(res.get('answer') or '')[:120]!r}", flush=True)

    final = {
        'model': 'medrag-flash: DeepSeek v4.1 Flash (OpenCode) + Gemini vision extractor',
        'platform': 'dell5468, MED-RAG query_flash (1 LLM call), Qdrant Gemma collection',
        'collection': collection, 'collection_points': points,
        'qdrant_status': qdrant_status,
        'llm_provider': os.environ.get('LLM_PROVIDER', ''),
        'opencode_model': os.environ.get('OPENCODE_MODEL', ''),
        'gemini_model': os.environ.get('GENERATION_LLM_MODEL', ''),
        'dense_embed_model': os.environ.get('DENSE_EMBED_MODEL', ''),
        'n_cases': len(results),
        'results': results,
    }
    (outdir / 'medgemma2_medrag_armc_results.json').write_text(
        json.dumps(final, indent=2, ensure_ascii=False), encoding='utf-8')
    with open(outdir / 'medgemma2_medrag_armc_results.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class',
                                          'ground_truth', 'model_answer', 'correct',
                                          'raw_output', 'latency_s'])
        w.writeheader()
        for r in results:
            w.writerow({k: r.get(k, '') for k in w.fieldnames})
    print(f'DONE: {len(results)} cases, '
          f'gate={sum(1 for r in results if r["relevance_gate_triggered"])}, '
          f'no_relevant={sum(1 for r in results if r["no_relevant"])}, '
          f'errors={sum(1 for r in results if r["error"])}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
