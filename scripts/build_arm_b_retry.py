#!/usr/bin/env python3
"""Build the Arm B retry script for the (case, arm) pairs that returned
empty raw_output in Step 3 — a single retry with IDENTICAL prompts.

Pre-registration note (written before the retry ran): the empties are
server/model empty returns, not diagnoses — mcq29 in Arm B failed with an
Ollama HTTP 500, and cornea_fungal_03 returned empty in BOTH arms with
different prompts. One retry per pair, in the same Colab session; a pair
still empty after the retry is scored incorrect. The record file reports
both the first-run and after-retry counts.

Usage: python3 build_arm_b_retry.py
Output: medgemma2_armb_step3_retry.py (run with colab exec -s
medgemma2-armb-step1 -f ... --timeout 0; it reads the images zip and
retrieval JSON already present in /content from the Step 3 run).
"""
import ast
import json
from pathlib import Path

BASE = Path('/home/hatch/workspace/medgemma2-test/phase2-medrag')
NB = Path('/home/hatch/workspace/medgemma2-test/phase2/medgemma2_e4b_colab_frozen.ipynb')

RETRY_PAIRS = [
    ('oct_amd_04', 'B'), ('oct_amd_09', 'B'), ('cornea_fungal_03', 'B'),
    ('cornea_bacterial_01', 'B'), ('mcq29', 'B'), ('cornea_fungal_03', 'B0'),
]


def get_assign(cell_idx, name):
    src = ''.join(json.loads(NB.read_text())['cells'][cell_idx]['source'])
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    return ast.literal_eval(node.value)
    raise ValueError(f'{name} not found in cell {cell_idx}')


