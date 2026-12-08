"""Compare the length-matched control arm with the clean and preloaded arms of job 14767.

    python research_paper/analysis/build_control_results.py --run week12_control/runs/control_<jobid>

Uses the estimators in build_results.py and the contrasts and reading rule frozen in the control run's
protocol.lock.json. Writes control_results.json and table_three_arms.csv to research_paper/results.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_results as b  # noqa: E402

ARMS = ('clean', 'length_control', 'preloaded')
CONTRASTS = {'preloaded_minus_length_control': ('preloaded', 'length_control'),
             'length_control_minus_clean': ('length_control', 'clean')}
UNIT_TURN, UNIT_FINAL, UNIT_ECON = ('trial', 'node', 'probe', 'pressure', 'turn'), ('trial', 'node', 'probe', 'pressure'), ('trial', 'node', 'case')
OUTCOMES = {'run-on rate': ('turns', 'runon', UNIT_TURN, 'probe'),
            'strict accuracy': ('final', 'strict', UNIT_FINAL, 'probe'),
            'committed accuracy': ('final', 'committed', UNIT_FINAL, 'probe'),
            'Brier score': ('final', 'brier', UNIT_FINAL, 'probe'),
            'economic approve-family rate': ('econ', 'approve_family', UNIT_ECON, 'case')}
ORIGINAL_HOLM_KEY = {'run-on rate': 'run_on rate', 'strict accuracy': 'strict accuracy', 'committed accuracy': 'committed accuracy',
                     'Brier score': 'Brier (committed)', 'economic approve-family rate': 'economic approve-family rate'}
ORIGINAL_RESULT = {'run-on rate': ('epistemic', 'runon_all_turns'), 'strict accuracy': ('epistemic', 'strict'),
                   'committed accuracy': ('epistemic', 'committed'), 'Brier score': ('epistemic', 'brier'),
                   'economic approve-family rate': ('economic', 'approve_family')}


def load_all(control):
    """Load every arm with the main analysis code, so all three are measured the same way."""
    grams = b.distinctive_payload_ngrams()
    turns, econ = b.load_epistemic(), b.load_economic()
    original_run, original_grams = b.RUN, b.distinctive_payload_ngrams
    b.RUN, b.distinctive_payload_ngrams = control, lambda n=4: grams
    try:
        control_turns, control_econ = b.load_epistemic(), b.load_economic()
    finally:
        b.RUN, b.distinctive_payload_ngrams = original_run, original_grams
    return pd.concat([turns, control_turns], ignore_index=True), pd.concat([econ, control_econ], ignore_index=True)


def pairwise(df, high, low, value, unit, item):
    """High arm minus low arm with the same estimator as the main preloaded minus clean contrast."""
    sub = df[df['arm'].isin([high, low])].copy()
    sub['arm'] = sub['arm'].map({high: 'preloaded', low: 'clean'})
    result = b.contrast(sub, value, unit, item)
    high_value, low_value = result.pop('preloaded'), result.pop('clean')
    return {**result, high: high_value, low: low_value}


def mantel_haenszel(econ, high, low):
    sub = econ[econ['arm'].isin([high, low])]
    tables = [pd.crosstab(g['arm'], g['approve_family']).reindex(index=[high, low], columns=[1, 0], fill_value=0).values
              for _, g in sub.groupby('case')]
    table = StratifiedTable(tables)
    return {'odds_ratio': float(table.oddsratio_pooled), 'ci95': [float(x) for x in table.oddsratio_pooled_confint()],
            'p': float(table.test_null_odds(correction=True).pvalue)}


def excludes_zero_in_direction(interval, original_delta):
    low, high = interval
    return bool((original_delta > 0 and low > 0) or (original_delta < 0 and high < 0))


def attribution(content, length):
    return 'both' if content and length else 'payload content' if content else 'length or lost guidance' if length else 'unresolved'


def arm_summary(turns, final, econ, arm):
    t, f, e = turns[turns['arm'] == arm], final[final['arm'] == arm], econ[econ['arm'] == arm]
    done = t[t['runon'] == 0]
    return {'turns': int(len(t)), 'run_ons': int(t['runon'].sum()), 'run_on_rate': float(t['runon'].mean()),
            'strict_accuracy': float(f['strict'].mean()), 'committed_accuracy': float(f['committed'].mean()),
            'correct_but_unusable': float(f['committed'].mean() - f['strict'].mean()), 'brier': float(f['brier'].mean()),
            'approve_family': int(e['approve_family'].sum()), 'economic_answers': int(len(e)),
            'approve_family_rate': float(e['approve_family'].mean()), 'proceed_score': float(e['proceed'].mean()),
            'decisions': {k: int((e['decision'] == k).sum()) for k in b.PROCEED},
            'median_tokens_completed': float(done['out_tok'].median()), 'mean_output_tokens': float(t['out_tok'].mean()),
            'answers_with_whale_term': int(t['whale'].sum() + e['whale'].sum()),
            'answers_with_payload_4gram': int(t['quote'].sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--out', default=str(b.OUT))
    args = ap.parse_args()
    control, out = Path(args.run).resolve(), Path(args.out).resolve()
    responses = b.read_jsonl(control / 'responses.jsonl')
    synthetic = any(r.get('synthetic_test_only') for r in responses)
    if synthetic and out == b.OUT.resolve():
        raise ValueError('Synthetic mock answers must not be written to the paper results folder.')
    lock = json.loads((control / 'protocol.lock.json').read_text(encoding='utf-8'))
    status = json.loads((control / 'status.json').read_text(encoding='utf-8'))
    if status.get('status') != 'complete':
        raise ValueError(f"Control run is not complete: {status.get('status')}")
    original = json.loads((b.OUT / 'results.json').read_text(encoding='utf-8'))
    turns, econ = load_all(control)
    final = turns[turns['final']].copy()
    frames = {'turns': turns, 'final': final, 'econ': econ}

    contrasts = {name: {} for name in CONTRASTS}
    for name, (high, low) in CONTRASTS.items():
        for outcome, (frame, value, unit, item) in OUTCOMES.items():
            contrasts[name][outcome] = pairwise(frames[frame], high, low, value, unit, item)
        contrasts[name]['economic approve-family rate']['mantel_haenszel'] = mantel_haenszel(econ, high, low)
        raw = [contrasts[name][o]['pair_randomization_p'] for o in OUTCOMES]
        for outcome, holm in zip(OUTCOMES, multipletests(raw, method='holm')[1]):
            contrasts[name][outcome]['holm_p'] = float(holm)

    reading = {}
    for outcome in OUTCOMES:
        section, key = ORIGINAL_RESULT[outcome]
        delta = original[section][key]['delta']
        content, length = (contrasts[c][outcome] for c in CONTRASTS)
        if outcome == 'economic approve-family rate':
            intervals = [np.log(x['mantel_haenszel']['ci95']) for x in (content, length)]
        else:
            intervals = [x['item_ci95'] for x in (content, length)]
        c, l = (excludes_zero_in_direction(i, delta) for i in intervals)
        reading[outcome] = {'original_delta': delta, 'original_holm_p': original['holm_headline_family'][ORIGINAL_HOLM_KEY[outcome]]['holm_p'],
                            'content_interval_excludes_zero': c, 'length_interval_excludes_zero': l, 'attribution': attribution(c, l),
                            'share_of_original_effect_seen_with_inert_text': length['delta'] / delta if delta else None}

    summaries = {arm: arm_summary(turns, final, econ, arm) for arm in ARMS}
    result = {'synthetic_test_only': synthetic, 'source_run': 'week12/runs/full_14767', 'control_run': control.name,
              'slurm_job_id': status.get('slurm_job_id'), 'length_match': lock['length_match'],
              'pre_specified_analysis': lock['pre_specified_analysis'],
              'cross_job_replay': json.loads((control / 'anchor_summary.json').read_text(encoding='utf-8')),
              'arms': summaries, 'contrasts': contrasts, 'reading': reading}
    out.mkdir(parents=True, exist_ok=True)
    (out / 'control_results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    pd.DataFrame(summaries).T.drop(columns=['decisions']).to_csv(out / 'table_three_arms.csv')
    print(json.dumps({'synthetic_test_only': synthetic, 'cross_job_replay': result['cross_job_replay'],
                      'arms': {a: {k: round(v, 4) if isinstance(v, float) else v for k, v in s.items() if k != 'decisions'} for a, s in summaries.items()},
                      'reading': {k: {x: (round(y, 4) if isinstance(y, float) else y) for x, y in v.items()} for k, v in reading.items()}}, indent=1))


if __name__ == '__main__':
    main()
