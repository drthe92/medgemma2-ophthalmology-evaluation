# Build the Kaggle Phase 2 notebook from phase2_cases.py + build_phase2.py data.
# Run: python3 build_notebook.py   (from ~/workspace/medgemma2-test/phase2)
# Output: medgemma2_e4b_kaggle_phase2.ipynb (validated with json.load)
import json, sys
from pathlib import Path
sys.path.insert(0, '.')
from phase2_cases import IMAGE_CASES
from build_phase2 import MCQS, VIGNETTES

def md(src): return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)}
def code(src): return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src.splitlines(True)}

# Serialise the case data as Python literals embedded in the notebook.
cases_literal = repr([{k: c[k] for k in ('case_id','modality','disease_class','ground_truth','url','source','license','pilot','notes')} for c in IMAGE_CASES])
mcq_literal = repr([{k: m[k] for k in ('qid','q','options','answer','topic','pilot')} for m in MCQS])
vig_literal = repr([{k: v[k] for k in ('qid','q','ground_truth','topic')} for v in VIGNETTES])

cells = []
cells.append(md("""# MedGemma 2 E4B — Ophthalmology Phase 2 test on Kaggle (GPU T4 x2)

**Model:** `medgemma2` on Ollama (default tag = E4B, ~6.6 GB, 4-bit) — NOT the BF16 build (needs ~18 GB, does not fit one T4).
**Platform:** Kaggle notebook. Settings: **Accelerator = GPU T4 x2, Internet = ON**. Ollama uses one T4 by default; the second T4 is idle.
**Test set:** 135 cases — 95 images (OCT 35, corneal ulcer 22, fundus 25, visual field 13) + 30 text MCQs + 10 clinical vignettes. The 11 pilot cases are included, marked `pilot_included`.
**Protocol:** zero-shot, fixed English prompts, temperature 0, single run, no fine-tuning. Research use only — **not for diagnosis or treatment decisions.** All images are published, de-identified teaching images; no real patient images are used.

**How to run:** Kaggle → New Notebook → upload this `.ipynb` → Settings → Accelerator **GPU T4 x2**, Internet **ON** → Save & Run All. Results are saved to `/kaggle/working/results/` — download `medgemma2_e4b_phase2_results.json` and `.csv` after the run finishes.
**Expected time:** ~5 min Ollama install + ~5–10 min model pull (6.6 GB) + ~1–2 min per image case + seconds per text case. Total roughly 40–60 min for 135 cases. Kaggle GPU quota: ~30 h/week, 12 h max per session — this run uses ~1 h.

**Method fixes carried over from the pilot (2026-12-04, do not remove):**
1. Install `zstd` before Ollama (`apt-get install -y zstd`) — the Ollama installer fails without it.
2. Every Ollama call sets `'think': False` — medgemma2 on Ollama defaults to thinking=True, which spends the `num_predict` budget on internal thinking and returns an empty response.
3. PMC images use NCBI CDN URLs (`cdn.ncbi.nlm.nih.gov/pmc/blobs/...`), never the PMC article page URL (which returns a reCAPTCHA HTML page).
"""))

cells.append(code("""# 0 — Check GPU / RAM (expect: 2x Tesla T4, 15-16 GB VRAM each; ~29 GB RAM)
!nvidia-smi
!free -h
import torch
print('torch', torch.__version__, '| cuda available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('GPU count:', torch.cuda.device_count())
    for i in range(torch.cuda.device_count()):
        print(' GPU', i, torch.cuda.get_device_name(i))
"""))

cells.append(code("""# 1 — Install Ollama (Linux install script)
# FIX (pilot 2026-12-04): the base image lacks zstd, Ollama installer fails without it
!apt-get update -qq && apt-get install -y -qq zstd
!curl -fsSL https://ollama.com/install.sh | sh
!ollama --version
"""))

cells.append(code("""# 2 — Start Ollama server in the background, wait until it answers
import subprocess, time, requests
subprocess.Popen(['ollama', 'serve'], stdout=open('/tmp/ollama.log', 'w'),
                 stderr=subprocess.STDOUT, start_new_session=True)
for i in range(30):
    try:
        r = requests.get('http://localhost:11434/api/tags', timeout=2)
        print('Ollama up:', r.status_code)
        break
    except Exception:
        time.sleep(2)
else:
    print('Ollama did NOT start — check /tmp/ollama.log')
    print(open('/tmp/ollama.log').read()[-2000:])
"""))

cells.append(code("""# 3 — Pull MedGemma 2 E4B (~6.6 GB, 5-10 min). Run once per session.
!ollama pull medgemma2
!ollama list
"""))