def main():
    cases = json.loads((BASE / 'arm_b_cases.json').read_text())
    step1 = json.loads((BASE / 'medgemma2_armb_step1_descriptions.json').read_text())
    descs = {d['case_id']: d.get('description', '').strip() for d in step1['descriptions']}
    PROMPTS = get_assign(8, 'PROMPTS')
    MCQS = get_assign(9, 'MCQS')
    VIGNETTES = get_assign(9, 'VIGNETTES')
    text_prompts = {}
    for m in MCQS:
        text_prompts[m['qid']] = (m['q'] + '\n' + '\n'.join(m['options']) +
                                  '\nAnswer with the single letter (A, B, C or D) first, '
                                  'then one sentence of reasoning.')
    for v in VIGNETTES:
        text_prompts[v['qid']] = (v['q'] + '\nAnswer with the most likely diagnosis first, '
                                  'then the first-line management in one or two sentences.')
    by_id = {c['case_id']: c for c in cases}
    targets = []
    for cid, arm in RETRY_PAIRS:
        c = by_id[cid]
        targets.append({'case_id': cid, 'arm': arm, 'modality': c['modality'],
                        'disease_class': c['disease_class'],
                        'ground_truth': c['ground_truth'],
                        'pilot_included': c['pilot_included']})
    script = '''#!/usr/bin/env python3
# Arm B retry — one retry per (case, arm) pair that returned empty raw_output
# in Step 3, with IDENTICAL prompts. Reads /content/images and
# /content/arm_b_retrieval_truncated.json already present in this session.
import subprocess, sys, time, requests
print("== Ollama still up? ==")
try:
    r = requests.get('http://localhost:11434/api/tags', timeout=5)
    print('Ollama tags:', r.status_code)
except Exception as e:
    print('Ollama NOT up — restarting serve'); 
    subprocess.Popen(['ollama', 'serve'], stdout=open('/tmp/ollama2.log', 'w'),
                     stderr=subprocess.STDOUT, start_new_session=True)
    for i in range(30):
        try:
            r = requests.get('http://localhost:11434/api/tags', timeout=2)
            print('Ollama up:', r.status_code); break
        except Exception:
            time.sleep(2)
    else:
        print('Ollama did NOT start'); sys.exit(1)

import base64, csv, hashlib, json
from pathlib import Path
from PIL import Image
WORK = Path('/content')
IMG_DIR = WORK / 'images'
_frozen = {}
with open(WORK / 'images_manifest.csv', newline='', encoding='utf-8') as _f:
    for _rec in csv.DictReader(_f):
        _frozen[_rec['case_id']] = _rec
_retr = json.loads((WORK / 'arm_b_retrieval_truncated.json').read_text())
assert _retr['chunk_trunc_chars'] == 1000
RETR = _retr['retrieval']

CASES = __CASES_JSON__
DESCS = __DESCS_JSON__
TEXT_PROMPTS = __TEXT_PROMPTS_JSON__
PROMPTS = __PROMPTS_JSON__
TARGETS = __TARGETS_JSON__

OLLAMA_URL = 'http://localhost:11434/api/generate'
MODEL = 'medgemma2'
def ask(prompt, image_path=None, num_predict=300):
    payload = {'model': MODEL, 'prompt': prompt, 'stream': False, 'think': False,
               'options': {'temperature': 0, 'num_predict': num_predict}}
    if image_path is not None:
        payload['images'] = [base64.b64encode(open(image_path, 'rb').read()).decode()]
    t0 = time.time()
    r = requests.post(OLLAMA_URL, json=payload, timeout=600)
    r.raise_for_status()
    return r.json()['response'].strip(), time.time() - t0

def evidence_block(case_id):
    r = RETR.get(case_id, {})
    chunks = r.get('chunks', [])
    if not chunks:
        return '(No relevant textbook passages were retrieved for this case.)'
    return '\\n\\n'.join(f"[{ch['chunk_id']}] ({ch.get('title')}, "
                         f"{ch.get('publication_year') or 'year unknown'}):\\n{ch['text']}"
                         for ch in chunks)

OUT = Path('/content/results')
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for t in TARGETS:
    cid, arm, mod = t['case_id'], t['arm'], t['modality']
    if mod in ('text MCQ', 'clinical vignette'):
        base = TEXT_PROMPTS[cid]
        n_pred = 150 if mod == 'text MCQ' else 300
        prompt = ('RETRIEVED EVIDENCE FROM MEDICAL TEXTBOOKS — use only passages '
                  'relevant to this case; ignore irrelevant ones:\\n' +
                  evidence_block(cid) + '\\n\\n' + base) if arm == 'B' else base
        img = None
    else:
        desc = DESCS[cid]
        if arm == 'B':
            prompt = ('RETRIEVED EVIDENCE FROM MEDICAL TEXTBOOKS — use only passages '
                      'relevant to this case; ignore irrelevant ones:\\n' +
                      evidence_block(cid) +
                      '\\n\\nIMAGE DESCRIPTION (objective description of this same image, '
                      'written by the same model):\\n' + desc +
                      '\\n\\n' + PROMPTS[mod])
        else:
            prompt = ('IMAGE DESCRIPTION (objective description of this same image, '
                      'written by the same model):\\n' + desc +
                      '\\n\\n' + PROMPTS[mod])
        _rec = _frozen[cid]
        _p = IMG_DIR / _rec['filename']
        _d = _p.read_bytes()
        assert hashlib.sha256(_d).hexdigest() == _rec['sha256'], 'sha256 mismatch'
        img = str(_p)
        n_pred = 300
    try:
        raw, dt = ask(prompt, image_path=img, num_predict=n_pred)
    except Exception as e:
        print(f"{cid} [{arm}]: RETRY FAILED: {e}")
        raw, dt = '', 0.0
    rows.append(dict(case_id=cid, arm=arm, modality=mod, disease_class=t['disease_class'],
                     pilot_included=bool(t['pilot_included']), ground_truth=t['ground_truth'],
                     raw_output=raw, latency_s=round(dt, 1)))
    print(f"[RETRY {arm}] {cid} [{dt:.0f}s] {raw[:200]!r}")
(OUT / 'medgemma2_armb_step3_retry.json').write_text(json.dumps(
    {'retry': 'one retry per empty (case, arm) pair from Step 3, identical prompts',
     'n_pairs': len(rows), 'results': rows}, indent=2, ensure_ascii=False))
print(f"Retry done: {len(rows)} pairs, still empty: "
      f"{[r['case_id'] + '/' + r['arm'] for r in rows if not r['raw_output'].strip()]}")
'''
    script = script.replace('__CASES_JSON__', repr({c['case_id']: c for c in cases}))
    script = script.replace('__DESCS_JSON__', repr(descs))
    script = script.replace('__TEXT_PROMPTS_JSON__', repr(text_prompts))
    script = script.replace('__PROMPTS_JSON__', repr(PROMPTS))
    script = script.replace('__TARGETS_JSON__', repr(targets))
    out = BASE / 'medgemma2_armb_step3_retry.py'
    out.write_text(script)
    print(f'Wrote {out} ({len(script)} bytes)')
    import py_compile
    py_compile.compile(str(out), doraise=True)
    print('py_compile OK')


if __name__ == '__main__':
    main()
