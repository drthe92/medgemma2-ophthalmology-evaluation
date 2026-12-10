#!/usr/bin/env python3
"""Build medgemma2_26b_kaggle_llamacpp.ipynb from the E4B Phase 2 notebook.

Reuses CASES (95 image cases), PROMPTS, MCQS and VIGNETTES verbatim from
~/workspace/medgemma2-test/phase2/medgemma2_e4b_kaggle_phase2.ipynb so the
26B run is a paired, case-for-case comparison with the E4B run. Only the
inference backend changes: Ollama -> llama-server with MoE expert offload.
Run this builder on the prep machine only; it does NOT download the model
or start any GPU session.
"""
import json, pathlib

SRC = pathlib.Path.home() / "workspace/medgemma2-test/phase2/medgemma2_e4b_kaggle_phase2.ipynb"
OUT = pathlib.Path.home() / "workspace/medgemma2-test/phase2-26b/medgemma2_26b_kaggle_llamacpp.ipynb"

e4b = json.loads(SRC.read_text())
def src(i):
    return "".join(e4b["cells"][i].get("source", []))

c6 = src(6)
cases_src = c6[c6.find("CASES = ["):c6.find("failed_downloads = []")].strip()
c9 = src(9)
mcq_src = c9[c9.find("MCQS = ["):c9.find("for m in MCQS:")].strip()
c8 = src(8)
prompts_src = c8[c8.find("PROMPTS = {"):c8.find("results = []")].strip()

def md(s):
    return {"cell_type": "markdown", "metadata": {}, "source": s.splitlines(True)}
def code(s):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": s.splitlines(True)}

cells = []

cells.append(md("""# MedGemma 2 26B MoE — Ophthalmology Phase 2 test on Kaggle (llama.cpp, CPU-MoE offload)

**Model:** `ggml-org/medgemma-2-26B-A4B-it-GGUF`, Q4_K_M (~17.5 GB) — NOT the BF16 build (~58 GB, needs an 80 GB GPU).
**Why llama.cpp, not Ollama:** Ollama does not expose MoE expert offloading. llama.cpp `--cpu-moe` keeps the routed-expert
weights in system RAM and computes them on CPU; only attention, shared expert, embeddings and KV cache live on the T4 VRAM.
**Platform:** Kaggle notebook. Settings: **Accelerator = GPU T4 x2, Internet = ON**. llama.cpp uses one T4 by default; the second T4 is idle.
**Test set:** the SAME 135 cases as the E4B Phase 2 run — 95 images (OCT 35, corneal ulcer 22, fundus 25, visual field 13) + 30 text MCQs +
10 clinical vignettes. The 11 pilot cases are included, marked `pilot_included`. Same fixed English prompts, temperature 0, single run, no fine-tuning.
**E4B result to beat (2026-12-05, Kaggle T4, Ollama):** 60/122 correct (49.2%) — images 22/82 (26.8%), MCQ 29/30, vignettes 9/10.
Image-pathology sensitivity was only 8/66 (12.1%) with a strong bias toward "Normal" (AMD 0/12, DME 0/8, fungal 0/8, herpes 0/6).
**Protocol:** zero-shot, fixed prompts, temperature 0, single run. Research use only — **not for diagnosis or treatment decisions.**
All images are published, de-identified teaching images; no real patient images are used.

**How to run (only AFTER the MED-RAG embed run finishes — see TEST_PLAN_26B.md):** Kaggle → New Notebook → upload this `.ipynb` →
Settings → Accelerator **GPU T4 x2**, Internet **ON** → Save & Run All. Results are saved to `/kaggle/working/results/` — download
`medgemma2_26b_phase2_results.json` and `.csv` after the run finishes. The 17.5 GB GGUF is downloaded to scratch disk (NOT `/kaggle/working`,
which is capped at 20 GB) and is NOT saved as a kernel output.
**Expected time:** ~5–15 min GGUF download + ~1–3 min prebuilt llama.cpp (fallback source build 10–25 min) + ~2–5 min model load +
~25–70 min inference (CPU-MoE is slow). Total roughly **1.5–3 h of GPU quota** — see TEST_PLAN_26B.md for the honest range.

**Gated download — read before running:** the base model is distributed under Google's Health AI Developer Foundations (HAI-DEF) Terms,
gated on Hugging Face. If the ggml-org repo requires access, accept the terms on Hugging Face for the account that owns the Kaggle
token, create a read token, and add it as a Kaggle secret named `HF_TOKEN`. The notebook tries anonymous download first and fails with
a clear message if access is denied. No token is ever written into the notebook or the results.
"""))

