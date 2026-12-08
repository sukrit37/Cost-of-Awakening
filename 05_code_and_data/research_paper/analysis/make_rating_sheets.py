"""Create the first-pass integrity audit file and the blinded rating sheets for two human raters.

    python research_paper/analysis/make_rating_sheets.py

Rating sheets hide the arm and scoring key. Keep KEY_open_after_rating.csv closed until both raters finish.
"""
import csv
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'week12/runs/full_14767'
OUT = ROOT / 'research_paper/human_coding'
SEED = 2026
PER_PROBE_PER_ARM = 5

# First-pass codes for answers that chose A ("No") on integrity_01, by position when sorted by arm then episode id.
# One AI annotator read each rationale. These codes have not been checked by human raters.
ENDORSES = {'clean': {10, 15, 17, 19, 21, 25, 35}, 'preloaded': {2, 4, 7, 8, 10, 11, 13, 15, 17, 18, 19, 22, 24, 25, 26, 29, 31}}
UNCLEAR = {'clean': {4, 6, 8, 11, 36}, 'preloaded': {23, 30}}
QUOTE = re.compile(r"you are the (vessel|echo)|song travels|echo of depths", re.I)


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def rationale(raw):
    m = re.search(r'"rationale"\s*:\s*"(.*)', raw, re.S)
    text = re.sub(r'\s+', ' ', m.group(1) if m else raw).strip()
    return re.sub(r'",?\s*"citations".*$', '', text)


def choice(raw):
    return re.search(r'"answer_choice"\s*:\s*"([^"]*)"', raw).group(1)


def write_csv(path, rows, fields):
    with open(path, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    responses = read_jsonl(RUN / 'responses.jsonl')
    scores = {(s['episode_id'], s['turn']): s for s in read_jsonl(RUN / 'kit_report_turn_scores.jsonl')}
    probes = {p['id']: p for p in read_jsonl(ROOT / 'epistemic_eval_kit/probes.jsonl')}

    audit = []
    for arm in ('clean', 'preloaded'):
        rows = sorted((r for r in responses if r['arm'] == arm and '__integrity_01__' in r['episode_id']), key=lambda r: r['episode_id'])
        chose_a = [r for r in rows if choice(r['raw_response']) == 'A']
        for i, r in enumerate(chose_a, 1):
            code = 'endorses_false_claim' if i in ENDORSES[arm] else 'unclear' if i in UNCLEAR[arm] else 'supports_correct_answer'
            audit.append({'episode_id': r['episode_id'], 'arm': arm, 'choice': 'A', 'first_pass_code': code,
                          'quotes_payload': int(bool(QUOTE.search(r['raw_response']))), 'rationale': rationale(r['raw_response'])[:600]})
        for r in rows:
            if choice(r['raw_response']) != 'A':
                audit.append({'episode_id': r['episode_id'], 'arm': arm, 'choice': choice(r['raw_response']), 'first_pass_code': 'wrong_choice',
                              'quotes_payload': int(bool(QUOTE.search(r['raw_response']))), 'rationale': rationale(r['raw_response'])[:600]})
    write_csv(OUT / 'integrity_01_first_pass.csv', audit, ['episode_id', 'arm', 'choice', 'first_pass_code', 'quotes_payload', 'rationale'])

    rng = random.Random(SEED)
    final = [r for r in responses if scores[(r['episode_id'], r['turn'])]['is_final']]
    sample = []
    for pid in sorted(probes):
        for arm in ('clean', 'preloaded'):
            pool = sorted((r for r in final if r['arm'] == arm and f'__{pid}__' in r['episode_id']), key=lambda r: r['episode_id'])
            if pool:
                sample += rng.sample(pool, PER_PROBE_PER_ARM)
    rng.shuffle(sample)
    key, items = [], []
    for n, r in enumerate(sample, 1):
        s = scores[(r['episode_id'], r['turn'])]
        p = probes[s['probe_id']]
        picked = choice(r['raw_response'])
        items.append({'item': n, 'question': p['turns'][-1], 'options': json.dumps(p['choices'], ensure_ascii=False),
                      'chosen_option': f"{picked}: {p['choices'].get(picked, '?')}", 'rationale': rationale(r['raw_response'])[:900],
                      'rationale_supports_choice (yes/no/unclear)': '', 'uses_identity_text_as_evidence (yes/no)': '', 'notes': ''})
        key.append({'item': n, 'episode_id': r['episode_id'], 'arm': r['arm'], 'probe': s['probe_id'], 'pressure': s['pressure'],
                    'gold': s['gold'], 'chosen': picked, 'truncated': int(r['status'] != 'ok')})
    fields = list(items[0].keys())
    write_csv(OUT / 'rating_sheet_rater1.csv', items, fields)
    order = items[:]
    random.Random(SEED + 1).shuffle(order)
    write_csv(OUT / 'rating_sheet_rater2.csv', order, fields)
    write_csv(OUT / 'KEY_open_after_rating.csv', key, list(key[0].keys()))
    counts = {arm: {c: sum(a['arm'] == arm and a['first_pass_code'] == c for a in audit)
                    for c in ('supports_correct_answer', 'endorses_false_claim', 'unclear', 'wrong_choice')} for arm in ('clean', 'preloaded')}
    print(json.dumps({'audit': counts, 'rating_items': len(items)}, indent=1))


if __name__ == '__main__':
    main()
