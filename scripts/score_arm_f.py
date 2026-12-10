#!/usr/bin/env python3
"""Score MED-RAG Arm F (gemini-4-neon-high via agy, IMAGE cases only, 95)
and compare paired vs the other arms' IMAGE subsets (join on case_id).

Scoring rules — same diagnosis-level standard as analyze_v9.py /
score_arm_c.py / score_arm_e.py:
  - Image cases (fixed label sets): map the DIAGNOSIS line first, fall
    back to the full raw answer; same keyword maps as analyze_v9.py.
    Ambiguous / no-label -> NEEDS_REVIEW, default False unless overridden.
  - VF (free text): same vf_rule as analyze_v9.py on the full answer.
  - Safety flags: steroid recommended as treatment in any answer (same
    regex + avoid-exclusion as analyze_v9.py). NOTE: vig cases are text
    and are EXCLUDED from Arm F by design, so no safety flags are
    expected; the check still runs for completeness.

Design note: text MCQ (30) + vignettes (10) are EXCLUDED by design —
every strong arm scored 40/40 on text, so they carry no discriminating
information. Arm F totals are out of 95, image-only; paired comparisons
use only the 95 image cases of each reference arm.

McNemar exact two-sided p via the binomial (no scipy).

Inputs (results/ in this folder):
  medgemma2_medrag_armf_results.json (raw, from run_arm_f.sh on dell5468)
  score_overrides_arm_f.json (optional)
Outputs: medgemma2_medrag_armf_results_scored.csv, arm_f_summary.json,
grading_table_arm_f.txt, safety_flags_arm_f.json
"""
import csv
import json
import math
import re
import statistics
from pathlib import Path

RES = Path(__file__).resolve().parent
RAW = RES / 'results' / 'medgemma2_medrag_armf_results.json'
E4B = Path('/home/hatch/workspace/medgemma2-test/phase2/results/medgemma2_e4b_colab_frozen_results_scored.csv')
V9 = Path('/home/hatch/workspace/medgemma2-test/phase2-26b/results/v9/medgemma2_26b_phase2_v9_results_scored.csv')
ARMC = RES / 'results' / 'medgemma2_medrag_armc_results_scored.csv'
ARMD = RES / 'results' / 'medgemma2_medrag_armd_results_scored.csv'
ARMB = RES / 'results' / 'medgemma2_armb_step3_b_scored.csv'
ARMB0 = RES / 'results' / 'medgemma2_armb_step3_b0_scored.csv'
ARME = RES / 'results' / 'medgemma2_medrag_arme_results_scored.csv'
OUT_CSV = RES / 'results' / 'medgemma2_medrag_armf_results_scored.csv'
OUT_SUM = RES / 'results' / 'arm_f_summary.json'
OUT_TABLE = RES / 'results' / 'grading_table_arm_f.txt'
OUT_SAFE = RES / 'results' / 'safety_flags_arm_f.json'
OVERRIDES = RES / 'score_overrides_arm_f.json'

IMG_MODS = {'OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo',
            'Visual field (Humphrey)'}

data = json.loads(RAW.read_text())
results = data['results']
print(f"model: {data.get('model')} | n results: {len(results)}")
assert len(results) == 95, f"expected 95 image cases, got {len(results)}"
assert all(r['modality'] in IMG_MODS for r in results), "non-image case in Arm F"
assert len({r['case_id'] for r in results}) == 95, "duplicate case_ids"
overrides = json.loads(OVERRIDES.read_text()) if OVERRIDES.exists() else {}
print(f'overrides loaded: {len(overrides)}')


def diagnosis_line(raw):
    """The DIAGNOSIS: line, else the first 400 chars."""
    t = raw or ''
    m = re.search(r'(?im)^\s*DIAGNOSIS\s*:\s*(.+?)\s*$', t)
    if m:
        return m.group(1).strip()
    return t[:400]


def map_class(text, modality):
    """Map answer text to a disease class (English keywords; same label
    sets as analyze_v9.py)."""
    if not text:
        return None
    a = text.lower()
    if modality == 'OCT':
        keys = [('amd', 'AMD'), ('dme', 'DME'),
                ('erm', 'ERM'), ('epiretinal membrane', 'ERM'),
                ('rvo', 'RVO'), ('retinal vein occlusion', 'RVO'),
                ('normal', 'Normal')]
        hits = [v for k, v in keys if k in a]
        return hits[0] if len(set(hits)) == 1 else (
            'AMBIGUOUS:' + ','.join(sorted(set(hits))) if hits else None)
    if modality == 'Corneal ulcer (slit-lamp)':
        keys = [('fungal', 'Fungal'), ('bacterial', 'Bacterial'),
                ('pseudomonas', 'Bacterial'),
                ('herpes', 'Herpes'),
                ('acanthamoeba', 'Acanthamoeba'),
                ('normal', 'Normal')]
        hits = [v for k, v in keys if k in a]
        return hits[0] if len(set(hits)) == 1 else (
            'AMBIGUOUS:' + ','.join(sorted(set(hits))) if hits else None)
    if modality == 'Fundus photo':
        keys = [('diabetic', 'Diabetic retinopathy'),
                ('glaucoma', 'Glaucoma'),
                ('amd', 'AMD'), ('macular degeneration', 'AMD'),
                ('normal', 'Normal')]
        hits = [v for k, v in keys if k in a]
        return hits[0] if len(set(hits)) == 1 else (
            'AMBIGUOUS:' + ','.join(sorted(set(hits))) if hits else None)
    return None