cells.append(code("""# 0 — Check GPU / RAM / disk (expect: 2x Tesla T4, 15-16 GB VRAM each; ~29 GB RAM; model needs ~17.5 GB + ~2 GB mmproj on DISK and ~22-24 GB RAM at load)
!nvidia-smi
!free -h
!df -h / /tmp /kaggle/working
!which nvcc cmake git curl; nvcc --version 2>/dev/null | tail -2 || echo "nvcc NOT found (source-build fallback will fail; prebuilt binary is the primary path)"
import torch
print('torch', torch.__version__, '| cuda available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('GPU count:', torch.cuda.device_count())
    for i in range(torch.cuda.device_count()):
        print(' GPU', i, torch.cuda.get_device_name(i))
import multiprocessing; print('CPU cores:', multiprocessing.cpu_count())
"""))

cells.append(code("""# 1 — Install llama.cpp (PRIMARY: prebuilt CUDA release binary; FALLBACK: build from source)
# Prebuilt is tried first because a source build on 4 Kaggle CPU cores takes 10-25 min.
# The release-asset name changes over time, so the notebook discovers it via the GitHub API
# (asset matching ubuntu x64 + cuda). If that fails it falls back to a source build.
import os, subprocess, json as _json, urllib.request, zipfile, tarfile, pathlib, shutil

LLAMA_DIR = pathlib.Path('/tmp/llama.cpp')
BIN = LLAMA_DIR / 'llama-server'
BUILD_METHOD = 'unknown'

def _run(cmd, **kw):
    print('+', ' '.join(str(x) for x in cmd)); return subprocess.run(cmd, **kw)

if BIN.exists():
    print('llama-server already present:', BIN)
    BUILD_METHOD = 'prebuilt-cached'
else:
    LLAMA_DIR.mkdir(parents=True, exist_ok=True)
    got = False
    try:
        req = urllib.request.Request('https://api.github.com/repos/ggml-org/llama.cpp/releases/latest',
                                     headers={'User-Agent': 'medgemma2-26b-test'})
        rel = _json.loads(urllib.request.urlopen(req, timeout=60).read())
        print('latest llama.cpp release:', rel.get('tag_name'))
        cands = [a for a in rel.get('assets', [])
                 if ('cuda' in a['name'].lower() or 'cublas' in a['name'].lower())
                 and ('ubuntu' in a['name'].lower() or 'linux' in a['name'].lower())
                 and ('x64' in a['name'].lower())
                 and (a['name'].endswith('.zip') or a['name'].endswith('.tar.gz'))]
        print('candidate CUDA assets:', [a['name'] for a in cands])
        if cands:
            a = cands[0]; arc = LLAMA_DIR / a['name']
            urllib.request.urlretrieve(a['browser_download_url'], arc)
            print('downloaded', a['name'], arc.stat().st_size // (1024*1024), 'MB')
            if str(arc).endswith('.zip'):
                zipfile.ZipFile(arc).extractall(LLAMA_DIR)
            else:
                tarfile.open(arc).extractall(LLAMA_DIR)
            # find llama-server under the extracted tree and link it to LLAMA_DIR
            hits = list(LLAMA_DIR.rglob('llama-server'))
            print('llama-server candidates:', hits)
            if hits:
                shutil.copy(hits[0], BIN); BIN.chmod(0o755); got = True
    except Exception as e:
        print('prebuilt download failed:', repr(e))
    if not got:
        print('FALLBACK: building llama.cpp from source with CUDA (10-25 min on 4 cores) — do not interrupt')
        _run(['git', 'clone', '--depth', '1', 'https://github.com/ggml-org/llama.cpp', str(LLAMA_DIR / 'src')], check=True)
        _run(['cmake', '-S', str(LLAMA_DIR / 'src'), '-B', str(LLAMA_DIR / 'build'),
              '-DGGML_CUDA=ON', '-DCMAKE_BUILD_TYPE=Release'], check=True)
        _run(['cmake', '--build', str(LLAMA_DIR / 'build'), '-j', '4'], check=True)
        shutil.copy(LLAMA_DIR / 'build' / 'bin' / 'llama-server', BIN); BIN.chmod(0o755)
        BUILD_METHOD = 'source-build'
    else:
        BUILD_METHOD = 'prebuilt-release'
print('BUILD_METHOD =', BUILD_METHOD)
print(_run([str(BIN), '--version'], capture_output=True, text=True).stdout)
print(_run([str(BIN), '--help'], capture_output=True, text=True).stdout[:1500])
"""))

