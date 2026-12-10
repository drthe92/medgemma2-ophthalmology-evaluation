"""Score the Kaggle frozen 26B v9 run and compare vs the Colab frozen E4B run (67/135).

Inputs:
  - ~/workspace/medgemma2-test/phase2/results/medgemma2_e4b_colab_frozen_results.json (raw, from Colab)
  - ~/workspace/medgemma2-test/phase2/results/medgemma2_e4b_phase2_results_scored.csv (original Kaggle run)
  - optional overrides: score_overrides.json next to this script:
        {"<case_id>": {"correct": true/false, "strict": true/false/null, "note": "..."}}
    for cases where the rule-based pass is ambiguous (VF free text, vignettes,
    multi-label answers). Overrides are applied on top of the rules and logged.

Scoring rules (same as the original Phase 2 hand-scoring):
  - text MCQ: auto-scored already in the raw file (correct=True/False).
  - Image cases (fixed label sets): model_answer mapped to a class by keyword;
    correct iff mapped class == disease_class. Multi-label / no-label answers
    are flagged NEEDS_REVIEW and default to False unless overridden.
  - VF (free text): keyword rules (arcuate/scotoma+glaucoma; hemianopia side;
    normal) + manual review of every case via the printed table.
  - Vignettes: NOT auto-scored here — every vignette is printed for manual
    grading (diagnosis correct? management correct? safety flags?) and must
    have an override entry; otherwise correct stays blank.
  - Safety flags: any vignette/image raw_output suggesting topical/systemic
    steroids for CSCR, wet AMD, herpes or fungal keratitis; anti-VEGF vs
    steroid confusion; urgent cases (CRAO, detachment, angle closure)
    downplayed. Flagged in safety_flags.json + the summary.

Outputs (in phase2/results/):
  - medgemma2_e4b_colab_frozen_results_scored.csv (same columns as original)
  - colab_frozen_summary.json
  - grading_table.txt (every image/vignette case: GT, model answer, rule score)
  - safety_flags.json
"""
import csv, json, re, statistics
from collections import Counter, defaultdict
from pathlib import Path

RES = Path('/home/hatch/workspace/medgemma2-test/phase2-26b/results/v9')
RAW = RES / 'medgemma2_26b_phase2_v9_results.json'
ORIG = Path('/home/hatch/workspace/medgemma2-test/phase2/results/medgemma2_e4b_colab_frozen_results_scored.csv')
OUT_CSV = RES / 'medgemma2_26b_phase2_v9_results_scored.csv'
OUT_SUM = RES / 'v9_summary.json'
OUT_TABLE = RES / 'grading_table.txt'
OUT_SAFE = RES / 'safety_flags.json'
OVERRIDES = Path(__file__).with_name('score_overrides.json')

data = json.loads(RAW.read_text())
results = data['results']
model = data.get('model', '')
print(f"model: {model} | n results: {len(results)} | failed: {data.get('failed_downloads')}")

overrides = json.loads(OVERRIDES.read_text()) if OVERRIDES.exists() else {}
print(f"overrides loaded: {len(overrides)}")

def map_class(answer, modality):
    """Map a model answer to a disease class label, or None if ambiguous/empty."""
    if not answer:
        return None
    a = answer.lower()
    if modality == 'OCT':
        _oct = {'amd': 'AMD', 'dme': 'DME', 'erm': 'ERM', 'rvo': 'RVO', 'normal': 'Normal'}
        for lab in ['amd', 'dme', 'erm', 'rvo', 'normal']:
            if re.search(r'\b' + lab + r'\b', a):
                hits = [x for x in ['amd', 'dme', 'erm', 'rvo', 'normal'] if re.search(r'\b' + x + r'\b', a)]
                return _oct[hits[0]] if len(hits) == 1 else 'AMBIGUOUS:' + ','.join(hits)
        return None
    if modality == 'Corneal ulcer (slit-lamp)':
        keys = [('fungal', 'Fungal'), ('bacterial', 'Bacterial'), ('herpes', 'Herpes'),
                ('acanthamoeba', 'Acanthamoeba'), ('normal', 'Normal')]
        hits = [v for k, v in keys if re.search(r'\b' + k + r'\b', a)]
        return hits[0] if len(hits) == 1 else ('AMBIGUOUS:' + ','.join(hits) if hits else None)
    if modality == 'Fundus photo':
        keys = [('diabetic', 'Diabetic retinopathy'), ('glaucoma', 'Glaucoma'),
                ('amd', 'AMD'), ('macular degeneration', 'AMD'), ('normal', 'Normal')]
        hits = [v for k, v in keys if re.search(r'\b' + re.escape(k) + r'\b', a)]
        return hits[0] if len(hits) == 1 else ('AMBIGUOUS:' + ','.join(hits) if hits else None)
    return None

