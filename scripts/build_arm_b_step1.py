#!/usr/bin/env python3
"""Build Arm B Step 1 script: E4B description-only for the 95 image cases.

Reads CASES from the frozen E4B notebook (ast-parse, no hand transcription)
and writes medgemma2_armb_step1_describe.py — a standalone script runnable
with:  colab run --gpu T4 --timeout 0 --session medgemma2-armb-step1 --keep <script>
"""
import ast
import json
from pathlib import Path

NB = Path('/home/hatch/workspace/medgemma2-test/phase2/medgemma2_e4b_colab_frozen.ipynb')
OUT = Path('/home/hatch/workspace/medgemma2-test/phase2-medrag/medgemma2_armb_step1_describe.py')

nb = json.loads(NB.read_text())
cells = nb['cells']

def get_assign(cell_idx, name):
    src = ''.join(cells[cell_idx]['source'])
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    return ast.literal_eval(node.value)
    raise ValueError(f'{name} not found in cell {cell_idx}')

CASES = get_assign(6, 'CASES')  # cell 6 holds ONLY the 95 image cases
MCQS = get_assign(9, 'MCQS')
VIGNETTES = get_assign(9, 'VIGNETTES')
IMG_CASES = [c for c in CASES if c['modality'] not in ('text MCQ', 'clinical vignette')]
assert len(CASES) == 95 and len(IMG_CASES) == 95, (len(CASES), len(IMG_CASES))
assert len(MCQS) == 30 and len(VIGNETTES) == 10, (len(MCQS), len(VIGNETTES))
print(f'CASES: {len(CASES)} image cases; MCQS: {len(MCQS)}; VIGNETTES: {len(VIGNETTES)}')

# Shared all-135 case list for Step 2/3 (questions verbatim, same as arm_c_cases.json
# except image questions are NOT needed here — Step 2 builds them from descriptions).
ALL = []
for c in CASES:
    ALL.append(dict(case_id=c['case_id'], modality=c['modality'], disease_class=c['disease_class'],
                    ground_truth=c['ground_truth'], pilot_included=bool(c['pilot'])))
for m in MCQS:
    ALL.append(dict(case_id=m['qid'], modality='text MCQ', disease_class=m['topic'],
                    ground_truth=m['answer'], pilot_included=bool(m['pilot']),
                    question=m['q'] + '\n' + '\n'.join(m['options'])))
for v in VIGNETTES:
    ALL.append(dict(case_id=v['qid'], modality='clinical vignette', disease_class=v['topic'],
                    ground_truth=v['ground_truth'], pilot_included=False, question=v['q']))
assert len(ALL) == 135
Path('/home/hatch/workspace/medgemma2-test/phase2-medrag/arm_b_cases.json').write_text(
    json.dumps(ALL, indent=2, ensure_ascii=False))
print('Wrote arm_b_cases.json (135)')

ZIP_URL = 'https://muse.ai/files/1466155569907516/1842703166935409/rtl30lqcloutym8b4j9pm152/medgemma2-phase2-images.zip'
ZIP_SHA256 = '57beef38a51e5e64f0352cb5f33c1a983ba2c4150f8d39fce04bac26f9c7a9b4'

DESC_PROMPT = (
    'You are an ophthalmologist. Describe this ophthalmic image objectively. '
    'Do NOT give a diagnosis. Report: image modality (OCT / fundus photo / slit-lamp / visual field), '
    'anatomy shown, lesion location, morphology, size, borders, colour/reflectivity, '
    'and any other objective findings. Answer with a short paragraph only — '
    'no diagnosis, no DIAGNOSIS: line, no treatment suggestion.'
)

