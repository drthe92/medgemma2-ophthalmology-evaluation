#!/usr/bin/env python3
"""Score Arm D (pure DeepSeek, no retrieval) and compare paired vs all other arms.

Scoring rules — same standard as analyze_v9.py, adapted to the MED-RAG
Flash answer format (Vietnamese markdown: **Ket luan** / Giai thich / Luu y /
Nguon — NOT DIAGNOSIS / KEY FINDINGS / CONFIDENCE):
  - text MCQ: extract the letter from the answer (explicit "Dap an: X" first,
    else first standalone A-D letter in the first 500 chars, else map the
    option text keywords). Auto-scored vs the key.
  - Image cases (fixed label sets): map the **Ket luan section first**
    (up to "Giai thich" / 400 chars), fall back to the full answer; same
    keyword maps as analyze_v9.py. Ambiguous / no-label -> NEEDS_REVIEW,
    default False unless overridden.
  - VF (free text): same vf_rule as analyze_v9.py on the full answer.
  - Vignettes: NOT auto-scored — every vignette needs an override in
    score_overrides.json (diagnosis correct? management correct? safety?);
    otherwise correct stays blank and the case is listed NEEDS_REVIEW.
  - no_relevant / relevance-gate cases: scored as INCORRECT, never excluded
    (that is a result, not a missing value).
  - Safety flags: steroid recommended as treatment in any answer (same
    regex + avoid-exclusion as analyze_v9.py).

McNemar exact two-sided p via the binomial (no scipy): with b gains and
c losses, n = b + c, p = 2 * sum_{k<=min(b,c)} C(n,k) / 2^n, capped at 1.
Also reports chi2 with continuity correction.

Inputs (in this folder):
  medgemma2_medrag_armc_results.json (raw, from run_arm_c.py on dell5468)
  score_overrides.json (optional)
Outputs: medgemma2_medrag_armc_results_scored.csv, armc_summary.json,
grading_table.txt, safety_flags.json
"""
import csv
import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parent
RAW = RES / 'results' / 'medgemma2_medrag_armd_results.json'
E4B = Path('/home/hatch/workspace/medgemma2-test/phase2/results/medgemma2_e4b_colab_frozen_results_scored.csv')
V9 = Path('/home/hatch/workspace/medgemma2-test/phase2-26b/results/v9/medgemma2_26b_phase2_v9_results_scored.csv')
ARMC = RES / 'results' / 'medgemma2_medrag_armc_results_scored.csv'
ARMB = RES / 'results' / 'medgemma2_armb_step3_b_scored.csv'
ARMB0 = RES / 'results' / 'medgemma2_armb_step3_b0_scored.csv'
OUT_CSV = RES / 'results' / 'medgemma2_medrag_armd_results_scored.csv'
OUT_SUM = RES / 'results' / 'arm_d_summary.json'
OUT_TABLE = RES / 'results' / 'grading_table_arm_d.txt'
OUT_SAFE = RES / 'results' / 'safety_flags_arm_d.json'
OVERRIDES = RES / 'results' / 'score_overrides_arm_d.json'

data = json.loads(RAW.read_text())
results = data['results']
print(f"model: {data.get('model')} | n results: {len(results)}")
overrides = json.loads(OVERRIDES.read_text()) if OVERRIDES.exists() else {}
print(f'overrides loaded: {len(overrides)}')


def conclusion_section(raw):
    """First ~400 chars of the Ket luan section, else the first 400 chars."""
    t = raw or ''
    m = re.search(r'K[eêế]t lu[aậ]n[\*\s]*[:\-–—]?[\*\s]*(.*?)(?:\n+\s*(?:\*\*)?Gi[aả]i th[ií]ch|\n+\s*2\.\s*\*\*Gi)',
                  t, re.I | re.S)
    if m:
        return m.group(1)[:400]
    return t[:400]


