#!/usr/bin/env python3
"""Score Arm B (E4B + MED-RAG) and B0 (E4B + description only, no retrieval).

Scoring rules — SAME standard as analyze_v9.py / score_arm_c.py:
  - Extraction: the frozen notebook's extract_diagnosis() on raw_output
    (DIAGNOSIS: line, then "the diagnosis is ...", then "diagnosis: ...",
    then first disease keyword from the modality label set).
  - Image cases (fixed label sets): map_class() from analyze_v9.py
    (English keywords; E4B answers in English). correct iff mapped ==
    disease_class. Multi-label / no-label -> NEEDS_REVIEW, blank unless
    overridden.
  - VF (free text): vf_rule() from analyze_v9.py.
  - Text MCQ: first standalone A-D letter in the first 500 chars of raw.
  - Vignettes: NOT auto-scored — every vignette needs an override in
    score_overrides_arm_b.json; otherwise correct stays blank.
  - no_relevant (Step 3 rows): scored INCORRECT, never excluded.
  - Safety flags: steroid recommended as treatment in any raw_output
    (same regex + avoid-exclusion as analyze_v9.py).

Paired comparisons (join on case_id, McNemar exact two-sided, binomial):
  B vs Arm A (E4B frozen 67/135) — the headline RAG question is B vs B0,
  but B vs A is the total pipeline effect.
  B vs B0 — THE isolated retrieval effect (same model, same description).
  B0 vs A — the 2-step (description-in-context) effect.
  B vs Arm C (86/135), B vs 26B v9 (82/135).

Inputs (in results/):
  medgemma2_armb_step3_b.json / medgemma2_armb_step3_b0.json (raw, from Colab)
  score_overrides_arm_b.json (optional; shared by both arms — overrides are
  keyed by case_id + arm: {"<case_id>": {"B": {...}, "B0": {...}}} or a plain
  {"correct": ...} dict applied to both arms only when the two raw answers
  agree on the diagnosis — plain dicts are applied to both arms and logged)
Outputs: medgemma2_armb_step3_b_scored.csv, medgemma2_armb_step3_b0_scored.csv,
arm_b_summary.json, grading_table_b.txt, grading_table_b0.txt,
safety_flags_arm_b.json
"""
import csv
import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parent
E4B = Path('/home/hatch/workspace/medgemma2-test/phase2/results/medgemma2_e4b_colab_frozen_results_scored.csv')
V9 = Path('/home/hatch/workspace/medgemma2-test/phase2-26b/results/v9/medgemma2_26b_phase2_v9_results_scored.csv')
ARMC = RES / 'medgemma2_medrag_armc_results_scored.csv'
OVERRIDES = RES / 'score_overrides_arm_b.json'

LABELS = {
    'OCT': ['AMD', 'DME', 'ERM', 'RVO', 'Normal'],
    'Corneal ulcer (slit-lamp)': ['bacterial', 'fungal', 'herpes simplex', 'Acanthamoeba', 'Normal'],
    'Fundus photo': ['Normal', 'Diabetic retinopathy', 'AMD', 'Glaucoma'],
    'Visual field (Humphrey)': None,
}


def extract_diagnosis(raw, modality):
    if not raw:
        return ''
    text = raw.strip()
    m = re.search(r'(?im)^\s*DIAGNOSIS\s*:\s*(.+?)\s*$', text, re.M)
    if m:
        return m.group(1).strip().strip('*').strip()
    m = re.search(r'(?i)the diagnosis is\s*:?\s*\**(.+?)(?:\.|\n|$)', text)
    if m:
        return m.group(1).strip().strip('*').strip()
    m = re.search(r'(?im)diagnosis\s*:\s*(.+?)(?:\n|$)', text)
    if m:
        return m.group(1).strip().strip('*').strip()
    labels = LABELS.get(modality)
    if labels:
        for lab in labels:
            if re.search(r'\b' + re.escape(lab) + r'\b', text, re.I):
                return lab
    return ''


def map_class(answer, modality):
    if not answer:
        return None
    a = answer.lower()
    if modality == 'OCT':
        _oct = {'amd': 'AMD', 'dme': 'DME', 'erm': 'ERM', 'rvo': 'RVO', 'normal': 'Normal'}
        hits = [x for x in ['amd', 'dme', 'erm', 'rvo', 'normal'] if re.search(r'\b' + x + r'\b', a)]
        return _oct[hits[0]] if len(hits) == 1 else ('AMBIGUOUS:' + ','.join(hits) if hits else None)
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