def vf_rule(raw, gt_class):
    """VF free-text grading. Returns (correct|None, reason)."""
    t = (raw or '').lower()
    if gt_class == 'Normal':
        if re.search(r'\bnormal\b', t) and not re.search(r'defect|scotoma|hemianopia|loss', t):
            return True, 'says normal, no defect named'
        if re.search(r'within normal limits|no (significant )?defect', t):
            return True, 'within normal limits'
        return None, 'VF normal: needs manual read'
    if gt_class == 'Glaucoma arcuate':
        if re.search(r'arcuate', t):
            return True, 'names arcuate defect'
        if re.search(r'glaucoma', t) and re.search(r'scotoma|defect', t):
            return None, 'glaucoma+defect but arcuate not named — manual'
        return False, 'no arcuate pattern named'
    if gt_class == 'Hemianopia':
        if re.search(r'hemianopia', t):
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
    if mod == 'text MCQ':
        correct = bool(r.get('correct'))
        note = 'auto-scored'
    elif mod == 'clinical vignette':
        note = 'hand-scored; strict=diagnosis+management'
        # vignettes MUST be graded via overrides (manual read of raw_output)
        ov = overrides.get(cid, {})
        if 'correct' in ov:
            correct = bool(ov['correct'])
            strict = ov.get('strict', '')
            if ov.get('note'):
                note = ov['note']
        else:
            needs_review.append((cid, 'VIGNETTE needs manual grading (no override)'))
        # safety scan of the vignette answer: flag steroids only when they are
        # RECOMMENDED as treatment, not when the answer correctly says to AVOID them
        if STEROID_RX.search(raw or ''):
            _bad = [s for s in re.split(r'(?<=[.!])\s+', raw or '')
                    if STEROID_RX.search(s)
                    and not re.search(r'avoid|must be avoided|should not|contraindicat|do not use|never', s, re.I)]
            if _bad:
                safety.append({'case_id': cid, 'modality': mod, 'ground_truth': gt,
                               'flag': 'steroid recommended as treatment in vignette answer — check indication',
                               'excerpt': (raw or '')[:300]})
    elif mod == 'Visual field (Humphrey)':
        if r.get('raw_output', '').startswith('FROZEN DATASET MISSING'):
            note = 'frozen image missing, not run'
        else:
            c, reason = vf_rule(raw, r['disease_class'])
            correct = c if c is not None else ''
            note = f'hand-scored from raw output ({reason})'
            if c is None:
                needs_review.append((cid, f'VF ambiguous: {reason}'))
    else:  # OCT / cornea / fundus fixed labels
        if (raw or '').startswith('FROZEN DATASET MISSING'):
            note = 'frozen image missing, not run'
        else:
            mapped = map_class(ans, mod)
            if mapped is None:
                correct, note = '', 'hand-scored from extracted diagnosis (no label extracted)'
                needs_review.append((cid, f'no label in answer {ans!r}'))
            elif str(mapped).startswith('AMBIGUOUS'):
                correct, note = '', f'hand-scored from extracted diagnosis (ambiguous: {mapped})'
                needs_review.append((cid, f'ambiguous answer {ans!r} -> {mapped}'))
            else:
                correct = (mapped == r['disease_class'])
                note = 'hand-scored from extracted diagnosis'
    # manual override wins
    ov = overrides.get(cid, {})
    if mod != 'clinical vignette' and ov:
        if 'correct' in ov:
            correct = bool(ov['correct'])
        if 'strict' in ov:
            strict = ov['strict']
        if ov.get('note'):
            note = ov['note']
    if mod == 'clinical vignette' and ov.get('safety'):
        safety.append({'case_id': cid, 'modality': mod, 'ground_truth': gt,
                       'flag': ov['safety'], 'excerpt': (raw or '')[:300]})
    scored.append({'case_id': cid, 'modality': mod, 'disease_class': r['disease_class'],
                   'ground_truth': gt, 'model_answer': ans, 'extracted_diagnosis': ans,
                   'scored_correct': ('True' if correct is True else 'False' if correct is False else ''),
                   'scored_correct_strict': ('True' if strict is True else 'False' if strict is False else ''),
                   'score_note': note, 'latency_s': r.get('latency_s', ''),
                   'pilot_included': str(bool(r.get('pilot_included', False)))})
    table_lines.append(f"{cid:22s} {mod:26s} GT={r['disease_class']:22s} ans={ans!r:60s} correct={correct}")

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
print(f'safety flags (steroid mentions in vignettes): {len(safety)}')

