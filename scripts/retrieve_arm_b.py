#!/usr/bin/env python3
"""Batch retrieval for Arm B (E4B + MED-RAG) — runs ON dell5468.

Loads MedicalHybridRAG ONCE and loops over all 135 queries (calling
medrag_ask.py 135x would reload the engine each time). Retrieval-only:
no LLM calls, no state writes, no ingest/scan, Streamlit app stays OFF.

  ~/pdf2md_daemon/venv/bin/python retrieve_arm_b.py --queries arm_b_queries.json \
      --out /home/thebom/medrag-arm-b/out

  --pilot   run one query (oct_amd) end-to-end and stop (pre-flight gate)
  --resume  skip case_ids already in the partial checkpoint

Retrieval (pre-registered, same as Arm C): _retrieve_rrf_candidates,
top_k=6, min_rrf_score=0.015, collection from .env (Gemma
medical_knowledge_hybrid_gemma300m_v1). Queries were built by
build_arm_b_queries.py: image cases = E4B Step-1 description +
" What is the most likely diagnosis for this ophthalmic image?";
text cases = verbatim question text. No ground truth in any query.

Env: loaded from /home/thebom/pdf2md_daemon/.env by hand (only keys
already in os.environ win). NEVER printed — only model/collection NAMES.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

DAEMON = Path('/home/thebom/pdf2md_daemon')
sys.path.insert(0, str(DAEMON))

TOP_K = 6
MIN_RRF_SCORE = 0.015


def load_env():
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
    ap.add_argument('--queries', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    load_env()

    from medical_rag_indexer_query import MedicalHybridRAG

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    queries = json.loads(Path(args.queries).read_text())
    if args.pilot:
        queries = [q for q in queries if q['case_id'] == 'oct_amd']
        assert len(queries) == 1

    partial_path = outdir / 'medgemma2_armb_step2_retrieval_partial.json'
    done = {}
    if args.resume and partial_path.exists():
        done = {r['case_id']: r for r in
                json.loads(partial_path.read_text())['results']}
        print(f'resume: {len(done)} queries already done')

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
    print('dense_embed_model=', os.environ.get('DENSE_EMBED_MODEL', ''))
    print(f'engine ready in {time.time() - t0:.1f}s; {len(queries)} queries to run')

    results = list(done.values())
    for q in queries:
        if q['case_id'] in done:
            continue
        t1 = time.time()
        try:
            cands = eng._retrieve_rrf_candidates(
                q['query'], None, TOP_K, MIN_RRF_SCORE)
            err = ''
        except Exception as e:  # noqa: BLE001 — one bad call must not kill the run
            cands, err = [], f'RETRIEVAL FAILED: {type(e).__name__}: {e}'
        dt = round(time.time() - t1, 1)
        gate = bool(getattr(eng, 'last_relevance_gate_triggered', False))
        chunks = []
        for ch in (cands or []):
            text = ch.get('raw_text') or ch.get('text') or ''
            chunks.append({
                'chunk_id': ch.get('chunk_id'),
                'title': ch.get('title'),
                'publication_year': ch.get('publication_year'),
                'breadcrumb': ch.get('breadcrumb'),
                'page_range': ch.get('page_range'),
                'source_label': ch.get('source_label'),
                'rrf_score': ch.get('rrf_score'),
                'dense_score': ch.get('dense_score'),
                'text': text,
            })
        results.append({
            'case_id': q['case_id'],
            'modality': q['modality'],
            'disease_class': q['disease_class'],
            'ground_truth': q['ground_truth'],
            'pilot_included': bool(q['pilot_included']),
            'query': q['query'],
            'description': q.get('description', ''),
            'n_retrieved': len(chunks),
            'retrieved_chunk_ids': [c['chunk_id'] for c in chunks],
            'retrieved_rrf_scores': [c['rrf_score'] for c in chunks],
            'retrieved_titles': [c['title'] for c in chunks],
            'chunks': chunks,
            'relevance_gate_triggered': gate,
            'no_relevant': bool(gate or not chunks),
            'latency_s': dt,
            'error': err,
        })
        partial_path.write_text(json.dumps({
            'step': 'step2-retrieval',
            'retrieval': {'method': '_retrieve_rrf_candidates', 'top_k': TOP_K,
                          'min_rrf_score': MIN_RRF_SCORE},
            'collection': collection, 'collection_points': points,
            'n_cases': len(results), 'results': results,
        }, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"{q['case_id']}: gate={gate} n_chunks={len(chunks)} [{dt:.1f}s] {err} "
              f"top={[c['chunk_id'] for c in chunks[:2]]}", flush=True)

    final = {
        'step': 'step2-retrieval',
        'retrieval': {'method': '_retrieve_rrf_candidates', 'top_k': TOP_K,
                      'min_rrf_score': MIN_RRF_SCORE},
        'collection': collection, 'collection_points': points,
        'qdrant_status': qdrant_status,
        'dense_embed_model': os.environ.get('DENSE_EMBED_MODEL', ''),
        'n_cases': len(results),
        'results': results,
    }
    (outdir / 'medgemma2_armb_step2_retrieval.json').write_text(
        json.dumps(final, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'DONE: {len(results)} queries, '
          f'gate={sum(1 for r in results if r["relevance_gate_triggered"])}, '
          f'no_relevant={sum(1 for r in results if r["no_relevant"])}, '
          f'errors={sum(1 for r in results if r["error"])}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