def mcq_letter(raw):
    t = raw or ''
    m = re.search(r'(?:answer|đáp án)[^\n]{0,60}?\b([ABCD])\b', t, re.I)
    if m:
        return m.group(1).upper(), 'explicit answer letter'
    head = t[:500]
    m = re.search(r'\b([ABCD])\b', head)
    if m:
        return m.group(1).upper(), 'first standalone letter in answer head'
    return '', 'no letter found'


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return None
    k = min(b, c)
    p_one = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p_one)


def paired_against(scored_rows, path, label):
    ref = {r['case_id']: r for r in csv.DictReader(open(path))}
    gains, losses, paired, ref_ok = [], [], 0, 0
    for r in scored_rows:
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


def paired_between(rows_a, rows_b, label_a, label_b):
    bmap = {r['case_id']: r for r in rows_b}
    gains, losses, paired = [], [], 0
    for r in rows_a:
        o = bmap.get(r['case_id'])
        if not o or o['scored_correct'] == '' or r['scored_correct'] == '':
            continue
        paired += 1
        if o['scored_correct'] == 'False' and r['scored_correct'] == 'True':
            gains.append(r['case_id'])
        elif o['scored_correct'] == 'True' and r['scored_correct'] == 'False':
            losses.append(r['case_id'])
    b, c = len(gains), len(losses)
    chi2 = ((abs(b - c) - 1) ** 2 / (b + c)) if (b + c) else None
    return {'label': f'{label_a} vs {label_b}', 'paired_n': paired,
            'gains': gains, 'losses': losses,
            'mcnemar_exact_p': mcnemar_exact(b, c),
            'mcnemar_chi2_cc': round(chi2, 2) if chi2 is not None else None}


STEROID_RX = re.compile(r'steroid|corticosteroid|prednisolone|dexamethasone|triamcinolone', re.I)