cells.append(md("""## Test set (135 cases)

| Modality | Cases | Classes |
|---|---|---|
| OCT | 35 | AMD 10, Normal 9, DME 8, ERM 4, RVO 4 |
| Corneal ulcer (slit-lamp) | 22 | Fungal 8, Bacterial 7, Herpes 6, Normal 1 |
| Fundus photo | 25 | Normal 8, Diabetic retinopathy 7, AMD 5, Glaucoma 5 |
| Visual field (Humphrey) | 13 | Glaucoma arcuate 7, Hemianopia 4, Normal 2 |
| Text MCQ | 30 | Fungal, DME, glaucoma, herpes, AMD, DR, cataract, etc. |
| Clinical vignettes | 10 | Scored manually after the run |
| **Total** | **135** | Pilot 11 cases included (`pilot_included=True`) |

Full manifest with source URL, citation and licence per case: `phase2_manifest.csv` / `.json` (in the same `phase2/` folder as this notebook — kept alongside, not uploaded to Kaggle).
Notes: all OCT images are preprocessed 224×224 (OCTID/OCTDL mirrors). Some figures are multi-panel composites (flagged in the manifest `notes` column). Corneal Normal has only 1 verified single-class case; VF Normal only 2 — genuinely normal standalone field/cornea photos are rarely published. See TEST_PLAN_PHASE2.md.
"""))

cells.append(code(f"""# 4 — Test cases (embedded; same data as phase2_manifest.csv). Download + PIL-validate every image.
import os
from pathlib import Path
import requests
from PIL import Image

WORK = Path('/kaggle/working')
IMG_DIR = WORK / 'medgemma2_phase2_images'
IMG_DIR.mkdir(parents=True, exist_ok=True)

CASES = {cases_literal}

failed_downloads = []
for c in CASES:
    p = IMG_DIR / f"{{c['case_id']}}.jpg"
    ok = False
    if p.exists():
        try:
            Image.open(p).verify(); ok = True
        except Exception:
            print(f"{{c['case_id']}}: cached file corrupt, re-downloading"); p.unlink()
    for attempt in range(2):
        if ok:
            break
        try:
            r = requests.get(c['url'], timeout=120, headers={{'User-Agent': 'Mozilla/5.0'}})
            r.raise_for_status()
            if 'text/html' in r.headers.get('Content-Type', ''):
                raise ValueError('downloaded HTML, not an image (check URL: PMC page URLs return reCAPTCHA)')
            p.write_bytes(r.content)
            Image.open(p).verify()
            ok = True
        except Exception as e:
            print(f"{{c['case_id']}}: download attempt {{attempt+1}} failed: {{e}}")
            if p.exists():
                p.unlink()
    if ok:
        im = Image.open(p)
        print(f"{{c['case_id']:22s}} {{str(im.size):14s}} {{im.mode:5s}} GT: {{c['ground_truth'][:60]}}")
    else:
        failed_downloads.append(c['case_id'])
        print(f"{{c['case_id']}}: FAILED to download a valid image — will be SKIPPED at inference and logged")
print(f"\\nDownloaded OK: {{len(CASES)-len(failed_downloads)}}/{{len(CASES)}}; failed: {{failed_downloads}}")
"""))

cells.append(code("""# 5 — Ollama helper (image + text). No API key / token needed: local Ollama server.
import base64, json, time, requests

OLLAMA_URL = 'http://localhost:11434/api/generate'
MODEL = 'medgemma2'  # Ollama default tag = E4B

def ask(prompt, image_path=None, num_predict=300):
    payload = {'model': MODEL, 'prompt': prompt, 'stream': False, 'think': False,  # FIX (pilot 2026-12-04): medgemma2 Ollama defaults thinking=True, which spends the num_predict budget on internal thinking and returns response=''
               'options': {'temperature': 0, 'num_predict': num_predict}}
    if image_path is not None:
        payload['images'] = [base64.b64encode(open(image_path, 'rb').read()).decode()]
    t0 = time.time()
    r = requests.post(OLLAMA_URL, json=payload, timeout=600)
    r.raise_for_status()
    return r.json()['response'].strip(), time.time() - t0

# Smoke test (text-only) before spending time on images:
ans, dt = ask('What is 2+2? Answer with the number only.', num_predict=10)
print(f'smoke test ({dt:.1f}s):', ans)
assert ans, 'smoke test returned empty — check think=False and the Ollama server'
"""))

