#!/usr/bin/env python3
"""Record one Arm E case result into the per-case checkpoint.

Reads the agy log (pure model stdout+stderr), extracts the DIAGNOSIS
line for model_answer, writes results/<case_id>.json immediately and
rebuilds medgemma2_medrag_arme_results_partial.json from all per-case
files in case_order.txt order. No secrets are ever written (logs are
model output only).
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

ap = argparse.ArgumentParser()
ap.add_argument('--case-id', required=True)
ap.add_argument('--log', required=True)
ap.add_argument('--latency', type=float, required=True)
ap.add_argument('--exit-code', type=int, required=True)
ap.add_argument('--error', default='')
args = ap.parse_args()

cases = {c['case_id']: c for c in json.loads((HERE / 'cases.json').read_text())}
c = cases[args.case_id]
raw = Path(args.log).read_text(errors='replace')
m = re.search(r'(?im)^\s*DIAGNOSIS\s*:\s*(.+?)\s*$', raw)
diag = m.group(1).strip().strip('*').strip() if m else ''
# text MCQ: fall back to first standalone A-D letter at line start
if not diag and c['modality'] == 'text MCQ':
    m2 = re.search(r'(?im)^\s*([ABCD])\b', raw)
    diag = m2.group(1) if m2 else ''

rec = {
    'case_id': c['case_id'],
    'modality': c['modality'],
    'disease_class': c['disease_class'],
    'ground_truth': c['ground_truth'],
    'pilot_included': bool(c['pilot_included']),
    'question': c['question'],
    'image_filename': c.get('image_filename'),
    'model_answer': diag,
    'raw_output': raw,
    'latency_s': round(args.latency, 1),
    'error': args.error,
    'exit_code': args.exit_code,
    'model': 'arm-e: gemini-4-hydrogen-high via agy 1.5.27 (medtodate@gmail.com, Pro), no temperature flag',
}
resdir = HERE / 'results'
resdir.mkdir(exist_ok=True)
(resdir / f"{args.case_id}.json").write_text(
    json.dumps(rec, indent=2, ensure_ascii=False), encoding='utf-8')

order = [l.strip() for l in (HERE / 'case_order.txt').read_text().splitlines()
         if l.strip()]
done = []
for cid in order:
    p = resdir / f'{cid}.json'
    if p.exists():
        done.append(json.loads(p.read_text()))
partial = {
    'model': rec['model'],
    'platform': 'dell5468, agy headless -p, per-session settings read_file(*) only, no temperature flag',
    'n_cases': len(done),
    'results': done,
}
(HERE / 'medgemma2_medrag_arme_results_partial.json').write_text(
    json.dumps(partial, indent=2, ensure_ascii=False), encoding='utf-8')
print(f"recorded {args.case_id}: exit={args.exit_code} latency={args.latency:.0f}s "
      f"diag={diag[:60]!r} ({len(done)}/135 checkpointed)")