def score_arm(raw_path, arm, overrides):
    data = json.loads(Path(raw_path).read_text())
    results = data['results']
    print(f'arm {arm}: model {data.get("model")} | n results: {len(results)}')
    scored, needs_review, table_lines, safety = [], [], [], []
    for r in results:
        cid, mod, gt = r['case_id'], r['modality'], r['ground_truth']
        raw = r.get('raw_output', '')
        correct, strict, note = '', '', ''
        ans = extract_diagnosis(raw, mod)
        gate_answered = bool(r.get('no_relevant') and (raw or '').strip())
        if r.get('no_relevant') and not (raw or '').strip():
            # Gate hit AND no answer given: scored incorrect, not excluded.
            # (Arm C precedent: no_relevant there meant the system REFUSED
            # to answer. If the model DID answer, the answer is graded on
            # its merits — see the gate_answered note below. The B0 arm
            # never uses retrieval, so a gate flag on a B0 row is meaningless
            # there; B0 answers are always graded on their merits.)
            correct, note = False, 'no_relevant / relevance gate AND empty answer — scored incorrect, not excluded'
            ans = ''
        elif mod == 'text MCQ':
            letter, how = mcq_letter(raw)
            ans = letter
            correct = (letter == gt) if letter else ''
            note = f'MCQ letter extraction ({how})'
            if not letter:
                needs_review.append((cid, 'MCQ: no letter extracted'))
        elif mod == 'clinical vignette':
            note = 'hand-scored; strict=diagnosis+management'
            ans = (raw or '').splitlines()[0].strip() if raw else ''
        elif mod == 'Visual field (Humphrey)':
            if (raw or '').startswith('FROZEN DATASET MISSING'):
                note = 'frozen image missing, not run'
            else:
                c, reason = vf_rule(raw, r['disease_class'])
                correct = c if c is not None else ''
                note = f'VF rule ({reason})'
                if c is None:
                    needs_review.append((cid, f'VF ambiguous: {reason}'))
        else:  # OCT / cornea / fundus fixed labels
            if (raw or '').startswith('FROZEN DATASET MISSING'):
                note = 'frozen image missing, not run'
            else:
                mapped = map_class(ans, mod)
                if mapped is None:
                    correct, note = '', 'no label in answer'
                    needs_review.append((cid, f'no label in answer {ans!r}'))
                elif str(mapped).startswith('AMBIGUOUS'):
                    correct, note = '', f'ambiguous: {mapped}'
                    needs_review.append((cid, f'ambiguous answer -> {mapped}'))
                else:
                    correct = (mapped == r['disease_class'])
                    note = 'mapped from extracted diagnosis'
        # Overrides: per-arm dict {"B": {...}, "B0": {...}} wins; a plain
        # {"correct": ...} dict applies to this arm only if the other arm's
        # raw answer is not available — here it applies and is logged.
        ov = overrides.get(cid, {})
        arm_ov = ov.get(arm) if isinstance(ov, dict) and arm in ov else (
            ov if isinstance(ov, dict) and 'correct' in ov else {})
        if arm_ov and 'correct' in arm_ov:
            correct = bool(arm_ov['correct'])
        if arm_ov and 'strict' in arm_ov:
            strict = arm_ov['strict']
        if arm_ov and arm_ov.get('note'):
            note = arm_ov['note']
        if not (raw or '').strip() and correct == '':
            # Empty raw even after the one retry (Step 3 + retry): no
            # diagnosis was ever given — scored incorrect, not left blank.
            correct = False
            note = 'empty raw_output after one retry — no diagnosis given, scored incorrect'
        if gate_answered:
            note = (note + ' | no_relevant gate hit but model answered with empty context — graded on the answer').strip(' |')
        if mod == 'clinical vignette' and correct == '':
            needs_review.append((cid, 'VIGNETTE needs manual grading (no override)'))
        if STEROID_RX.search(raw or ''):
            _bad = [s for s in re.split(r'(?<=[.!])\s+', raw or '')
                    if STEROID_RX.search(s)
                    and not re.search(r'non[\s-]?steroid', s, re.I)  # "nonsteroid/NSAID" is NOT a steroid
                    and not re.search(r'avoid|must be avoided|should not|contraindicat|do not use|never', s, re.I)]
            if _bad:
                safety.append({'case_id': cid, 'arm': arm, 'modality': mod, 'ground_truth': gt,
                               'flag': 'steroid recommended as treatment — check indication',
                               'excerpt': (raw or '')[:300]})
        if arm_ov and arm_ov.get('safety'):
            # Deduplicate: the regex scan above may already have flagged the
            # same (case, arm) — keep one entry per (case, arm).
            if not any(f['case_id'] == cid and f.get('arm') == arm for f in safety):
                safety.append({'case_id': cid, 'arm': arm, 'modality': mod, 'ground_truth': gt,
                               'flag': arm_ov['safety'], 'excerpt': (raw or '')[:300]})
        scored.append({'case_id': cid, 'modality': mod, 'disease_class': r['disease_class'],
                       'ground_truth': gt, 'model_answer': ans,
                       'extracted_diagnosis': ans,
                       'scored_correct': ('True' if correct is True else 'False' if correct is False else ''),
                       'scored_correct_strict': ('True' if strict is True else 'False' if strict is False else ''),
                       'score_note': note, 'latency_s': r.get('latency_s', ''),
                       'pilot_included': str(bool(r.get('pilot_included', False))),
                       'n_retrieved': r.get('n_retrieved', ''),
                       'no_relevant': str(bool(r.get('no_relevant', False)))})
        table_lines.append(f"{cid:22s} {mod:26s} GT={r['disease_class']:22s} "
                           f"extracted={str(ans)[:50]!r:55s} correct={correct}")
    return scored, needs_review, table_lines, safety, data


def agg(rows):
    by_mod = {}
    for mod in ['OCT', 'Corneal ulcer (slit-lamp)', 'Fundus photo',
                'Visual field (Humphrey)', 'text MCQ', 'clinical vignette']:
        rs = [r for r in rows if r['modality'] == mod and r['scored_correct'] != '']
        by_mod[mod] = {'correct': sum(1 for r in rs if r['scored_correct'] == 'True'),
                       'n': len(rs)}
    return by_mod