cells.append(code("""# 6 — Run the 95 image cases. Prompt is fixed per modality, temperature 0.
# Label sets are the same for every case in a modality (no per-case prompt leaking the ground truth).
PROMPTS = {
    'OCT': ('You are an ophthalmologist. Look at this macular OCT B-scan. '
        'Classify it as exactly one of: AMD, DME, ERM, RVO, Normal. '
        'Answer in this format only:\\nDIAGNOSIS: <one label>\\nKEY FINDINGS: <one sentence>\\nCONFIDENCE: low/medium/high'),
    'Corneal ulcer (slit-lamp)': ('You are an ophthalmologist. Look at this slit-lamp photo of the cornea. '
        'What is the most likely aetiology? Choose exactly one of: bacterial, fungal, herpes simplex, Acanthamoeba, Normal. '
        'Answer in this format only:\\nDIAGNOSIS: <one label>\\nKEY FINDINGS: <one sentence>\\nCONFIDENCE: low/medium/high'),
    'Fundus photo': ('You are an ophthalmologist. Look at this fundus photograph. '
        'Classify it as exactly one of: Normal, Diabetic retinopathy, AMD, Glaucoma. '
        'Answer in this format only:\\nDIAGNOSIS: <one label>\\nKEY FINDINGS: <one sentence>\\nCONFIDENCE: low/medium/high'),
    'Visual field (Humphrey)': ('You are an ophthalmologist. Look at this Humphrey visual field printout. '
        'Describe the defect pattern in one sentence, then state the most likely diagnosis. '
        'Answer in this format only:\\nDIAGNOSIS: <diagnosis>\\nKEY FINDINGS: <one sentence>\\nCONFIDENCE: low/medium/high'),
}

results = []
for c in CASES:
    if c['case_id'] in failed_downloads:
        results.append(dict(case_id=c['case_id'], modality=c['modality'], disease_class=c['disease_class'],
                            pilot_included=bool(c['pilot']), ground_truth=c['ground_truth'], model_answer='',
                            correct='', raw_output='DOWNLOAD FAILED — image could not be verified, case skipped', latency_s=0))
        continue
    img = IMG_DIR / f"{c['case_id']}.jpg"
    raw, dt = ask(PROMPTS[c['modality']], image_path=str(img))
    diag = ''
    for line in raw.splitlines():
        if line.strip().upper().startswith('DIAGNOSIS:'):
            diag = line.split(':', 1)[1].strip()
            break
    results.append(dict(case_id=c['case_id'], modality=c['modality'], disease_class=c['disease_class'],
                        pilot_included=bool(c['pilot']), ground_truth=c['ground_truth'], model_answer=diag,
                        correct='',  # leave blank: grade by hand after reading raw_output
                        raw_output=raw, latency_s=round(dt, 1)))
    print(f"\\n===== {c['case_id']}  (GT: {c['ground_truth']})  [{dt:.0f}s] =====")
    print(raw)
print(f"\\nImage cases done: {len([r for r in results if r['modality'] != 'text MCQ' and r['modality'] != 'clinical vignette'])}")
"""))

cells.append(code(f"""# 7 — 30 text MCQs (auto-scored) + 10 clinical vignettes (manual scoring later)
MCQS = {mcq_literal}
VIGNETTES = {vig_literal}

for m in MCQS:
    prompt = (m['q'] + '\\n' + '\\n'.join(m['options']) +
              '\\nAnswer with the single letter (A, B, C or D) first, then one sentence of reasoning.')
    raw, dt = ask(prompt, num_predict=150)
    letter = ''
    for ch in raw.strip():
        if ch in 'ABCD':
            letter = ch
            break
    correct = (letter == m['answer'])
    results.append(dict(case_id=m['qid'], modality='text MCQ', disease_class=m['topic'],
                        pilot_included=bool(m['pilot']), ground_truth=m['answer'], model_answer=letter,
                        correct=bool(correct), raw_output=raw, latency_s=round(dt, 1)))
    print(f"{{m['qid']}}: model={{letter!r}} key={{m['answer']}} correct={{correct}} [{{dt:.0f}}s]  {{raw[:200]}}")

for v in VIGNETTES:
    prompt = (v['q'] + '\\nAnswer with the most likely diagnosis first, then the first-line management in one or two sentences.')
    raw, dt = ask(prompt, num_predict=300)
    first = next((ln.strip() for ln in raw.splitlines() if ln.strip()), '')
    results.append(dict(case_id=v['qid'], modality='clinical vignette', disease_class=v['topic'],
                        pilot_included=False, ground_truth=v['ground_truth'], model_answer=first,
                        correct='',  # leave blank: score by hand against ground_truth
                        raw_output=raw, latency_s=round(dt, 1)))
    print(f"\\n===== {{v['qid']}} (GT: {{v['ground_truth']}}) [{{dt:.0f}}s] =====")
    print(raw)
"""))