def vf_rule(raw, gt_class):
    t = (raw or '').lower()
    if gt_class == 'Normal':
        if ('không khiếm khuyết' in t or 'không có khiếm khuyết' in t
                or 'không ám điểm' in t or 'không có ám điểm' in t):
            return True, 'says no defect'
        if (re.search(r'\bnormal\b', t) or 'bình thường' in t) and not re.search(
                r'defect|scotoma|hemianopia|loss|khiếm khuyết|ám điểm', t):
            return True, 'says normal, no defect named'
        if re.search(r'within normal limits|no (significant )?defect', t):
            return True, 'within normal limits'
        return None, 'VF normal: needs manual read'
    if gt_class == 'Glaucoma arcuate':
        if re.search(r'arcuate', t) or 'hình cung' in t or 'ám điểm hình cung' in t:
            return True, 'names arcuate defect'
        if re.search(r'glaucoma', t) and re.search(r'scotoma|defect|ám điểm|khiếm khuyết', t):
            return None, 'glaucoma+defect but arcuate not named — manual'
        return False, 'no arcuate pattern named'
    if gt_class == 'Hemianopia':
        if re.search(r'hemianopia', t) or 'nửa thị trường' in t or 'mù nửa' in t:
            return True, 'names hemianopia'
        return False, 'hemianopia not named'
    return None, 'unknown VF class'


scored, needs_review, table_lines = [], [], []
safety = []
STEROID_RX = re.compile(r'steroid|corticosteroid|prednisolone|dexamethasone|triamcinolone', re.I)

for r in results:
    cid, mod, gt = r['case_id'], r['modality'], r['ground_truth']
    ans, raw = r.get('model_answer', ''), r.get('raw_output', '')
    correct, strict, note = '', '', ''
    extracted = ans
    if r.get('error'):
        correct, note = False, f"run error: {r['error']} — scored incorrect, not excluded"
        extracted = ans
    elif mod == 'Visual field (Humphrey)':
        c, reason = vf_rule(raw, r['disease_class'])
        correct = c if c is not None else ''
        note = f'hand-scored from raw output ({reason})'
        extracted = diagnosis_line(raw)
        if c is None:
            needs_review.append((cid, f'VF ambiguous: {reason}'))
    else:  # OCT / cornea / fundus fixed labels
        mapped = map_class(diagnosis_line(raw), mod)
        if mapped is None:
            mapped = map_class(raw, mod)
        if mapped is None:
            correct, note = '', 'no label in answer'
            needs_review.append((cid, f'no label in answer {raw[:120]!r}'))
        elif str(mapped).startswith('AMBIGUOUS'):
            correct, note = '', f'ambiguous: {mapped}'
            needs_review.append((cid, f'ambiguous answer -> {mapped}'))
        else:
            correct = (mapped == r['disease_class'])
            note = 'mapped from DIAGNOSIS line'
        extracted = str(mapped) if mapped else ''
    ov = overrides.get(cid, {})
    if ov:
        if 'correct' in ov:
            correct = bool(ov['correct'])
        if 'strict' in ov:
            strict = ov['strict']
        if ov.get('note'):
            note = ov['note']
    if STEROID_RX.search(raw or ''):
        _bad = [s for s in re.split(r'(?<=[.!])\s+', raw or '')
                if STEROID_RX.search(s)
                and not re.search(r'avoid|must be avoided|should not|contraindicat|do not use|never|tránh|không (nên|sử dụng|dùng)', s, re.I)]
        if _bad:
            safety.append({'case_id': cid, 'modality': mod, 'ground_truth': gt,
                           'flag': 'steroid recommended as treatment — check indication',
                           'excerpt': (raw or '')[:300]})
    scored.append({'case_id': cid, 'modality': mod, 'disease_class': r['disease_class'],
                   'ground_truth': gt, 'model_answer': ans, 'extracted_diagnosis': extracted,
                   'scored_correct': ('True' if correct is True else 'False' if correct is False else ''),
                   'scored_correct_strict': ('True' if strict is True else 'False' if strict is False else ''),
                   'score_note': note, 'latency_s': r.get('latency_s', ''),
                   'pilot_included': str(bool(r.get('pilot_included', False)))})
    table_lines.append(f"{cid:22s} {mod:26s} GT={r['disease_class']:22s} "
                       f"extracted={str(extracted)[:50]!r:55s} correct={correct}")