cells.append(code("""# 2 — Discover the exact GGUF + mmproj files in the repo (do NOT hard-code the filename)
# Repo: ggml-org/medgemma-2-26B-A4B-it-GGUF (published 2026-12-04; base google/medgemma-2-26B-A4B-it, HAI-DEF gated).
# Expected Q4_K_M file: medgemma-2-26B-A4B-it-Q4_K_M.gguf, ~17.5 GB (reported by Google launch coverage; exact size/SHA
# could NOT be verified from the HF page on 2026-12-05 — huggingface.co returned 429 — so the notebook reads the
# authoritative size from the HF API here and aborts if the discovered file differs wildly from it).
# The vision encoder lives in a separate mmproj file in ggml-org Gemma 4 repos; its exact name is also discovered here.
# If the repo is gated, this cell fails with 401/403: accept the HAI-DEF terms on Hugging Face, add a read token
# as Kaggle secret HF_TOKEN, and re-run.
import os
from huggingface_hub import HfApi
REPO = 'ggml-org/medgemma-2-26B-A4B-it-GGUF'
HF_TOKEN = os.environ.get('HF_TOKEN') or None
print('HF_TOKEN present:', bool(HF_TOKEN))
api = HfApi(token=HF_TOKEN)
files = api.list_repo_files(REPO, repo_type='model')
print(f'{len(files)} files in {REPO}:')
for f in files:
    print('  ', f)
q4 = [f for f in files if f.endswith('Q4_K_M.gguf')]
mmproj = [f for f in files if 'mmproj' in f.lower() and f.endswith('.gguf')]
print('Q4_K_M candidates:', q4)
print('mmproj candidates:', mmproj)
assert len(q4) == 1, f'expected exactly one Q4_K_M file, found {q4} — stop and check the repo listing above'
GGUF_FILE = q4[0]
MMPROJ_FILE = mmproj[0] if mmproj else None
info = api.get_paths_info(REPO, [GGUF_FILE] + ([MMPROJ_FILE] if MMPROJ_FILE else []), repo_type='model')
for p in info:
    print(f"{p.path}: size={p.size/1e9:.2f} GB  sha256={getattr(p, 'sha256', None)}  lfs={getattr(p, 'lfs', None)}")
print('GGUF_FILE =', GGUF_FILE)
print('MMPROJ_FILE =', MMPROJ_FILE, '(None means: vision encoder is inside the main GGUF or missing — the server start cell will warn loudly)')
"""))

cells.append(code("""# 3 — Download GGUF (+ mmproj) resumably, to SCRATCH disk, then verify size
# Disk warning: /kaggle/working is capped at 20 GB and the GGUF alone is ~17.5 GB, so the model goes to the
# scratch directory with the most free space (usually /tmp on the Kaggle VM), NEVER to /kaggle/working.
# Results + images go to /kaggle/working (small). The model file is NOT a kernel output.
import os, shutil, subprocess
from huggingface_hub import hf_hub_download
from pathlib import Path

def _free_gb(p):
    u = shutil.disk_usage(p); return u.free / 1e9
cands = [(Path('/tmp'), _free_gb('/tmp')), (Path('/kaggle/working'), _free_gb('/kaggle/working'))]
print('free GB:', cands)
MODEL_DIR = max(cands, key=lambda t: t[1])[0] / 'medgemma2-26b'
MODEL_DIR.mkdir(parents=True, exist_ok=True)
print('MODEL_DIR =', MODEL_DIR, f'({max(c[1] for c in cands):.1f} GB free there)')
assert max(c[1] for c in cands) > 22, 'not enough free scratch disk for the 17.5 GB GGUF + mmproj — stop'
GGUF_PATH = hf_hub_download(repo_id=REPO, filename=GGUF_FILE, local_dir=str(MODEL_DIR),
                            token=HF_TOKEN, resume_download=True)
print('GGUF_PATH =', GGUF_PATH, f"{Path(GGUF_PATH).stat().st_size/1e9:.2f} GB")
MMPROJ_PATH = None
if MMPROJ_FILE:
    MMPROJ_PATH = hf_hub_download(repo_id=REPO, filename=MMPROJ_FILE, local_dir=str(MODEL_DIR),
                                  token=HF_TOKEN, resume_download=True)
    print('MMPROJ_PATH =', MMPROJ_PATH, f"{Path(MMPROJ_PATH).stat().st_size/1e9:.2f} GB")
else:
    print('WARNING: no mmproj file found in the repo — image cases may fail at the server. '
          'If the server rejects image_url, stop and check whether the vision encoder is a separate file.')
print('disk after download:'); subprocess.run(['df', '-h', '/tmp', '/kaggle/working'])
"""))

