#!/usr/bin/env python3
"""Build Arm B Step 3 script: E4B final diagnosis, arms B and B0, one Colab run.

Inputs (all built by earlier steps):
  arm_b_cases.json                  — 135 cases, verbatim questions
  <step1_descriptions.json>         — E4B Step-1 descriptions (95 image cases)
  <retrieval.json>                  — Step-2 retrieval (uploaded to remote-storage;
                                      its URL is passed in, the script downloads it)

Usage:
  python3 build_arm_b_step3.py <step1.json> <retrieval.json> <retrieval_url> [retrieval_sha256]

Output: medgemma2_armb_step3_diagnose.py — runnable with:
  colab exec -s <session> -f medgemma2_armb_step3_diagnose.py --timeout 0
(or a fresh `colab run --gpu T4 --timeout 0 --session <name> --keep`.)

Prompts (pre-registered in RUN_MEDRAG_ARM_B_RECORD.md):
- Evidence block: "RETRIEVED EVIDENCE FROM MEDICAL TEXTBOOKS — use only passages
  relevant to this case; ignore irrelevant ones:\n<chunks>" where each chunk is
  truncated to its first 1000 characters (truncation applied HERE, at build
  time, and recorded in the output). No chunks -> "(No relevant textbook
  passages were retrieved for this case.)"
- Arm B image: evidence block + description block + ORIGINAL per-modality
  prompt from the E4B frozen run (cell 8 PROMPTS, verbatim).
- B0 image: description block + original modality prompt, NO evidence.
- Arm B text: evidence block + frozen text prompt (MCQ / vignette, verbatim).
- B0 text: frozen text prompt verbatim (= Arm A, re-run to keep B0 measured).
think: False, temp 0, num_predict 300 (150 MCQ). Per-case try/except +
incremental checkpoint after every case.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

BASE = Path('/home/hatch/workspace/medgemma2-test/phase2-medrag')
NB = Path('/home/hatch/workspace/medgemma2-test/phase2/medgemma2_e4b_colab_frozen.ipynb')

CHUNK_TRUNC = 1000  # chars per chunk, pre-registered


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
    step1_path, retrieval_path, retrieval_url = sys.argv[1:4]
    retrieval_sha256 = sys.argv[4] if len(sys.argv) > 4 else ''
    step1 = json.loads(Path(step1_path).read_text())
    retrieval = json.loads(Path(retrieval_path).read_text())
    cases = json.loads((BASE / 'arm_b_cases.json').read_text())
    assert len(cases) == 135
    assert len(step1['descriptions']) == 95, len(step1['descriptions'])
    assert len(retrieval['results']) == 135, len(retrieval['results'])

    descs = {d['case_id']: d.get('description', '').strip()
             for d in step1['descriptions']}
    assert all(descs.values()), 'empty description in Step 1 output'

    # Truncate chunks NOW (build time) so the runtime file is small and the
    # rule is auditable from the uploaded file itself.
    retr = {}
    n_chunks = 0
    for r in retrieval['results']:
        kept = []
        for ch in r.get('chunks', []):
            text = (ch.get('text') or '')[:CHUNK_TRUNC]
            kept.append({'chunk_id': ch.get('chunk_id'), 'title': ch.get('title'),
                         'publication_year': ch.get('publication_year'),
                         'text': text})
            n_chunks += 1
        retr[r['case_id']] = {
            'n_retrieved': r.get('n_retrieved', len(kept)),
            'no_relevant': bool(r.get('no_relevant', False)),
            'relevance_gate_triggered': bool(r.get('relevance_gate_triggered', False)),
            'chunks': kept,
        }
    print(f'Retrieval: {len(retr)} cases, {n_chunks} chunks kept '
          f'(truncated to {CHUNK_TRUNC} chars each), '
          f"no_relevant: {sum(1 for v in retr.values() if v['no_relevant'])}")
    retr_path = BASE / 'arm_b_retrieval_truncated.json'
    retr_path.write_text(json.dumps({'chunk_trunc_chars': CHUNK_TRUNC,
                                     'retrieval': retr}, indent=2, ensure_ascii=False))
    print(f'Wrote {retr_path} ({retr_path.stat().st_size/1e6:.2f} MB) — upload to '
          f'remote-storage and pass its URL as the retrieval_url arg on re-run '
          f'if you want the script to fetch it; this build embeds the URL given.')

    PROMPTS = get_assign(8, 'PROMPTS')
    MCQS = get_assign(9, 'MCQS')
    VIGNETTES = get_assign(9, 'VIGNETTES')
    mcq_prompt = {m['qid']: (m['q'] + '\n' + '\n'.join(m['options']) +
                             '\nAnswer with the single letter (A, B, C or D) first, '
                             'then one sentence of reasoning.') for m in MCQS}
    vig_prompt = {v['qid']: (v['q'] + '\nAnswer with the most likely diagnosis first, '
                             'then the first-line management in one or two sentences.')
                  for v in VIGNETTES}

    # Text prompts (frozen, verbatim) for embedding in the script.
    text_prompts = {}
    for c in cases:
        if c['modality'] == 'text MCQ':
            text_prompts[c['case_id']] = mcq_prompt[c['case_id']]
        elif c['modality'] == 'clinical vignette':
            text_prompts[c['case_id']] = vig_prompt[c['case_id']]

    zip_url = ('https://muse.ai/files/1466155569907516/1842703166935409/'
               'rtl30lqcloutym8b4j9pm152/medgemma2-phase2-images.zip')
    zip_sha256 = '57beef38a51e5e64f0352cb5f33c1a983ba2c4150f8d39fce04bac26f9c7a9b4'

    # Image cases: filename map from the frozen manifest (inside the zip at
    # runtime); the script resolves local paths the same way Step 1 did.
    # Only case metadata is embedded here; images come from the zip.
    img_cases = [dict(case_id=c['case_id'], modality=c['modality'],
                      disease_class=c['disease_class'],
                      ground_truth=c['ground_truth'],
                      pilot_included=c['pilot_included'])
                 for c in cases if c['modality'] not in ('text MCQ', 'clinical vignette')]
    assert len(img_cases) == 95

    script = '''#!/usr/bin/env python3
# Arm B Step 3 — E4B final diagnosis, arms B (image/description + retrieved
# evidence) and B0 (image/description only), one Colab run.
# Pre-registered in RUN_MEDRAG_ARM_B_RECORD.md. think: False, temp 0,
# num_predict 300 (150 MCQ). Retrieval JSON downloaded from remote-storage
# (chunks pre-truncated to 1000 chars at build time).
import subprocess, sys
print("== 0 — GPU / RAM ==")
subprocess.run(['nvidia-smi'], check=False)
subprocess.run(['free', '-h'], check=False)
import torch
print('torch', torch.__version__, '| cuda:', torch.cuda.is_available())
try:
    print('GPU count:', torch.cuda.device_count())
    print(' GPU 0:', torch.cuda.get_device_name(0))
except Exception as _e:
    print('GPU device query failed (non-fatal):', _e)

print("== 1 — Install Ollama (zstd first) ==")
subprocess.run('apt-get update -qq && apt-get install -y -qq zstd', shell=True, check=True)
subprocess.run('curl -fsSL https://ollama.com/install.sh | sh', shell=True, check=True)
subprocess.run(['ollama', '--version'], check=False)

print("== 2 — Start Ollama server ==")
import time, requests
subprocess.Popen(['ollama', 'serve'], stdout=open('/tmp/ollama.log', 'w'),
                 stderr=subprocess.STDOUT, start_new_session=True)
for i in range(30):
    try:
        r = requests.get('http://localhost:11434/api/tags', timeout=2)
        print('Ollama up:', r.status_code); break
    except Exception:
        time.sleep(2)
else:
    print('Ollama did NOT start'); print(open('/tmp/ollama.log').read()[-2000:]); sys.exit(1)

print("== 3 — Pull medgemma2 (E4B) ==")
subprocess.run(['ollama', 'pull', 'medgemma2'], check=True)
subprocess.run(['ollama', 'list'], check=False)

print("== 4 — Frozen images zip ==")
import csv, hashlib, urllib.request, zipfile
from pathlib import Path
from PIL import Image
IMAGES_ZIP_URL = __ZIP_URL__
IMAGES_ZIP_SHA256 = __ZIP_SHA256__
WORK = Path('/content')
IMG_DIR = WORK / 'images'
_zip_path = WORK / 'medgemma2-phase2-images.zip'
if not _zip_path.exists():
    print('Downloading frozen image zip (39 MB) ...')
    urllib.request.urlretrieve(IMAGES_ZIP_URL, _zip_path)
_data = _zip_path.read_bytes()
assert hashlib.sha256(_data).hexdigest() == IMAGES_ZIP_SHA256, 'zip sha256 mismatch'
print(f'zip OK ({len(_data)/1e6:.1f} MB, sha256 verified)')
with zipfile.ZipFile(_zip_path) as _zf:
    _zf.extractall(WORK)
_frozen = {}
with open(WORK / 'images_manifest.csv', newline='', encoding='utf-8') as _f:
    for _rec in csv.DictReader(_f):
        _frozen[_rec['case_id']] = _rec

print("== 5 — Retrieval JSON (chunks pre-truncated to 1000 chars) ==")
RETR_URL = __RETR_URL__
RETR_SHA256 = __RETR_SHA256__
_retr_path = WORK / 'arm_b_retrieval_truncated.json'
if not _retr_path.exists():
    print('Downloading retrieval JSON ...')
    urllib.request.urlretrieve(RETR_URL, _retr_path)
if RETR_SHA256:
    _rd = _retr_path.read_bytes()
    assert hashlib.sha256(_rd).hexdigest() == RETR_SHA256, 'retrieval sha256 mismatch'
    print('retrieval sha256 verified')
_retr = json.loads(_retr_path.read_text())
assert _retr['chunk_trunc_chars'] == 1000
RETR = _retr['retrieval']
print(f"retrieval loaded: {len(RETR)} cases")

CASES = __CASES_JSON__
DESCS = __DESCS_JSON__
TEXT_PROMPTS = __TEXT_PROMPTS_JSON__
PROMPTS = __PROMPTS_JSON__

failed = []
for c in CASES:
    if c['modality'] in ('text MCQ', 'clinical vignette'):
        continue
    _rec = _frozen.get(c['case_id'])
    if _rec is None:
        failed.append(c['case_id']); continue
    _p = IMG_DIR / _rec['filename']
    try:
        _d = _p.read_bytes()
        assert hashlib.sha256(_d).hexdigest() == _rec['sha256'], 'sha256 mismatch'
        _im = Image.open(_p); _im.load()
        c['local_path'] = str(_p)
    except Exception as _e:
        print(f"{c['case_id']}: frozen validation failed: {_e}")
        failed.append(c['case_id'])
print(f"Frozen images OK: {len([c for c in CASES if c['modality'] not in ('text MCQ','clinical vignette')])-len(failed)}/95; missing: {failed}")

print("== 6 — Ollama helper (think: False) ==")
import base64, json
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

ans, dt = ask('What is 2+2? Answer with the number only.', num_predict=10)
print(f'smoke test ({dt:.1f}s):', ans)
assert ans, 'smoke test returned empty'

def evidence_block(case_id):
    r = RETR.get(case_id, {})
    chunks = r.get('chunks', [])
    if not chunks:
        return '(No relevant textbook passages were retrieved for this case.)'
    parts = []
    for ch in chunks:
        parts.append(f"[{ch['chunk_id']}] ({ch.get('title')}, "
                     f"{ch.get('publication_year') or 'year unknown'}):\\n{ch['text']}")
    return '\\n\\n'.join(parts)

def run_arm(arm):
    # arm 'B': evidence + description; arm 'B0': description only.
    out_rows = []
    for c in CASES:
        cid = c['case_id']
        mod = c['modality']
        if mod in ('text MCQ', 'clinical vignette'):
            base = TEXT_PROMPTS[cid]
            n_pred = 150 if mod == 'text MCQ' else 300
            if arm == 'B':
                prompt = ('RETRIEVED EVIDENCE FROM MEDICAL TEXTBOOKS — use only passages '
                          'relevant to this case; ignore irrelevant ones:\\n' +
                          evidence_block(cid) + '\\n\\n' + base)
            else:
                prompt = base
            img = None
        else:
            if cid in failed:
                out_rows.append(dict(case_id=cid, modality=mod, disease_class=c['disease_class'],
                                     pilot_included=bool(c['pilot_included']),
                                     ground_truth=c['ground_truth'], model_answer='',
                                     correct='', raw_output='FROZEN DATASET MISSING',
                                     latency_s=0, description=DESCS.get(cid, ''),
                                     n_retrieved=0, no_relevant=True))
                continue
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
            img = c['local_path']
            n_pred = 300
        try:
            raw, dt = ask(prompt, image_path=img, num_predict=n_pred)
        except Exception as e:
            print(f"{cid} [{arm}]: ASK FAILED: {e}")
            raw, dt = '', 0.0
        r = RETR.get(cid, {})
        out_rows.append(dict(case_id=cid, modality=mod, disease_class=c['disease_class'],
                             pilot_included=bool(c['pilot_included']),
                             ground_truth=c['ground_truth'], model_answer='',
                             correct='', raw_output=raw, latency_s=round(dt, 1),
                             description=DESCS.get(cid, ''),
                             n_retrieved=r.get('n_retrieved', 0),
                             no_relevant=bool(r.get('no_relevant', False))))
        print(f"[{arm}] {cid} [{dt:.0f}s] {raw[:160]!r}")
    return out_rows

OUT = Path('/content/results')
OUT.mkdir(parents=True, exist_ok=True)
PARTIAL = OUT / 'medgemma2_armb_step3_partial.json'
for arm in ('B0', 'B'):
    print(f"\\n== 7 — Arm {arm} ==")
    rows = run_arm(arm)
    PARTIAL.write_text(json.dumps({'arm': arm, 'n_cases': len(rows), 'results': rows},
                                   indent=2, ensure_ascii=False))
    (OUT / f'medgemma2_armb_step3_{arm.lower()}.json').write_text(json.dumps(
        {'model': 'medgemma2-e4b-ollama-colab', 'arm': arm,
         'step': 'step3-final-diagnosis', 'n_cases': len(rows),
         'results': rows}, indent=2, ensure_ascii=False))
    with open(OUT / f'medgemma2_armb_step3_{arm.lower()}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class', 'pilot_included',
                                          'ground_truth', 'model_answer', 'correct', 'raw_output',
                                          'latency_s', 'description', 'n_retrieved', 'no_relevant'])
        w.writeheader(); w.writerows(rows)
    lat = [r['latency_s'] for r in rows if r['latency_s']]
    print(f"Arm {arm} done: {len(rows)} rows, empty raw: "
          f"{sum(1 for r in rows if not r['raw_output'].strip())}, "
          f"latency mean {sum(lat)/len(lat):.1f}s")
print('Saved:', sorted(str(p) for p in OUT.glob('medgemma2_armb_step3_*')))
'''

    script = script.replace('__ZIP_URL__', repr(zip_url))
    script = script.replace('__ZIP_SHA256__', repr(zip_sha256))
    script = script.replace('__RETR_URL__', repr(retrieval_url))
    script = script.replace('__RETR_SHA256__', repr(retrieval_sha256))
    # repr, NOT json.dumps: JSON true/false/null is invalid Python when embedded in a .py script
    script = script.replace('__CASES_JSON__', repr(cases))
    script = script.replace('__DESCS_JSON__', repr(descs))
    script = script.replace('__TEXT_PROMPTS_JSON__', repr(text_prompts))
    script = script.replace('__PROMPTS_JSON__', repr(PROMPTS))
    out = BASE / 'medgemma2_armb_step3_diagnose.py'
    out.write_text(script)
    print(f'Wrote {out} ({len(script)} bytes)')
    import py_compile
    py_compile.compile(str(out), doraise=True)
    print('py_compile OK')


if __name__ == '__main__':
    main()
