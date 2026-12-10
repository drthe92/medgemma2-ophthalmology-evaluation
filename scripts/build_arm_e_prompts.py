#!/usr/bin/env python3
"""Build Arm E (Hydrogen High) prompts for all 135 frozen cases.

Prompt method = EXACT pilot method (HYDROGEN_PILOT.md), extended per
modality with the E4B/26B fixed label sets (run_e4b_colab_frozen.py
PROMPTS dict) so DIAGNOSIS lines are comparable across arms:
  - image cases: pilot read_file instruction + image path + E4B label set
    + DIAGNOSIS / KEY FINDINGS / CONFIDENCE format + plain-text-only /
    no-artifact / read-only instruction
  - text MCQ: verbatim question (already contains options + letter-first
    instruction) + plain-text-only / no-artifact line
  - vignettes: verbatim question + plain-text-only / no-artifact line
No temperature flag exists in the agy CLI (Methods limitation).
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'arm_c_cases.json').read_text())
OUT = HERE / 'arm_e_prompts'
OUT.mkdir(exist_ok=True)

IMG_DIR = '/home/thebom/medrag-arm-c/images'
PLAIN = ('Reply directly as plain text only, absolutely DO NOT create any '
         'artifact. Only use file-reading tools, do not run shell commands.')

# modality -> (image-type phrase, task line) — E4B PROMPTS verbatim
IMAGE_MOD = {
    'OCT': ('a macular OCT B-scan',
            'Classify it as exactly one of: AMD, DME, ERM, RVO, Normal.'),
    'Corneal ulcer (slit-lamp)': ('a slit-lamp photograph of the cornea',
            'What is the most likely aetiology? Choose exactly one of: '
            'bacterial, fungal, herpes simplex, Acanthamoeba, Normal.'),
    'Fundus photo': ('a colour fundus photograph',
            'Classify it as exactly one of: Normal, Diabetic retinopathy, '
            'AMD, Glaucoma.'),
    'Visual field (Humphrey)': ('a Humphrey visual field printout',
            'Describe the defect pattern in one sentence, then state the '
            'most likely diagnosis.'),
}

FMT = ('Use exactly this format, nothing else before or after:\n'
       'DIAGNOSIS: <one diagnosis>\n'
       'KEY FINDINGS: <objective findings visible in the image, 1-2 sentences>\n'
       'CONFIDENCE: <low, medium, or high>')


def image_prompt(c):
    phrase, task = IMAGE_MOD[c['modality']]
    return (
        'You are an ophthalmologist. Look at the ophthalmic image in the file '
        f'{IMG_DIR}/{c["image_filename"]} — read it with your file-reading tool '
        'so you actually SEE the image pixels; do not guess from the filename. '
        f'It is {phrase}.\n\n{task}\n\n'
        f'Answer with the most likely diagnosis. {PLAIN}\n\n{FMT}'
    )


manifest = []
for c in CASES:
    if c.get('image_filename'):
        prompt = image_prompt(c)
        kind = 'image'
    else:
        prompt = c['question'].rstrip() + '\n\n' + PLAIN
        kind = 'text'
    p = OUT / f"prompt_{c['case_id']}.txt"
    p.write_text(prompt, encoding='utf-8')
    manifest.append({'case_id': c['case_id'], 'modality': c['modality'],
                     'kind': kind, 'prompt_file': p.name,
                     'prompt_sha256': hashlib.sha256(
                         prompt.encode()).hexdigest()})

(OUT / 'prompt_manifest.json').write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
print(f'wrote {len(manifest)} prompts to {OUT}')
for m in manifest[:2] + manifest[-1:]:
    print('---', m['case_id'])
    print((OUT / m['prompt_file']).read_text())