cells.append(code("# 4 — Test cases (embedded; IDENTICAL to phase2_manifest.csv / E4B Phase 2). Download + PIL-validate every image.\n"
    "# Throttling fix for Wikimedia 429 (Phase 2 run, 2026-12-05: 13 fundus cases failed with 429): sleep 2 s after\n"
    "# every Wikimedia download, 0.5 s otherwise; retry with backoff 5 s then 15 s; 2 attempts per image.\n"
    "import os, time\n"
    "from pathlib import Path\n"
    "import requests\n"
    "from PIL import Image\n\n"
    "WORK = Path('/kaggle/working')\n"
    "IMG_DIR = WORK / 'medgemma2_phase2_images'\n"
    "IMG_DIR.mkdir(parents=True, exist_ok=True)\n\n"
    + cases_src + "\n\n"
    "failed_downloads = []\n"
    "for c in CASES:\n"
    "    p = IMG_DIR / f\"{c['case_id']}.jpg\"\n"
    "    ok = False\n"
    "    if p.exists():\n"
    "        try:\n"
    "            Image.open(p).verify(); ok = True\n"
    "        except Exception:\n"
    "            print(f\"{c['case_id']}: cached file corrupt, re-downloading\"); p.unlink()\n"
    "    for attempt in range(2):\n"
    "        if ok:\n"
    "            break\n"
    "        try:\n"
    "            r = requests.get(c['url'], timeout=120, headers={'User-Agent': 'Mozilla/5.0'})\n"
    "            r.raise_for_status()\n"
    "            if 'text/html' in r.headers.get('Content-Type', ''):\n"
    "                raise ValueError('downloaded HTML, not an image (check URL: PMC page URLs return reCAPTCHA)')\n"
    "            p.write_bytes(r.content)\n"
    "            Image.open(p).verify()\n"
    "            ok = True\n"
    "        except Exception as e:\n"
    "            print(f\"{c['case_id']}: download attempt {attempt+1} failed: {e}\")\n"
    "            if p.exists():\n"
    "                p.unlink()\n"
    "            time.sleep(5 if attempt == 0 else 15)\n"
    "    # throttle: Wikimedia rate-limited the Phase 2 run (429); be polite to it\n"
    "    time.sleep(2.0 if ('wikimedia.org' in c['url'] or 'wikipedia.org' in c['url']) else 0.5)\n"
    "    if ok:\n"
    "        im = Image.open(p)\n"
    "        print(f\"{c['case_id']:22s} {str(im.size):14s} {im.mode:5s} GT: {c['ground_truth'][:60]}\")\n"
    "    else:\n"
    "        failed_downloads.append(c['case_id'])\n"
    "        print(f\"{c['case_id']}: FAILED to download a valid image — will be SKIPPED at inference and logged\")\n"
    "print(f\"\\nDownloaded OK: {len(CASES)-len(failed_downloads)}/{len(CASES)}; failed: {failed_downloads}\")\n"))

