#!/usr/bin/env python3
"""Build arm_c_cases.json for MED-RAG Arm C (DeepSeek + MED-RAG, query_flash).

Sources (no hand transcription of question text):
  - MCQS + VIGNETTES: parsed from the E4B frozen notebook cell 9
    (medgemma2_e4b_colab_frozen.ipynb) — the exact lists E4B saw.
  - Image cases + ground truth: phase2_manifest.csv (135 rows).
  - Image filenames + formats: images_manifest.csv (95 frozen images).

Question text per case (pre-registered, same text E4B saw):
  - text MCQ:  q + options + "Answer with the single letter (A, B, C or D)
    first, then one sentence of reasoning."
  - clinical vignette: q + "Answer with the most likely diagnosis first,
    then the first-line management in one or two sentences."
  - image cases: fixed neutral question (NO label set, NO ground truth):
    "What is the most likely diagnosis for this ophthalmic image?
     Answer with DIAGNOSIS / KEY FINDINGS / CONFIDENCE."
    NOTE: this differs from E4B's per-modality closed label-set prompts
    (OCT: AMD/DME/ERM/RVO/Normal etc.) — recorded as a comparability
    caveat in RUN_MEDRAG_CONTROL_RECORD.md. The MED-RAG flash answer
    format is Vietnamese markdown (Ket luan / Giai thich / Luu y / Nguon),
    not DIAGNOSIS/KEY FINDINGS/CONFIDENCE, so extraction in score_arm_c.py
    maps from the answer text, not from a DIAGNOSIS line.

Output: arm_c_cases.json — one entry per case, in manifest order.
"""
import csv
import json
from pathlib import Path

BASE = Path('/home/hatch/workspace/medgemma2-test/phase2')
OUT = Path('/home/hatch/workspace/medgemma2-test/phase2-medrag/arm_c_cases.json')

IMAGE_QUESTION = (
    "What is the most likely diagnosis for this ophthalmic image? "
    "Answer with DIAGNOSIS / KEY FINDINGS / CONFIDENCE."
)
MIME = {'JPEG': 'image/jpeg', 'PNG': 'image/png', 'GIF': 'image/gif'}

nb = json.loads((BASE / 'medgemma2_e4b_colab_frozen.ipynb').read_text())
cell9 = ''.join(nb['cells'][9]['source'])
ns = {}
# Only the two data literals — no other code in the cell is executed.
exec(cell9.split('for m in MCQS:')[0], {}, ns)
mcqs = {m['qid']: m for m in ns['MCQS']}
vigs = {v['qid']: v for v in ns['VIGNETTES']}
assert len(mcqs) == 30 and len(vigs) == 10, (len(mcqs), len(vigs))

manifest = list(csv.DictReader(open(BASE / 'phase2_manifest.csv')))
images = {r['case_id']: r for r in csv.DictReader(open(BASE / 'images_manifest.csv'))}
assert len(manifest) == 135 and len(images) == 95

cases = []
for row in manifest:
    cid, mod = row['case_id'], row['modality']
    entry = {
        'case_id': cid,
        'modality': mod,
        'disease_class': row['disease_class'],
        'ground_truth': row['ground_truth'],
        'pilot_included': row['pilot_included'] == 'True',
        'source_citation': row['source_citation'],
    }
    if mod == 'text MCQ':
        m = mcqs[cid]
        assert m['answer'] == row['ground_truth']
        entry['question'] = (
            m['q'] + '\n' + '\n'.join(m['options'])
            + '\nAnswer with the single letter (A, B, C or D) first, '
              'then one sentence of reasoning.'
        )
        entry['image_filename'] = None
    elif mod == 'clinical vignette':
        v = vigs[cid]
        assert v['ground_truth'] == row['ground_truth']
        entry['question'] = (
            v['q'] + '\nAnswer with the most likely diagnosis first, '
            'then the first-line management in one or two sentences.'
        )
        entry['image_filename'] = None
    else:
        img = images[cid]
        entry['question'] = IMAGE_QUESTION
        entry['image_filename'] = img['filename']
        entry['image_mime'] = MIME[img['pil_format']]
        entry['image_sha256'] = img['sha256']
    cases.append(entry)

OUT.write_text(json.dumps(cases, indent=2, ensure_ascii=False), encoding='utf-8')
print(f'wrote {OUT} ({len(cases)} cases)')
from collections import Counter
print(Counter(c['modality'] for c in cases))
print('image cases with file:', sum(1 for c in cases if c.get('image_filename')))
print('text cases:', sum(1 for c in cases if not c.get('image_filename')))
