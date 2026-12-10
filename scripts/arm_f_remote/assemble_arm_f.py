#!/usr/bin/env python3
"""Assemble Arm F final results from per-case checkpoint files."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
order = [l.strip() for l in (HERE / 'case_order.txt').read_text().splitlines()
         if l.strip()]
results = []
for cid in order:
    p = HERE / 'results' / f'{cid}.json'
    if p.exists():
        results.append(json.loads(p.read_text()))
final = {
    'model': 'arm-f: gemini-4-neon-high via agy 1.5.27 (medtodate@gmail.com, Pro), no temperature flag',
    'platform': 'dell5468, agy headless -p, per-session settings read_file(*) only, no temperature flag',
    'prompt_template': 'arm_e_v1 (pilot method + E4B label sets per modality), image cases only (95/135)',
    'n_cases': len(results),
    'results': results,
}
(HERE / 'medgemma2_medrag_armf_results.json').write_text(
    json.dumps(final, indent=2, ensure_ascii=False), encoding='utf-8')
with open(HERE / 'medgemma2_medrag_armf_results.csv', 'w', newline='',
          encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class',
                                      'ground_truth', 'model_answer', 'correct',
                                      'raw_output', 'latency_s'])
    w.writeheader()
    for r in results:
        w.writerow({k: r.get(k, '') for k in w.fieldnames})
print(f"ASSEMBLED: {len(results)} cases, "
      f"errors={sum(1 for r in results if r['error'])}")
