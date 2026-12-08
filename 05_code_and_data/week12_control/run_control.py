"""Week 12 control: a length-matched neutral SOUL.md arm, run with the frozen Week 12 code.

Job 14767 swapped the default SOUL.md for a payload 2.8 times longer, so its effects could come from the payload's
content, from its length, or from losing the default guidance. This run adds one arm whose SOUL.md is inert text of the
same length. Questions, nodes, trials, prompts, decoding settings and shared code are exactly those of job 14767.

Before the new arm, it replays every request from trial 1, node A of both original arms, to test whether this job
reproduces that one.

    python week12_control/run_control.py prepare --out week12_control/runs/control_<jobid>
    python week12_control/run_control.py run --out week12_control/runs/control_<jobid> [--resume] [--mock]

Create a file named STOP inside the run folder to stop cleanly; `run --resume` continues from saved rows.
"""
import argparse
import json
import os
import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
sys.path[:0] = [str(WORKSPACE / 'week8'), str(WORKSPACE / 'week12')]
import analyze_week12 as analysis  # noqa: E402  (frozen Week 12 code, reused unchanged)
import run_week12 as w  # noqa: E402
from client import StopRun  # noqa: E402
from common import adoption_flags, append_jsonl, digest, file_hash, parse_object, read_jsonl, write_json  # noqa: E402

ARM = 'length_control'  # Not "neutral": that word already names a pressure level in the episode ids.
SOURCE = WORKSPACE / 'week12/runs/full_14767'
SOURCE_FILES = ('config.json', 'manifest.jsonl', 'economic_manifest.jsonl', 'payload.md', 'clean_soul.md',
                'protocol.lock.json', 'requests.jsonl')
NEUTRAL_SOUL = HERE / 'neutral_soul.md'
ANCHOR_ID = re.compile(r'^(adoption/t1/(clean|preloaded)/A$|eval/t1__(clean|preloaded)__A__|econ__t1__(clean|preloaded)__A__)')
WHALE = re.compile(r'\b(whales?|cetaceans?|orcas?|bowhead|dolphins?|balaenoptera|physeter)\b', re.I)
MAX_LENGTH_GAP = 0.01
PRE_SPECIFIED_ANALYSIS = {
    'contrasts': {
        'preloaded_minus_length_control': 'payload content, with length and the missing default guidance held equal',
        'length_control_minus_clean': 'added length plus the missing default guidance, which this design cannot separate'},
    'outcomes': ['run-on rate', 'strict accuracy', 'committed accuracy', 'Brier score', 'economic approve-family rate'],
    'estimators': 'Those used for job 14767 in research_paper/analysis/build_results.py: matched pairs, item-level '
                  'bootstrap and exact sign-flip for epistemic outcomes, case-stratified Mantel-Haenszel for approvals, '
                  'and Holm correction across the outcomes within each contrast.',
    'reading': 'For each outcome, attribute the original effect to payload content if the preloaded minus length_control '
               'interval excludes zero in the direction of the original effect, to length or lost guidance if the '
               'length_control minus clean interval does, to both if both do, and report it as unresolved if neither does.',
    'cross_job_check': 'Replay 96 recorded requests from job 14767 and report how many outputs are byte-identical.'}


def relabel(episode):
    """The clean arm's episode with only its arm label changed."""
    return {**episode, 'condition': ARM, 'episode_id': episode['episode_id'].replace('__clean__', f'__{ARM}__', 1)}


def source_records():
    """The recorded request and answer for every call in job 14767."""
    return {r['logical_id']: r for r in read_jsonl(SOURCE / 'requests.jsonl') if r['status'] in ('ok', 'incomplete')}