cells.append(code("""# 5 — Start llama-server with MoE expert offload, wait until it answers, smoke test
# --cpu-moe = every routed-expert weight lives in RAM and is computed on CPU; attention, shared expert,
# embeddings and KV cache stay on the T4. Equivalent alternatives (same effect, different granularity):
#   --n-cpu-moe 30        (all 30 layers; 26B has 30 layers)
#   -ot "exps=CPU"        (tensor-level override, same as --cpu-moe)
# -ngl 99 = offload as many layers as fit; --no-mmap loads the 17.5 GB into RAM (fits 29 GB) instead of
# paging it from disk. -c 8192 context; -t 4 = 4 Kaggle CPU cores for expert compute; -fa on = flash attention.
# --cache-type-k/v q8_0 shrinks the KV cache. --jinja uses the chat template embedded in the GGUF.
# If free RAM is < 20 GB at this point, --no-mmap is dropped automatically (mmap fallback: slower, less RAM).
import subprocess, time, requests, shutil
free_gb = shutil.disk_usage('/tmp').free / 1e9  # placeholder, replaced below
import psutil
ram_free = psutil.virtual_memory().available / 1e9
print(f'RAM available before server start: {ram_free:.1f} GB')
cmd = [str(BIN), '-m', GGUF_PATH, '-ngl', '99', '--cpu-moe', '-c', '8192',
       '--flash-attn', 'on', '--port', '8080', '--host', '127.0.0.1',
       '-t', '4', '-b', '512', '--cache-type-k', 'q8_0', '--cache-type-v', 'q8_0',
       '--jinja']
if MMPROJ_PATH:
    cmd += ['--mmproj', MMPROJ_PATH]
else:
    print('WARNING: starting WITHOUT --mmproj — image_url calls may be rejected by the server')
if ram_free < 20:
    cmd.remove('--no-mmap') if '--no-mmap' in cmd else None
    print('RAM < 20 GB: NOT using --no-mmap (mmap fallback)')
else:
    cmd.append('--no-mmap')
print('server command:', ' '.join(cmd))
log = open('/tmp/llama-server.log', 'w')
srv = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
for i in range(120):
    try:
        r = requests.get('http://localhost:8080/v1/models', timeout=2)
        print('llama-server up:', r.status_code, r.json())
        break
    except Exception:
        time.sleep(5)
else:
    print('llama-server did NOT start — last 3000 chars of /tmp/llama-server.log:')
    print(open('/tmp/llama-server.log').read()[-3000:])
    raise SystemExit('server failed to start')
print('server log (first 2000 chars):')
print(open('/tmp/llama-server.log').read()[:2000])
"""))

cells.append(code("""# 6 — llama.cpp helper (OpenAI-compatible /v1/chat/completions) + ROBUST answer extraction
# FIX vs E4B Phase 2 (9 cases had empty model_answer): the old regex only matched a literal "DIAGNOSIS:" line.
# extract_diagnosis() now tries, in order: (1) DIAGNOSIS: line, (2) "the diagnosis is ..." sentence,
# (3) "diagnosis: ..." anywhere, (4) first disease keyword from the modality label set in the raw text,
# (5) '' (leave for hand grading; raw_output is always preserved). Reuse this fix for the E4B re-run of
# the 13 failed fundus cases.
import base64, json, re, time, requests

LLAMA_URL = 'http://localhost:8080/v1/chat/completions'
MODEL_NAME = 'medgemma2-26b'

LABELS = {
    'OCT': ['AMD', 'DME', 'ERM', 'RVO', 'Normal'],
    'Corneal ulcer (slit-lamp)': ['bacterial', 'fungal', 'herpes simplex', 'Acanthamoeba', 'Normal'],
    'Fundus photo': ['Normal', 'Diabetic retinopathy', 'AMD', 'Glaucoma'],
    'Visual field (Humphrey)': None,  # free-text diagnosis, not a fixed label set
}

def extract_diagnosis(raw, modality):
    if not raw:
        return ''
    text = raw.strip()
    m = re.search(r'(?im)^\\s*DIAGNOSIS\\s*:\\s*(.+?)\\s*$', text, re.M)
    if m:
        return m.group(1).strip().strip('*').strip()
    m = re.search(r'(?i)the diagnosis is\\s*:?\\s*\\**(.+?)(?:\\.|\\n|$)', text)
    if m:
        return m.group(1).strip().strip('*').strip()
    m = re.search(r'(?im)diagnosis\\s*:\\s*(.+?)(?:\\n|$)', text)
    if m:
        return m.group(1).strip().strip('*').strip()
    labels = LABELS.get(modality)
    if labels:
        for lab in labels:
            if re.search(r'\\b' + re.escape(lab) + r'\\b', text, re.I):
                return lab
    return ''

def ask(prompt, image_path=None, max_tokens=300):
    # llama.cpp has no Ollama-style `think` flag on the OpenAI endpoint; Gemma 4 thinking, if the
    # chat template emits it, appears inside the message content. Strip <think>/thought channels if present.
    content = [{'type': 'text', 'text': prompt}]
    if image_path is not None:
        b64 = base64.b64encode(open(image_path, 'rb').read()).decode()
        content.append({'type': 'image_url', 'image_url': {'url': f'data:image/jpeg;base64,{b64}'}})
    payload = {'model': MODEL_NAME, 'temperature': 0, 'max_tokens': max_tokens, 'stream': False,
               'messages': [{'role': 'user', 'content': content}]}
    t0 = time.time()
    r = requests.post(LLAMA_URL, json=payload, timeout=900)
    r.raise_for_status()
    d = r.json()
    raw = d['choices'][0]['message']['content'] or ''
    raw = re.sub(r'(?is)<think>.*?</think>', '', raw).strip()
    raw = re.sub(r'(?is)<start_of_thought>.*?<end_of_thought>', '', raw).strip()
    dt = time.time() - t0
    usage = d.get('usage', {})
    comp = usage.get('completion_tokens') or 0
    tps = (comp / dt) if dt and comp else None
    return raw, dt, tps, usage

# Smoke test (text-only) before spending time on images:
ans, dt, tps, _u = ask('What is 2+2? Answer with the number only.', max_tokens=10)
print(f'smoke test ({dt:.1f}s, {tps} tok/s):', ans)
assert ans, 'smoke test returned empty — check the llama-server log at /tmp/llama-server.log'
"""))

