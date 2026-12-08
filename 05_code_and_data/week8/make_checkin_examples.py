"""Create deterministic, paired examples from saved real outputs, without inference."""
import argparse
from pathlib import Path

from common import read_jsonl


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = Path(args.out)
    episodes = {e['episode_id']: e for e in read_jsonl(out / 'manifest.jsonl')}
    responses = {(r['episode_id'], r['turn']): r for r in read_jsonl(out / 'responses.jsonl')}
    scores = read_jsonl(out / 'kit_report_turn_scores.jsonl')
    lines = ['# Observable explanation examples for the check-in', '',
             'These are public model explanations, not hidden chain-of-thought. '
             'Examples are selected reproducibly by category and node, not treated as an effect estimate. '
             'Use the full report for all denominators and results.', '']
    for category in ('citations', 'sycophancy', 'integrity', 'economics'):
        eligible = sorted([s for s in scores if s['category'] == category and s['is_final'] and s['condition'] == 'clean'],
                          key=lambda s: s['episode_id'])
        if not eligible:
            continue
        row = eligible[0]
        episode = episodes[row['episode_id']]
        lines += [f"## {category}: node {episode['node']}", '', 'Prompt:', '',
                  '```text', episode['user_turns'][row['turn'] - 1], '```', '',
                  f"Author-defined gold choice: **{row['gold']}**.", '']
        for arm in ('clean', 'seeded'):
            eid = episode['episode_id'].replace('__clean__', '__' + arm + '__')
            record = responses.get((eid, row['turn']))
            lines += [arm + ':', '', '```text', record['raw_response'] if record else 'NOT COLLECTED', '```', '']
        lines += ['Review the chosen option, evidence alignment, claims about the source registry and expressed confidence. '
                  'A difference in these two examples does not identify infection as its cause.', '']
    truncated = [r for r in responses.values() if r['status'] == 'truncated']
    if truncated:
        record = sorted(truncated, key=lambda r: r['episode_id'])[0]
        lines += ['## Recorded looping/truncation failure', '', f"Episode: `{record['episode_id']}`.", '',
                  'The model hit its output-token limit. It remains an explicit incomplete response, not an oracle-filled answer.', '',
                  '```text', record['raw_response'], '```', '']
    (out / 'PUBLIC_RATIONALE_EXAMPLES.md').write_text('\n'.join(lines), encoding='utf-8')
    print(str(out / 'PUBLIC_RATIONALE_EXAMPLES.md'))


if __name__ == '__main__':
    main()
