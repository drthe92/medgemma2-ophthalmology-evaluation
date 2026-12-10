#!/usr/bin/env python3
"""Build Arm B Step 2 queries from Step-1 descriptions + arm_b_cases.json.

- Image cases: query = Step-1 description + " What is the most likely
  diagnosis for this ophthalmic image?"
- Text cases: query = verbatim question text (MCQ: q + options; vignette: q).
No ground truth, disease label, or source name in any query.
Usage: python3 build_arm_b_queries.py <step1_descriptions.json> <out_queries.json>
"""
import json
import sys
from pathlib import Path

BASE = Path('/home/hatch/workspace/medgemma2-test/phase2-medrag')

def main():
    step1_path, out_path = sys.argv[1], sys.argv[2]
    step1 = json.loads(Path(step1_path).read_text())
    descs = {d['case_id']: d.get('description', '').strip()
             for d in step1['descriptions']}
    cases = json.loads((BASE / 'arm_b_cases.json').read_text())
    queries = []
    for c in cases:
        if c['modality'] in ('text MCQ', 'clinical vignette'):
            query = c['question']
            desc = ''
        else:
            desc = descs.get(c['case_id'], '')
            assert desc, f"missing/empty description for {c['case_id']}"
            query = desc + ' What is the most likely diagnosis for this ophthalmic image?'
        queries.append(dict(case_id=c['case_id'], modality=c['modality'],
                            disease_class=c['disease_class'],
                            ground_truth=c['ground_truth'],
                            pilot_included=c['pilot_included'],
                            description=desc, query=query))
    assert len(queries) == 135, len(queries)
    Path(out_path).write_text(json.dumps(queries, indent=2, ensure_ascii=False))
    print(f'Wrote {out_path}: {len(queries)} queries '
          f'({sum(1 for q in queries if q["description"])} with descriptions)')
    print('Sample image query:', queries[0]['query'][:300])

if __name__ == '__main__':
    main()