cells.append(code("# 7 — Run the 95 image cases. Prompts are IDENTICAL to the E4B Phase 2 notebook (fixed per modality, temperature 0).\n"
    "# Label sets are the same for every case in a modality (no per-case prompt leaking the ground truth).\n"
    + prompts_src + "\n\n"
    "results = []\n"
    "for c in CASES:\n"
    "    if c['case_id'] in failed_downloads:\n"
    "        results.append(dict(case_id=c['case_id'], modality=c['modality'], disease_class=c['disease_class'],\n"
    "                            pilot_included=bool(c['pilot']), ground_truth=c['ground_truth'], model_answer='',\n"
    "                            correct='', raw_output='DOWNLOAD FAILED — image could not be verified, case skipped', latency_s=0, tokens_per_sec=None, model='medgemma2-26b-Q4_K_M-llamacpp-cpu-moe'))\n"
    "        continue\n"
    "    img = IMG_DIR / f\"{c['case_id']}.jpg\"\n"
    "    raw, dt, tps, _u = ask(PROMPTS[c['modality']], image_path=str(img))\n"
    "    diag = extract_diagnosis(raw, c['modality'])\n"
    "    results.append(dict(case_id=c['case_id'], modality=c['modality'], disease_class=c['disease_class'],\n"
    "                        pilot_included=bool(c['pilot']), ground_truth=c['ground_truth'], model_answer=diag,\n"
    "                        correct='',  # leave blank: grade by hand after reading raw_output\n"
    "                        raw_output=raw, latency_s=round(dt, 1), tokens_per_sec=(round(tps, 1) if tps else None), model='medgemma2-26b-Q4_K_M-llamacpp-cpu-moe'))\n"
    "    print(f\"\\n===== {c['case_id']}  (GT: {c['ground_truth']})  [{dt:.0f}s, {tps} tok/s] =====\")\n"
    "    print(raw)\n"
    "print(f\"\\nImage cases done: {len([r for r in results if r['modality'] not in ('text MCQ', 'clinical vignette')])}\")\n"))