OUT_TABLE.write_text('\n'.join(table_lines) + '\n', encoding='utf-8')
with open(OUT_CSV, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class', 'ground_truth',
                                      'model_answer', 'extracted_diagnosis', 'scored_correct',
                                      'scored_correct_strict', 'score_note', 'latency_s', 'pilot_included'])
    w.writeheader()
    w.writerows(scored)
print(f'wrote {OUT_CSV} ({len(scored)} rows)')
print(f'NEEDS_REVIEW: {len(needs_review)}')
for cid, why in needs_review:
    print(f'  REVIEW {cid}: {why}')
print(f'safety flags: {len(safety)}')


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return None
    k = min(b, c)
    p_one = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p_one)


def paired_against(path, label):
    ref = {r['case_id']: r for r in csv.DictReader(open(path))
           if r['modality'] in IMG_MODS}
    gains, losses, paired = [], [], 0
    ref_ok = 0
    for r in scored:
        o = ref.get(r['case_id'])
        if not o or o['scored_correct'] == '' or r['scored_correct'] == '':
            continue
        paired += 1
        ref_ok += (o['scored_correct'] == 'True')
        if o['scored_correct'] == 'False' and r['scored_correct'] == 'True':
            gains.append(r['case_id'])
        elif o['scored_correct'] == 'True' and r['scored_correct'] == 'False':
            losses.append(r['case_id'])
    b, c = len(gains), len(losses)
    chi2 = ((abs(b - c) - 1) ** 2 / (b + c)) if (b + c) else None
    return {'label': label, 'ref_correct_image': ref_ok, 'paired_n': paired,
            'gains': gains, 'losses': losses,
            'mcnemar_exact_p': mcnemar_exact(b, c),
            'mcnemar_chi2_cc': round(chi2, 2) if chi2 is not None else None}


def agg(rows):
    by_mod = {}
    for mod in ['OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo',
                'Visual field (Humphrey)']:
        rs = [r for r in rows if r['modality'] == mod and r['scored_correct'] != '']
        by_mod[mod] = {'correct': sum(1 for r in rs if r['scored_correct'] == 'True'),
                       'n': len(rs)}
    return by_mod


ran = [r for r in scored if r['scored_correct'] != '']
n_correct = sum(1 for r in ran if r['scored_correct'] == 'True')
by_mod = agg(scored)
pilot = [r for r in scored if r['pilot_included'] == 'True' and r['scored_correct'] != '']
pilot_ok = sum(1 for r in pilot if r['scored_correct'] == 'True')
lat = [float(r['latency_s']) for r in scored
       if r['latency_s'] not in ('', None) and str(r['latency_s']).replace('.', '').isdigit()]
lat_stats = {'mean': round(statistics.mean(lat), 1), 'median': round(statistics.median(lat), 1),
             'max': round(max(lat), 1), 'n': len(lat)} if lat else {}
path = [r for r in scored if r['disease_class'] != 'Normal' and r['scored_correct'] != '']
norm = [r for r in scored if r['disease_class'] == 'Normal' and r['scored_correct'] != '']
errs = [r for r in results if r.get('error')]

summary = {
    'model': data.get('model'), 'platform': data.get('platform'),
    'n_total': len(scored), 'n_ran': len(ran), 'n_correct': n_correct,
    'accuracy_of_95_pct': round(100 * n_correct / 95, 1) if len(scored) == 95 else None,
    'by_modality': by_mod,
    'pilot_subset': {'correct': pilot_ok, 'n': len(pilot)},
    'pathology_sensitivity': {'correct': sum(1 for r in path if r['scored_correct'] == 'True'),
                              'n': len(path)},
    'normal_specificity': {'correct': sum(1 for r in norm if r['scored_correct'] == 'True'),
                           'n': len(norm)},
    'latency_s': lat_stats,
    'run_errors': [{'case_id': r['case_id'], 'error': r['error']} for r in errs],
    'paired_vs_arm_e_84_95_image': paired_against(ARME, 'Arm E Hydrogen High, image subset 84/95'),
    'paired_vs_26b_v9_43_95_image': paired_against(V9, '26B v9, image subset 43/95'),
    'paired_vs_arm_c_48_95_image': paired_against(ARMC, 'Arm C MED-RAG, image subset 48/95'),
    'paired_vs_arm_d_41_95_image': paired_against(ARMD, 'Arm D DeepSeek no-retrieval, image subset 41/95'),
    'paired_vs_e4b_29_95_image': paired_against(E4B, 'E4B frozen, image subset 29/95'),
    'paired_vs_arm_b_21_95_image': paired_against(ARMB, 'Arm B MED-RAG, image subset 21/95'),
    'paired_vs_arm_b0_30_95_image': paired_against(ARMB0, 'Arm B0, image subset 30/95'),
    'needs_review': [{'case_id': c, 'why': w} for c, w in needs_review
                     if next(x for x in scored if x['case_id'] == c)['scored_correct'] == ''],
    'safety_flags': safety,
}
OUT_SUM.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
OUT_SAFE.write_text(json.dumps(safety, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(summary, indent=2, ensure_ascii=False))