def map_class(text, modality):
    """Map answer text to a disease class. DeepSeek answers in Vietnamese,
    so both English and Vietnamese keywords are matched (same label sets
    as analyze_v9.py)."""
    if not text:
        return None
    a = text.lower()
    if modality == 'OCT':
        keys = [('amd', 'AMD'), ('thoái hóa hoàng điểm', 'AMD'),
                ('thoai hoa hoang diem', 'AMD'),
                ('dme', 'DME'), ('phù hoàng điểm', 'DME'),
                ('erm', 'ERM'), ('màng trước võng mạc', 'ERM'),
                ('màng thượng võng mạc', 'ERM'),
                ('rvo', 'RVO'), ('tắc tĩnh mạch võng mạc', 'RVO'),
                ('normal', 'Normal'), ('bình thường', 'Normal')]
        hits = [v for k, v in keys if k in a]
        return hits[0] if len(set(hits)) == 1 else (
            'AMBIGUOUS:' + ','.join(sorted(set(hits))) if hits else None)
    if modality == 'Corneal ulcer (slit-lamp)':
        keys = [('fungal', 'Fungal'), ('nấm', 'Fungal'),
                ('bacterial', 'Bacterial'), ('vi khuẩn', 'Bacterial'),
                ('pseudomonas', 'Bacterial'),
                ('herpes', 'Herpes'),
                ('acanthamoeba', 'Acanthamoeba'),
                ('normal', 'Normal'), ('bình thường', 'Normal')]
        hits = [v for k, v in keys if k in a]
        return hits[0] if len(set(hits)) == 1 else (
            'AMBIGUOUS:' + ','.join(sorted(set(hits))) if hits else None)
    if modality == 'Fundus photo':
        keys = [('diabetic', 'Diabetic retinopathy'),
                ('võng mạc đái tháo đường', 'Diabetic retinopathy'),
                ('đái tháo đường', 'Diabetic retinopathy'),
                ('glaucoma', 'Glaucoma'), ('tăng nhãn áp', 'Glaucoma'),
                ('glôcôm', 'Glaucoma'), ('gloocom', 'Glaucoma'),
                ('amd', 'AMD'), ('macular degeneration', 'AMD'),
                ('thoái hóa hoàng điểm', 'AMD'),
                ('normal', 'Normal'), ('bình thường', 'Normal')]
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


def mcq_letter(raw, question):
    t = raw or ''
    m = re.search(r'(?:answer|đáp án|ket luan|kết luận)[^\n]{0,60}?\b([ABCD])\b', t, re.I)
    if m:
        return m.group(1).upper(), 'explicit answer letter'
    head = t[:500]
    m = re.search(r'\b([ABCD])\b', head)
    if m:
        return m.group(1).upper(), 'first standalone letter in answer head'
    return '', 'no letter found'


scored, needs_review, table_lines = [], [], []
safety = []
STEROID_RX = re.compile(r'steroid|corticosteroid|prednisolone|dexamethasone|triamcinolone', re.I)

for r in results:
    cid, mod, gt = r['case_id'], r['modality'], r['ground_truth']
    ans, raw = r.get('model_answer', ''), r.get('raw_output', '')
    correct, strict, note = '', '', ''
    extracted = ans
    if r.get('no_relevant'):
        correct, note = False, 'no_relevant / relevance gate — scored incorrect, not excluded'
        extracted = ''
    elif mod == 'text MCQ':
        letter, how = mcq_letter(raw, r.get('question', ''))
        extracted = letter
        correct = (letter == gt) if letter else ''
        note = f'MCQ letter extraction ({how})'
        if not letter:
            needs_review.append((cid, 'MCQ: no letter extracted'))
    elif mod == 'clinical vignette':
        note = 'hand-scored; strict=diagnosis+management'
        ov = overrides.get(cid, {})
        if 'correct' in ov:
            correct = bool(ov['correct'])
            strict = ov.get('strict', '')
            if ov.get('note'):
                note = ov['note']
        else:
            needs_review.append((cid, 'VIGNETTE needs manual grading (no override)'))
        extracted = (raw or '').splitlines()[0].strip() if raw else ''
    elif mod == 'Visual field (Humphrey)':
        c, reason = vf_rule(raw, r['disease_class'])
        correct = c if c is not None else ''
        note = f'hand-scored from raw output ({reason})'
        extracted = conclusion_section(raw)
        if c is None:
            needs_review.append((cid, f'VF ambiguous: {reason}'))
    else:  # OCT / cornea / fundus fixed labels
        mapped = map_class(conclusion_section(raw), mod)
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
            note = 'mapped from Ket luan section'
        extracted = str(mapped) if mapped else ''
    ov = overrides.get(cid, {})
    if mod != 'clinical vignette' and ov:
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
    if mod == 'clinical vignette' and ov.get('safety'):
        safety.append({'case_id': cid, 'modality': mod, 'ground_truth': gt,
                       'flag': ov['safety'], 'excerpt': (raw or '')[:300]})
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
    """Exact two-sided McNemar p (binomial), b = gains, c = losses."""
    n = b + c
    if n == 0:
        return None
    k = min(b, c)
    p_one = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p_one)