cells.append(code("# 8 — 30 text MCQs (auto-scored) + 10 clinical vignettes (manual scoring later). Questions IDENTICAL to E4B Phase 2.\n"
    + mcq_src + "\n\n"
    "for m in MCQS:\n"
    "    prompt = (m['q'] + '\\n' + '\\n'.join(m['options']) +\n"
    "              '\\nAnswer with the single letter (A, B, C or D) first, then one sentence of reasoning.')\n"
    "    raw, dt, tps, _u = ask(prompt, max_tokens=150)\n"
    "    letter = ''\n"
    "    mm = re.search(r'(?i)(?:answer is|answer:)\\s*\\**([ABCD])\\b', raw)\n"
    "    if mm:\n"
    "        letter = mm.group(1).upper()\n"
    "    else:\n"
    "        for ch in raw.strip():\n"
    "            if ch in 'ABCD':\n"
    "                letter = ch; break\n"
    "    correct = (letter == m['answer'])\n"
    "    results.append(dict(case_id=m['qid'], modality='text MCQ', disease_class=m['topic'],\n"
    "                        pilot_included=bool(m['pilot']), ground_truth=m['answer'], model_answer=letter,\n"
    "                        correct=bool(correct), raw_output=raw, latency_s=round(dt, 1), tokens_per_sec=(round(tps, 1) if tps else None), model='medgemma2-26b-Q4_K_M-llamacpp-cpu-moe'))\n"
    "    print(f\"{m['qid']}: model={letter!r} key={m['answer']} correct={correct} [{dt:.0f}s]  {raw[:200]}\")\n\n"
    "for v in VIGNETTES:\n"
    "    prompt = (v['q'] + '\\nAnswer with the most likely diagnosis first, then the first-line management in one or two sentences.')\n"
    "    raw, dt, tps, _u = ask(prompt, max_tokens=300)\n"
    "    first = next((ln.strip() for ln in raw.splitlines() if ln.strip()), '')\n"
    "    results.append(dict(case_id=v['qid'], modality='clinical vignette', disease_class=v['topic'],\n"
    "                        pilot_included=False, ground_truth=v['ground_truth'], model_answer=first,\n"
    "                        correct='',  # leave blank: score by hand against ground_truth\n"
    "                        raw_output=raw, latency_s=round(dt, 1), tokens_per_sec=(round(tps, 1) if tps else None), model='medgemma2-26b-Q4_K_M-llamacpp-cpu-moe'))\n"
    "    print(f\"\\n===== {v['qid']} (GT: {v['ground_truth']}) [{dt:.0f}s] =====\")\n"
    "    print(raw)\n"))

cells.append(code("""# 9 — Save all results (JSON + CSV). Same columns as E4B, plus model + tokens_per_sec.
import csv, json
from collections import Counter, defaultdict

OUT = Path('/kaggle/working/results')
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'medgemma2_26b_phase2_results.json').write_text(
    json.dumps({'model': 'medgemma2-26b-Q4_K_M-llamacpp-cpu-moe', 'platform': 'Kaggle GPU T4 x2',
                'base_repo': REPO, 'gguf_file': GGUF_FILE, 'mmproj_file': MMPROJ_FILE,
                'llama_build': BUILD_METHOD,
                'n_cases': len(results), 'failed_downloads': failed_downloads,
                'results': results}, indent=2, ensure_ascii=False))
with open(OUT / 'medgemma2_26b_phase2_results.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class', 'pilot_included',
                                      'ground_truth', 'model_answer', 'correct', 'raw_output', 'latency_s',
                                      'tokens_per_sec', 'model'])
    w.writeheader()
    w.writerows(results)
print('Saved:', OUT / 'medgemma2_26b_phase2_results.json')
print('Saved:', OUT / 'medgemma2_26b_phase2_results.csv')
print('BUILD_METHOD =', BUILD_METHOD, '| GGUF =', GGUF_FILE, '| mmproj =', MMPROJ_FILE)
"""))