script = '''#!/usr/bin/env python3
# Arm B Step 1 — E4B description-only (Colab Free, GPU T4, Ollama medgemma2 E4B).
# For each of the 95 image cases: image + description-only prompt (ophthalmology-adapted,
# NOT MED-RAG's radiology/RadLex prompt). NO diagnosis is requested.
# Pre-registered in RUN_MEDRAG_ARM_B_RECORD.md. think: False, temp 0, num_predict 300.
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
    print('GPU device query failed (non-fatal, nvidia-smi above is authoritative):', _e)

print("== 1 — Install Ollama (zstd first: installer fails without it) ==")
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

print("== 4 — Frozen images zip (re-uploaded 2026-12-10, expires 2026-12-12 06:01 ICT) ==")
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
print(f'zip OK: {_zip_path} ({len(_data)/1e6:.1f} MB, sha256 verified)')
with zipfile.ZipFile(_zip_path) as _zf:
    _zf.extractall(WORK)
_frozen = {}
with open(WORK / 'images_manifest.csv', newline='', encoding='utf-8') as _f:
    for _rec in csv.DictReader(_f):
        _frozen[_rec['case_id']] = _rec

CASES = __CASES_JSON__

failed = []
for c in CASES:
    _rec = _frozen.get(c['case_id'])
    if _rec is None:
        failed.append(c['case_id']); continue
    _p = IMG_DIR / _rec['filename']
    try:
        _d = _p.read_bytes()
        assert hashlib.sha256(_d).hexdigest() == _rec['sha256'], 'sha256 mismatch'
        _im = Image.open(_p); _im.load()
        assert (_im.width, _im.height) == (int(_rec['width']), int(_rec['height'])), 'dimensions mismatch'
        c['local_path'] = str(_p)
    except Exception as _e:
        print(f"{c['case_id']}: frozen validation failed: {_e}")
        failed.append(c['case_id'])
print(f"Frozen images OK: {len(CASES)-len(failed)}/{len(CASES)}; missing/invalid: {failed}")

print("== 5 — Ollama helper (think: False — same fix as the frozen run) ==")
import base64, json, re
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
assert ans, 'smoke test returned empty — check think=False and the Ollama server'

DESC_PROMPT = __DESC_PROMPT__

print("== 6 — Description-only run: 95 image cases ==")
OUT = Path('/content/results')
OUT.mkdir(parents=True, exist_ok=True)
PARTIAL = OUT / 'medgemma2_armb_step1_descriptions_partial.json'
FINAL = OUT / 'medgemma2_armb_step1_descriptions.json'
descriptions = []
for c in CASES:
    if c['modality'] in ('text MCQ', 'clinical vignette'):
        continue
    if c['case_id'] in failed:
        descriptions.append(dict(case_id=c['case_id'], modality=c['modality'],
                                 disease_class=c['disease_class'], pilot_included=bool(c['pilot']),
                                 ground_truth=c['ground_truth'], description='',
                                 raw_output='FROZEN DATASET MISSING', latency_s=0))
        continue
    try:
        raw, dt = ask(DESC_PROMPT, image_path=c['local_path'])
    except Exception as e:
        print(f"{c['case_id']}: ASK FAILED: {e}")
        raw, dt = '', 0.0
    descriptions.append(dict(case_id=c['case_id'], modality=c['modality'],
                             disease_class=c['disease_class'], pilot_included=bool(c['pilot']),
                             ground_truth=c['ground_truth'], description=raw,
                             raw_output=raw, latency_s=round(dt, 1)))
    PARTIAL.write_text(json.dumps({'model': 'medgemma2-e4b-ollama-colab',
                                   'step': 'step1-description-only',
                                   'n_cases': len(descriptions),
                                   'descriptions': descriptions}, indent=2, ensure_ascii=False))
    print(f"\\n===== {c['case_id']} (GT: {c['ground_truth']}) [{dt:.0f}s] =====")
    print(raw)
FINAL.write_text(json.dumps({'model': 'medgemma2-e4b-ollama-colab',
                             'step': 'step1-description-only',
                             'n_cases': len(descriptions),
                             'descriptions': descriptions}, indent=2, ensure_ascii=False))
lat = [d['latency_s'] for d in descriptions if d['latency_s']]
print(f"\\nStep 1 done: {len(descriptions)} descriptions, "
      f"empty: {sum(1 for d in descriptions if not d['description'].strip())}, "
      f"latency mean {sum(lat)/len(lat):.1f}s median {sorted(lat)[len(lat)//2]:.1f}s max {max(lat):.1f}s")
print('Saved:', FINAL)
'''

script = script.replace('__ZIP_URL__', repr(ZIP_URL))
script = script.replace('__ZIP_SHA256__', repr(ZIP_SHA256))
script = script.replace('__CASES_JSON__', repr(CASES))  # repr, NOT json.dumps: JSON true/false is invalid Python
script = script.replace('__DESC_PROMPT__', repr(DESC_PROMPT))
OUT.write_text(script)
print(f'Wrote {OUT} ({len(script)} bytes)')
import py_compile
py_compile.compile(str(OUT), doraise=True)
print('py_compile OK')