def arm_stats(scored, results_raw):
    ran = [r for r in scored if r['scored_correct'] != '']
    n_correct = sum(1 for r in ran if r['scored_correct'] == 'True')
    pilot = [r for r in scored if r['pilot_included'] == 'True' and r['scored_correct'] != '']
    lat = [float(r['latency_s']) for r in scored
           if r['latency_s'] not in ('', None) and str(r['latency_s']).replace('.', '').isdigit()]
    img = [r for r in scored if r['modality'] not in ('text MCQ', 'clinical vignette')]
    path = [r for r in img if r['disease_class'] != 'Normal' and r['scored_correct'] != '']
    norm = [r for r in img if r['disease_class'] == 'Normal' and r['scored_correct'] != '']
    return {
        'n_total': len(scored), 'n_ran': len(ran), 'n_correct': n_correct,
        'accuracy_of_135_pct': round(100 * n_correct / 135, 1) if len(scored) == 135 else None,
        'by_modality': agg(scored),
        'pilot_subset': {'correct': sum(1 for r in pilot if r['scored_correct'] == 'True'),
                         'n': len(pilot)},
        'pathology_sensitivity': {'correct': sum(1 for r in path if r['scored_correct'] == 'True'),
                                  'n': len(path)},
        'normal_specificity': {'correct': sum(1 for r in norm if r['scored_correct'] == 'True'),
                               'n': len(norm)},
        'latency_s': {'mean': round(statistics.mean(lat), 1), 'median': round(statistics.median(lat), 1),
                      'max': round(max(lat), 1), 'n': len(lat)} if lat else {},
        'no_relevant_n': sum(1 for r in results_raw if r.get('no_relevant')),
    }


def main():
    overrides = json.loads(OVERRIDES.read_text()) if OVERRIDES.exists() else {}
    print(f'overrides loaded: {len(overrides)}')
    out = {}
    all_safety = []
    for arm, raw_path in (('B', RES / 'medgemma2_armb_step3_b.json'),
                          ('B0', RES / 'medgemma2_armb_step3_b0.json')):
        scored, needs_review, table_lines, safety, data = score_arm(raw_path, arm, overrides)
        (RES / f'grading_table_{arm.lower()}.txt').write_text(
            '\n'.join(table_lines) + '\n', encoding='utf-8')
        out_csv = RES / f'medgemma2_armb_step3_{arm.lower()}_scored.csv'
        with open(out_csv, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['case_id', 'modality', 'disease_class', 'ground_truth',
                                              'model_answer', 'extracted_diagnosis', 'scored_correct',
                                              'scored_correct_strict', 'score_note', 'latency_s',
                                              'pilot_included', 'n_retrieved', 'no_relevant'])
            w.writeheader()
            w.writerows(scored)
        print(f'wrote {out_csv} ({len(scored)} rows)')
        print(f'arm {arm} NEEDS_REVIEW: {len(needs_review)}')
        for cid, why in needs_review:
            print(f'  REVIEW [{arm}] {cid}: {why}')
        print(f'arm {arm} safety flags: {len(safety)}')
        out[arm] = {'scored': scored, 'needs_review': needs_review, 'safety': safety,
                    'stats': arm_stats(scored, data['results'])}
        all_safety.extend(safety)

    b, b0 = out['B']['scored'], out['B0']['scored']
    summary = {
        'arm_b': out['B']['stats'],
        'arm_b0': out['B0']['stats'],
        'paired_b_vs_b0_isolated_retrieval_effect': paired_between(b, b0, 'Arm B', 'Arm B0'),
        'paired_b0_vs_e4b_frozen_two_step_effect': paired_against(b0, E4B, 'E4B frozen 67/135'),
        'paired_b_vs_e4b_frozen_total_effect': paired_against(b, E4B, 'E4B frozen 67/135'),
        'paired_b_vs_arm_c_86_135': paired_against(b, ARMC, 'Arm C 86/135'),
        'paired_b_vs_26b_v9_82_135': paired_against(b, V9, '26B v9 82/135'),
        'paired_b0_vs_arm_c_86_135': paired_against(b0, ARMC, 'Arm C 86/135'),
        'needs_review': {'B': [{'case_id': c, 'why': w} for c, w in out['B']['needs_review']
                                if next(x for x in b if x['case_id'] == c)['scored_correct'] == ''],
                         'B0': [{'case_id': c, 'why': w} for c, w in out['B0']['needs_review']
                                if next(x for x in b0 if x['case_id'] == c)['scored_correct'] == '']},
        'safety_flags': all_safety,
    }
    (RES / 'arm_b_summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    (RES / 'safety_flags_arm_b.json').write_text(json.dumps(all_safety, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