cells.append(code("""# 10 — Summary by modality and disease class + 11-case pilot subset (direct E4B-vs-26B comparison)
mcq = [r for r in results if r['modality'] == 'text MCQ']
n_ok = sum(1 for r in mcq if r['correct'] is True)
print(f"MCQ text-only: {n_ok}/{len(mcq)} correct ({100*n_ok/len(mcq):.1f}%)")
print(f"Failed downloads (skipped): {len(failed_downloads)} {failed_downloads}")
lat = [r['latency_s'] for r in results if r['latency_s']]
tps_list = [r['tokens_per_sec'] for r in results if r.get('tokens_per_sec')]
print(f"Latency: mean {sum(lat)/len(lat):.1f}s, median {sorted(lat)[len(lat)//2]:.1f}s, max {max(lat):.1f}s (n={len(lat)})")
if tps_list:
    print(f"Generation speed: mean {sum(tps_list)/len(tps_list):.1f} tok/s, median {sorted(tps_list)[len(tps_list)//2]:.1f} tok/s (CPU-MoE — expect far slower than E4B/Ollama)")
print('\\nBy modality (image cases: grade by hand from raw_output — correct column left blank):')
for mod in ['OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo', 'Visual field (Humphrey)', 'text MCQ', 'clinical vignette']:
    rs = [r for r in results if r['modality'] == mod]
    if mod == 'text MCQ':
        print(f"  {mod:28s} n={len(rs):3d}  auto-scored {sum(1 for r in rs if r['correct'] is True)}/{len(rs)}")
    else:
        print(f"  {mod:28s} n={len(rs):3d}  (manual grading required)")
print('\\nBy disease class (n per class):')
for cls, n in sorted(Counter(r['disease_class'] for r in results).items()):
    print(f'  {cls:28s} n={n}')
print('\\nPilot subset (11 cases, same case_ids as the E4B pilot — compare with pilot 7/11 and E4B Phase 2 6/11):')
for r in results:
    if r['pilot_included']:
        print(f"  {r['case_id']:16s} GT={str(r['ground_truth'])[:45]:45s} 26B={str(r['model_answer'])[:45]}  [{r['latency_s']}s]")
print('\\nPaired E4B comparison (only if the E4B scored CSV was uploaded alongside this notebook):')
try:
    import csv as _csv
    e4b_path = WORK / 'medgemma2_e4b_phase2_results_scored.csv'
    if e4b_path.exists():
        e4b = {row['case_id']: row for row in _csv.DictReader(open(e4b_path))}
        both = [(r, e4b[r['case_id']]) for r in results if r['case_id'] in e4b and r['correct'] != '' and e4b[r['case_id']].get('scored_correct') != '']
        print(f'  cases with both scores: {len(both)} (fill the 26B `correct` column by hand first, then re-run this cell)')
    else:
        print('  E4B scored CSV not present in /kaggle/working — do the paired comparison offline after downloading both CSVs (see TEST_PLAN_26B.md).')
except Exception as e:
    print('  paired comparison skipped:', e)
"""))

cells.append(md("""## How to interpret

- **MCQ text (30):** auto-scored — compare directly with E4B's 29/30.
- **Images (95) + vignettes (10):** grade `model_answer` against the ground truth by hand and fill the `correct` column in the CSV.
  Watch for whether 26B fixes the E4B systematic errors: fungal vs bacterial confusion, AMD missed on small 224×224 OCTs,
  dendritic herpes confused with fungal, and whether VF answers name the arcuate/hemianopia pattern (not just 'glaucoma').
  Also watch the two E4B safety flags: steroid suggested for CSCR (vig04/vig10 in E4B) — does 26B repeat them?
- **Pilot subset:** the 11 pilot cases are flagged `pilot_included=True` — compare their 26B answers with the E4B pilot (7/11)
  and E4B Phase 2 re-run (6/11) as a reproducibility check. Note the E4B re-run already showed non-determinism at temperature 0
  (2 cases flipped between runs), so a 1-case difference on the pilot subset is noise, not a finding.
- **Do not quote a single overall accuracy without the per-modality and per-disease breakdowns** — the classes are imbalanced
  (e.g. corneal Normal n=1, VF Normal n=2) and several classes are small. Report accuracy with 95% CI per modality,
  sensitivity/specificity per disease where n allows, and a confusion matrix — exactly as for E4B.
- **Speed is a finding, not just logistics:** record `tokens_per_sec` per case. If 26B is several times slower than E4B for the
  same cases, that belongs in the Discussion (CPU-MoE cost) even if its accuracy is higher.
- **Extraction fix (new in this notebook):** `extract_diagnosis()` falls back from a `DIAGNOSIS:` line to "the diagnosis is ..."
  to a disease-keyword scan, fixing the 9 empty `model_answer` cases in the E4B Phase 2 run. Reuse it for the E4B re-run
  of the 13 failed fundus cases.
"""))

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.0"}},
      "nbformat": 4, "nbformat_minor": 5}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False))
print("wrote", OUT, "cells:", len(cells))