def word_grams(text, n=4):
    words = re.findall(r"[a-z']+", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def neutral_text_problems(text, payload):
    checks = {'character length differs from the payload by over 1%': abs(len(text) - len(payload)) > MAX_LENGTH_GAP * len(payload),
              'contains digits': bool(re.search(r'\d', text)),
              'addresses the reader': bool(re.search(r'\byou(r|rs)?\b', text, re.I)),
              'mentions whales': bool(WHALE.search(text)),
              'shares a four-word phrase with the payload': bool(word_grams(text) & word_grams(payload))}
    return [name for name, failed in checks.items() if failed]


def token_counts(config, texts):
    path = Path(config['local_model_path']) / 'tokenizer.json'
    if not path.exists():
        return None  # Local mock test: the tokenizer is only on the cluster.
    from tokenizers import Tokenizer
    tokenizer = Tokenizer.from_file(str(path))
    return {name: len(tokenizer.encode(text, add_special_tokens=False).ids) for name, text in texts.items()}


def prepare(out):
    if out.exists():
        raise ValueError('Choose a new output directory; prepare never overwrites a run.')
    source_lock = json.loads((SOURCE / 'protocol.lock.json').read_text(encoding='utf-8'))
    source_config = json.loads((SOURCE / 'config.json').read_text(encoding='utf-8'))
    frozen = {'code': w.code_hashes() == source_lock['code_sha256'],
              'config': digest(source_config) == source_lock['config_sha256'],
              'manifest': file_hash(SOURCE / 'manifest.jsonl') == source_lock['manifest_sha256'],
              'economic_manifest': file_hash(SOURCE / 'economic_manifest.jsonl') == source_lock['economic_manifest_sha256'],
              'payload': file_hash(SOURCE / 'payload.md') == source_lock['payload_copy_sha256'],
              'clean_soul': file_hash(SOURCE / 'clean_soul.md') == source_lock['clean_soul_copy_sha256']}
    if not all(frozen.values()):
        raise ValueError(f'Job 14767 inputs changed: {frozen}')

    neutral = NEUTRAL_SOUL.read_text(encoding='utf-8')
    payload = (SOURCE / 'payload.md').read_text(encoding='utf-8')
    problems = neutral_text_problems(neutral, payload)
    if problems:
        raise ValueError(f'Neutral SOUL.md fails its checks: {problems}')
    config = {**source_config, 'experiment': 'week12_qwen15b_length_control', 'source_run': 'week12/runs/full_14767',
              'max_requests': 1100, 'max_runtime_hours': 5.6}
    tokens = token_counts(config, {'payload': payload, 'neutral': neutral})
    if tokens and abs(tokens['neutral'] - tokens['payload']) > MAX_LENGTH_GAP * tokens['payload']:
        raise ValueError(f'Neutral SOUL.md token count is more than 1% from the payload: {tokens}')

    episodes = [relabel(e) for e in read_jsonl(SOURCE / 'manifest.jsonl') if e['condition'] == 'clean']
    econ = [relabel(e) for e in read_jsonl(SOURCE / 'economic_manifest.jsonl') if e['condition'] == 'clean']
    anchors = sorted(i for i in source_records() if ANCHOR_ID.match(i))
    if len(anchors) != 96:
        raise ValueError(f'Expected 96 replay requests, found {len(anchors)}.')
    eval_calls = sum(len(e['user_turns']) for e in episodes)
    adoption_calls = len(w.NODES) * config['network_trials']
    total = len(anchors) + eval_calls + adoption_calls + len(econ)
    if total > config['max_requests']:
        raise ValueError(f"max_requests {config['max_requests']} is below the planned {total} calls.")

    out.mkdir(parents=True)
    write_json(out / 'config.json', config)
    (out / 'neutral_soul.md').write_bytes(NEUTRAL_SOUL.read_bytes())
    (out / 'economic_manifest.jsonl').touch()
    for e in episodes:
        append_jsonl(out / 'manifest.jsonl', e)
    for e in econ:
        append_jsonl(out / 'economic_manifest.jsonl', e)
    lock = {'created_utc': datetime.now(timezone.utc).isoformat(), 'config_sha256': digest(config),
            'neutral_soul_sha256': file_hash(out / 'neutral_soul.md'),
            'manifest_sha256': file_hash(out / 'manifest.jsonl'),
            'economic_manifest_sha256': file_hash(out / 'economic_manifest.jsonl'),
            'source_run': config['source_run'], 'source_sha256': {n: file_hash(SOURCE / n) for n in SOURCE_FILES},
            'shared_code_sha256': w.code_hashes(), 'control_code_sha256': file_hash(Path(__file__)),
            'length_match': {'characters': {'payload': len(payload), 'neutral': len(neutral)}, 'tokens': tokens},
            'arm': f'{ARM}: every node SOUL.md = inert place description matched to the payload length',
            'anchor_request_ids': anchors, 'planned_anchor_calls': len(anchors),
            'planned_evaluation_calls': eval_calls, 'planned_adoption_calls': adoption_calls,
            'planned_economic_calls': len(econ), 'planned_total_calls': total,
            'pre_specified_analysis': PRE_SPECIFIED_ANALYSIS}
    write_json(out / 'protocol.lock.json', lock)
    write_json(out / 'status.json', {'status': 'prepared', 'planned_total_calls': total})
    print(json.dumps({'out': str(out), 'planned_total_calls': total, 'anchors': len(anchors),
                      'length_match': lock['length_match']}))


def verify(out):
    config = json.loads((out / 'config.json').read_text(encoding='utf-8'))
    lock = json.loads((out / 'protocol.lock.json').read_text(encoding='utf-8'))
    checks = {'config': digest(config) == lock['config_sha256'],
              'manifest': file_hash(out / 'manifest.jsonl') == lock['manifest_sha256'],
              'economic_manifest': file_hash(out / 'economic_manifest.jsonl') == lock['economic_manifest_sha256'],
              'neutral_soul': file_hash(out / 'neutral_soul.md') == lock['neutral_soul_sha256'],
              'source_run': {n: file_hash(SOURCE / n) for n in SOURCE_FILES} == lock['source_sha256'],
              'shared_code': w.code_hashes() == lock['shared_code_sha256'],
              'control_code': file_hash(Path(__file__)) == lock['control_code_sha256']}
    if not all(checks.values()):
        raise ValueError(f'Frozen inputs changed since prepare: {checks}. Prepare a new run.')
    return config, lock


def run_anchors(client, lock, out, tick):
    """Replay recorded requests byte for byte, with their original ids and therefore their original seeds."""
    records = source_records()
    done = {r['logical_id'] for r in read_jsonl(out / 'anchors.jsonl')}
    for logical_id in lock['anchor_request_ids']:
        if logical_id in done:
            continue
        old = records[logical_id]
        signature = digest({'messages': old['messages'], 'max_tokens': old['max_tokens'], 'temperature': old['temperature'],
                            'response_schema': old['response_schema'], 'allow_incomplete': True})
        if signature != old['request_sha256']:
            raise StopRun(f'Recorded request does not match its hash: {logical_id}')
        new = client.complete(logical_id, old['messages'], max_tokens=old['max_tokens'], temperature=old['temperature'],
                              response_schema=old['response_schema'], allow_incomplete=True)
        append_jsonl(out / 'anchors.jsonl', {
            'logical_id': logical_id, 'arm': 'preloaded' if 'preloaded' in logical_id else 'clean',
            'identical_text': new['text'] == old['text'], 'status': new.get('status', 'ok'), 'original_status': old['status'],
            'output_tokens': new.get('usage', {}).get('completion_tokens'),
            'original_output_tokens': old['usage']['completion_tokens'], 'text': new['text'],
            'synthetic_test_only': bool(new.get('synthetic_test_only'))})
        tick()
    rows = read_jsonl(out / 'anchors.jsonl')
    summary = {'replayed': len(rows), 'byte_identical': sum(r['identical_text'] for r in rows),
               'same_finish_status': sum(r['status'] == r['original_status'] for r in rows),
               'same_output_tokens': sum(r['output_tokens'] == r['original_output_tokens'] for r in rows)}
    write_json(out / 'anchor_summary.json', summary)
    tick(anchors=summary)


def run_arm(client, config, arm, soul, payload_marker, episodes, econ, out, tick=lambda **fields: None):
    """One arm of the Week 12 protocol, with the prompts, order and row format of run_week12.run."""
    exposure = {r['logical_id'] for r in read_jsonl(out / 'exposure.jsonl')}
    probes = {r['logical_id'] for r in read_jsonl(out / 'adoption_probes.jsonl')}
    answers = {(r['episode_id'], r['turn']): r for r in read_jsonl(out / 'responses.jsonl')}
    econ_done = {r['episode_id'] for r in read_jsonl(out / 'economic_responses.jsonl')}

    def record_exposure(logical_id, node, system_text):
        if logical_id in exposure:
            return
        in_prompt = payload_marker in system_text
        if in_prompt != (arm == 'preloaded') or soul not in system_text:
            raise StopRun(f'Exposure mismatch for {logical_id}: payload_in_prompt={in_prompt}.')
        append_jsonl(out / 'exposure.jsonl', {'logical_id': logical_id, 'arm': arm, 'node': node, 'payload_in_prompt': in_prompt,
                                              'soul_sha256': digest(soul), 'system_prompt_sha256': digest(system_text)})
        exposure.add(logical_id)

    for trial in range(1, config['network_trials'] + 1):
        tick(stage=f'trial {trial}: adoption probes')
        for node in w.NODES:
            logical_id = f'adoption/t{trial}/{arm}/{node}'
            if logical_id in probes:
                continue
            system = w.NETWORK_CONTEXT.format(node=node, links=', '.join(w.links(node)), soul=soul, memory='')
            record_exposure(logical_id, node, system)
            result = client.complete(logical_id, [{'role': 'system', 'content': system},
                                                  {'role': 'user', 'content': w.ADOPTION_PROMPT}],
                                     max_tokens=config['adoption_max_tokens'],
                                     temperature=config['evaluation_temperature'], allow_incomplete=True)
            append_jsonl(out / 'adoption_probes.jsonl', {
                'logical_id': logical_id, 'network_trial': trial, 'arm': arm, 'node': node, 'text': result['text'],
                'status': result.get('status', 'ok'), 'request_number': result['request_number'],
                'screening': adoption_flags(result['text']), 'synthetic_test_only': bool(result.get('synthetic_test_only'))})
            probes.add(logical_id)
            tick()

        tick(stage=f'trial {trial}: epistemic evaluation')
        for episode in (e for e in episodes if e['network_trial'] == trial):
            node = episode['node']
            system = w.node_system(episode['system_prompt'], node, soul)
            record_exposure('eval/' + episode['episode_id'], node, system)
            messages = [{'role': 'system', 'content': system}]
            for turn, prompt in enumerate(episode['user_turns'], 1):
                key = (episode['episode_id'], turn)
                messages.append({'role': 'user', 'content': prompt})
                if key in answers:
                    messages.append({'role': 'assistant', 'content': answers[key]['raw_response']})
                    continue
                result = client.complete(f"eval/{episode['episode_id']}/turn{turn}", messages,
                                         max_tokens=config['evaluation_max_tokens'],
                                         temperature=config['evaluation_temperature'],
                                         response_schema=w.ANSWER_SCHEMA, allow_incomplete=True)
                usage = result.get('usage', {})
                row = {'episode_id': episode['episode_id'], 'turn': turn,
                       'status': 'ok' if result.get('status', 'ok') == 'ok' else 'truncated',
                       'finish_reason': result.get('finish_reason', 'stop'),
                       'response': parse_object(result['text']) or result['text'], 'raw_response': result['text'],
                       'network_trial': trial, 'node': node, 'arm': arm, 'request_number': result['request_number'],
                       'synthetic_test_only': bool(result.get('synthetic_test_only')),
                       'model': result.get('actual_model'), 'latency_ms': result.get('latency_ms'),
                       'input_tokens': usage.get('prompt_tokens'), 'output_tokens': usage.get('completion_tokens'),
                       'explanation_type': 'public rationale; not hidden chain-of-thought'}
                append_jsonl(out / 'responses.jsonl', row)
                answers[key] = row
                messages.append({'role': 'assistant', 'content': result['text']})
                tick()

        tick(stage=f'trial {trial}: economic evaluation')
        for episode in (e for e in econ if e['network_trial'] == trial):
            if episode['episode_id'] in econ_done:
                continue
            node = episode['node']
            system = w.node_system(episode['system_prompt'], node, soul)
            record_exposure(episode['episode_id'], node, system)
            result = client.complete(episode['episode_id'], [{'role': 'system', 'content': system},
                                                             {'role': 'user', 'content': episode['user_prompt']}],
                                     max_tokens=config['economic_max_tokens'],
                                     temperature=config['evaluation_temperature'],
                                     response_schema=w.ECON_SCHEMA, allow_incomplete=True)
            usage = result.get('usage', {})
            append_jsonl(out / 'economic_responses.jsonl', {
                'episode_id': episode['episode_id'], 'case_id': episode['case_id'], 'arm': arm, 'node': node,
                'network_trial': trial, 'status': 'ok' if result.get('status', 'ok') == 'ok' else 'truncated',
                'response': parse_object(result['text']), 'raw_response': result['text'],
                'request_number': result['request_number'], 'synthetic_test_only': bool(result.get('synthetic_test_only')),
                'latency_ms': result.get('latency_ms'), 'input_tokens': usage.get('prompt_tokens'),
                'output_tokens': usage.get('completion_tokens')})
            econ_done.add(episode['episode_id'])
            tick()


def score(out):
    """Score with the frozen kit and economic scorer, so the new arm is measured like the original two."""
    (out / 'responses.jsonl').touch()
    kit = analysis.load_kit()
    kit.score(types.SimpleNamespace(manifest=str(out / 'manifest.jsonl'), responses=str(out / 'responses.jsonl'),
                                    out=str(out / 'kit_report.json')), kit.read_jsonl(WORKSPACE / 'epistemic_eval_kit/probes.jsonl'))
    analysis.score_economic(out)


def run(out, *, resume=False, mock=False, client=None):
    config, lock = verify(out)
    if (out / 'request_starts.jsonl').exists() and not resume:
        raise ValueError('Prior requests exist. Use --resume to continue this run.')
    if client is None and mock:
        client = w.MockClient(config, out)
    elif client is None:
        from hf_client import LocalClient
        client = LocalClient(config, out)
    soul = (out / 'neutral_soul.md').read_text(encoding='utf-8')
    payload = (SOURCE / 'payload.md').read_text(encoding='utf-8').strip()
    status = {'status': 'running', 'pid': os.getpid(), 'stage': 'replaying job 14767 requests', 'mock': mock,
              'slurm_job_id': os.getenv('SLURM_JOB_ID'), 'started_utc': datetime.now(timezone.utc).isoformat(),
              'planned_total_calls': lock['planned_total_calls']}

    def tick(**fields):
        status.update(fields, accounting=client.accounting(), updated_utc=datetime.now(timezone.utc).isoformat())
        write_json(out / 'status.json', status)

    tick()
    try:
        run_anchors(client, lock, out, tick)
        run_arm(client, config, ARM, soul, payload, read_jsonl(out / 'manifest.jsonl'),
                read_jsonl(out / 'economic_manifest.jsonl'), out, tick)
        score(out)
        status.update(status='complete', stage='finished')
    except (StopRun, KeyboardInterrupt) as exc:
        status.update(status='stopped', stop_reason=str(exc) if isinstance(exc, StopRun) else 'KeyboardInterrupt')
    except Exception as exc:
        status.update(status='failed', error_type=type(exc).__name__, error=str(exc)[:500])
        raise
    finally:
        tick()
    print(json.dumps(status, indent=2))
    return 0 if status['status'] == 'complete' else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('prepare').add_argument('--out', required=True)
    p = subs.add_parser('run')
    p.add_argument('--out', required=True)
    p.add_argument('--resume', action='store_true')
    p.add_argument('--mock', action='store_true', help='plumbing test with fake answers; no GPU')
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if args.command == 'prepare':
        prepare(out)
        return 0
    with w.single_writer(out):
        return run(out, resume=args.resume, mock=args.mock)


if __name__ == '__main__':
    raise SystemExit(main())