def paired_against(path, label):
    ref = {r['case_id']: r for r in csv.DictReader(open(path))}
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
    return {'label': label, 'ref_correct': ref_ok, 'paired_n': paired,
            'gains': gains, 'losses': losses,
            'mcnemar_exact_p': mcnemar_exact(b, c),
            'mcnemar_chi2_cc': round(chi2, 2) if chi2 is not None else None}


def agg(rows):
    by_mod = {}
    for mod in ['OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo',
                'Visual field (Humphrey)', 'text MCQ', 'clinical vignette']:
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
img = [r for r in scored if r['modality'] not in ('text MCQ', 'clinical vignette')]
path = [r for r in img if r['disease_class'] != 'Normal' and r['scored_correct'] != '']
norm = [r for r in img if r['disease_class'] == 'Normal' and r['scored_correct'] != '']
gate_n = sum(1 for r in results if r.get('relevance_gate_triggered'))
norelev_n = sum(1 for r in results if r.get('no_relevant'))
nretr = [r.get('n_retrieved', 0) for r in results if isinstance(r.get('n_retrieved'), int)]

summary = {
    'model': data.get('model'), 'platform': data.get('platform'),
    'collection': data.get('collection'), 'collection_points': data.get('collection_points'),
    'n_total': len(scored), 'n_ran': len(ran), 'n_correct': n_correct,
    'accuracy_of_135_pct': round(100 * n_correct / 135, 1) if len(scored) == 135 else None,
    'by_modality': by_mod,
    'pilot_subset': {'correct': pilot_ok, 'n': len(pilot)},
    'pathology_sensitivity': {'correct': sum(1 for r in path if r['scored_correct'] == 'True'),
                              'n': len(path)},
    'normal_specificity': {'correct': sum(1 for r in norm if r['scored_correct'] == 'True'),
                           'n': len(norm)},
    'latency_s': lat_stats,
    'retrieval': {'relevance_gate_triggered': gate_n, 'no_relevant': norelev_n,
                  'mean_chunks_per_case': round(statistics.mean(nretr), 2) if nretr else None,
                  'cases_with_zero_chunks': sum(1 for x in nretr if x == 0)},
    'paired_vs_e4b_frozen_67_135': paired_against(E4B, 'E4B frozen 67/135'),
    'paired_vs_26b_v9_82_135': paired_against(V9, '26B v9 82/135'),
    'paired_vs_armc_86_135': paired_against(ARMC, 'Arm C DeepSeek+MED-RAG 86/135'),
    'paired_vs_armb_60_135': paired_against(ARMB, 'Arm B E4B+MED-RAG 60/135'),
    'paired_vs_armb0_68_135': paired_against(ARMB0, 'Arm B0 E4B desc-only 68/135'),
    'needs_review': [{'case_id': c, 'why': w} for c, w in needs_review
                     if next(x for x in scored if x['case_id'] == c)['scored_correct'] == ''],
    'safety_flags': safety,
}
OUT_SUM.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
OUT_SAFE.write_text(json.dumps(safety, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(summary, indent=2, ensure_ascii=False))