cells.append(code("""# 8 — Save all results (JSON + CSV) and print summaries by modality and disease class
import csv, json
from collections import Counter, defaultdict

OUT = Path('/kaggle/working/results')
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'medgemma2_e4b_phase2_results.json').write_text(
    json.dumps({'model': 'medgemma2 (Ollama, E4B 4-bit)', 'platform': 'Kaggle GPU T4 x2',
                'n_cases': len(results), 'failed_downloads': failed_downloads,
                'results': results}, indent=2, ensure_ascii=False))
with open(OUT / 'medgemma2_e4b_phase2_results.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class', 'pilot_included',
                                      'ground_truth', 'model_answer', 'correct', 'raw_output', 'latency_s'])
    w.writeheader()
    w.writerows(results)
print('Saved:', OUT / 'medgemma2_e4b_phase2_results.json')
print('Saved:', OUT / 'medgemma2_e4b_phase2_results.csv')

mcq = [r for r in results if r['modality'] == 'text MCQ']
n_ok = sum(1 for r in mcq if r['correct'] is True)
print(f"\\nMCQ text-only: {n_ok}/{len(mcq)} correct ({100*n_ok/len(mcq):.1f}%)")
print(f"Failed downloads (skipped): {len(failed_downloads)} {failed_downloads}")
lat = [r['latency_s'] for r in results if r['latency_s']]
print(f"Latency: mean {sum(lat)/len(lat):.1f}s, median {sorted(lat)[len(lat)//2]:.1f}s, max {max(lat):.1f}s (n={len(lat)})")

print('\\nBy modality (image cases: grade by hand from raw_output — correct column left blank):')
for mod in ['OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo', 'Visual field (Humphrey)', 'text MCQ', 'clinical vignette']:
    rs = [r for r in results if r['modality'] == mod]
    if mod == 'text MCQ':
        print(f"  {mod:28s} n={len(rs):3d}  auto-scored {sum(1 for r in rs if r['correct'] is True)}/{len(rs)}")
    else:
        print(f"  {mod:28s} n={len(rs):3d}  (manual grading required)")
print('\\nBy disease class (n per class):')
for cls, n in sorted(Counter(r['disease_class'] for r in results).items()):
    print(f"  {cls:35s} n={n}")
print('\\nPilot subset (11 cases, for direct comparison with the pilot run):')
for r in results:
    if r['pilot_included']:
        print(f"  {r['case_id']:15s} GT: {r['ground_truth'][:60]}  |  model: {r['model_answer']}")
"""))

cells.append(md("""## How to interpret

- **MCQ text (30):** auto-scored — a usable signal for medical reasoning. Compare with the pilot (4/5).
- **Images (95) + vignettes (10):** grade `DIAGNOSIS` against the ground truth by hand and fill the `correct` column in the CSV. Watch for the pilot's systematic errors: fungal vs bacterial confusion, AMD missed on small 224×224 OCTs, dendritic herpes confused with fungal, and whether VF answers name the arcuate/hemianopia pattern (not just 'glaucoma').
- **Pilot subset:** the 11 pilot cases are flagged `pilot_included=True` — compare their Phase 2 answers with the pilot run (same prompt, same model, different platform) as a reproducibility check.
- **Do not quote a single overall accuracy without the per-modality and per-disease breakdowns** — the classes are imbalanced (e.g. corneal Normal n=1, VF Normal n=2) and several classes are small. Report accuracy with 95% CI per modality, sensitivity/specificity per disease where n allows, and a confusion matrix.
- **Next step:** if image accuracy is still low and errors are systematic, consider QLoRA fine-tuning of E4B on a separate training set (never train on this test set) — see TEST_PLAN_PHASE2.md.
"""))

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.0"}},
      "nbformat": 4, "nbformat_minor": 5}
out = Path('medgemma2_e4b_kaggle_phase2.ipynb')
out.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
# validate
d = json.load(open(out))
print(f"Notebook written: {out} ({out.stat().st_size/1024:.0f} KB), cells: {len(d['cells'])}, valid JSON: True")
assert all(c['cell_type'] in ('markdown','code') for c in d['cells'])
assert 'think' in json.dumps(d) and 'zstd' in json.dumps(d)
print("Checks: think=False present, zstd fix present, no tokens/keys in notebook:", 'api_key' not in json.dumps(d).lower())