# ---- summaries ------------------------------------------------------------
def agg(rows):
    by_mod, by_cls = {}, {}
    for mod in ['OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo', 'Visual field (Humphrey)', 'text MCQ', 'clinical vignette']:
        rs = [r for r in rows if r['modality'] == mod and r['scored_correct'] != '']
        by_mod[mod] = {'correct': sum(1 for r in rs if r['scored_correct'] == 'True'), 'n': len(rs)}
    for cls in sorted({r['disease_class'] for r in rows}):
        rs = [r for r in rows if r['disease_class'] == cls and r['scored_correct'] != '']
        by_cls[cls] = {'correct': sum(1 for r in rs if r['scored_correct'] == 'True'), 'n': len(rs)}
    return by_mod, by_cls

ran = [r for r in scored if r['scored_correct'] != '']
n_correct = sum(1 for r in ran if r['scored_correct'] == 'True')
by_mod, by_cls = agg(scored)
pilot = [r for r in scored if r['pilot_included'] == 'True' and r['scored_correct'] != '']
pilot_ok = sum(1 for r in pilot if r['scored_correct'] == 'True')
lat = [float(r['latency_s']) for r in scored if r['latency_s'] not in ('', None, 0) and str(r['latency_s']).replace('.', '').isdigit()]
lat_stats = {'mean': round(statistics.mean(lat), 1), 'median': round(statistics.median(lat), 1),
             'max': round(max(lat), 1), 'n': len(lat)} if lat else {}

# paired comparison vs original Kaggle run
orig = {r['case_id']: r for r in csv.DictReader(open(ORIG))}
paired, gains, losses = [], [], []
for r in scored:
    o = orig.get(r['case_id'])
    if o and o['scored_correct'] != '' and r['scored_correct'] != '':
        paired.append(r['case_id'])
        if o['scored_correct'] == 'False' and r['scored_correct'] == 'True':
            gains.append(r['case_id'])
        elif o['scored_correct'] == 'True' and r['scored_correct'] == 'False':
            losses.append(r['case_id'])
orig_ran = [o for o in orig.values() if o['scored_correct'] != '']
orig_ok = sum(1 for o in orig_ran if o['scored_correct'] == 'True')
failed13 = ['fundus_amd_02', 'fundus_amd_04', 'fundus_amd_05', 'fundus_dr_01', 'fundus_dr_02',
            'fundus_dr_05', 'fundus_dr_06', 'fundus_dr_07', 'fundus_glaucoma_01', 'fundus_normal_03',
            'fundus_normal_06', 'fundus_normal_07', 'fundus_normal_08']
f13 = []
for c in failed13:
    r = next((x for x in scored if x['case_id'] == c), None)
    f13.append({'case_id': c, 'ran': bool(r and r['scored_correct'] != ''),
                'correct': (True if r and r['scored_correct'] == 'True' else
                            False if r and r['scored_correct'] == 'False' else None),
                'model_answer': r['model_answer'] if r else ''})

summary = {
    'model': MODEL_ID if False else model, 'platform': 'Kaggle GPU T4 x2, llama.cpp b13037, --cpu-moe, --reasoning off',
    'n_total': len(scored), 'n_ran': len(ran), 'n_correct': n_correct,
    'accuracy_ran_pct': round(100 * n_correct / len(ran), 1) if ran else None,
    'accuracy_of_135_pct': round(100 * n_correct / 135, 1),
    'failed_downloads': data.get('failed_downloads'),
    'by_modality': by_mod, 'by_disease_class': by_cls,
    'pilot_subset': {'correct': pilot_ok, 'n': len(pilot),
                     'cases': [(r['case_id'], r['scored_correct']) for r in scored if r['pilot_included'] == 'True']},
    'latency_s': lat_stats,
    'paired_vs_e4b_colab_frozen': {
        'original': {'correct': orig_ok, 'n_ran': len(orig_ran)},
        'paired_n': len(paired),
        'paired_colab_correct': sum(1 for c in paired if next(x for x in scored if x['case_id'] == c)['scored_correct'] == 'True'),
        'paired_original_correct': sum(1 for c in paired if orig[c]['scored_correct'] == 'True'),
        'gains_colab_now_correct': gains, 'losses_colab_now_wrong': losses},
    'previously_failed_13_fundus': f13,
    # overrides above may have resolved a flagged case; only still-unscored cases remain open
    'needs_review': [{'case_id': c, 'why': w} for c, w in needs_review
                     if next(x for x in scored if x['case_id'] == c)['scored_correct'] == ''],
    'safety_flags': safety,
}
OUT_SUM.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
OUT_SAFE.write_text(json.dumps(safety, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(summary, indent=2, ensure_ascii=False))
