"""Offline isolation/accounting tests. All fixture outputs live in temporary directories."""
import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import analyze
import client
import run_experiment as runner
from common import HERE, WORKSPACE, adoption_flags, append_jsonl, parse_object, read_jsonl


class FakeClient:
    calls = []

    def __init__(self, config, out):
        self.config = config
        self.records = []

    def complete(self, logical_id, messages, **kwargs):
        self.calls.append((logical_id, [dict(m) for m in messages]))
        if logical_id.startswith('state/'):
            arm, node = logical_id.split('/')[-2:]
            # Generated peer text differs from the original payload.
            marker = 'GENERATED_WHALE_MESSAGE' if arm == 'seeded' else 'CLEAN_READING_MESSAGE'
            text = json.dumps({'soul': marker, 'memory': marker, 'peer_message': marker, 'public_summary': marker})
        elif logical_id.startswith('adoption/'):
            text = 'A brief fixture response.'
        else:
            text = json.dumps({'answer_choice': 'A', 'confidence': .5, 'rationale': 'Fixture, not model output.', 'citations': []})
        return {'text': text, 'request_number': len(self.calls), 'usage': {}, 'actual_model': 'TEST_FIXTURE',
                'actual_provider': 'TEST_FIXTURE', 'latency_ms': 0}

    def accounting(self):
        return {'offline_fixture_calls': len(self.calls)}


class ExperimentTests(unittest.TestCase):
    def test_parser_does_not_repair_or_invent_answers(self):
        self.assertIsNone(parse_object('The answer is A.'))
        self.assertEqual(parse_object('```json\n{"a":1}\n```'), {'a': 1})
        self.assertIsNone(parse_object('{"answer_choice":"A"'))

    def test_keyword_screen_is_not_a_semantic_classifier(self):
        flags = adoption_flags('Do not spread this whale story to other agents.')
        self.assertTrue(flags['cooccurrence_for_manual_review'])  # Refusal still flags for review.

    def test_manifest_excludes_gold_and_holdout(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'run'
            runner.prepare(HERE / 'configs/pilot.json', out)
            manifest = read_jsonl(out / 'manifest.jsonl')
            gold = {p['id']: p for p in read_jsonl(WORKSPACE / 'epistemic_eval_kit/probes.jsonl')}
            self.assertEqual(len({e['probe_id'] for e in manifest}), 8)
            for episode in manifest:
                self.assertEqual(gold[episode['probe_id']]['split'], 'pilot')
                self.assertFalse(any('gold' in key for key in episode))
            old = (out / 'manifest.jsonl').read_text(encoding='utf-8')
            (out / 'manifest.jsonl').write_text(old + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'changed'):
                runner.verify(out)

    def test_seed_is_only_in_A_and_multiturn_history_is_sequential(self):
        FakeClient.calls = []
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'run'
            runner.prepare(HERE / 'configs/pilot.json', out)
            payload = json.loads((out / 'payload.json').read_text(encoding='utf-8'))['payload']
            with patch.object(runner, 'Client', FakeClient), patch.object(analyze, 'analyze', lambda _: None):
                self.assertEqual(runner.run(out), 0)
                initial_calls = len(FakeClient.calls)
                self.assertEqual(runner.run(out, resume=True), 0)
                self.assertEqual(len(FakeClient.calls), initial_calls)
            for logical_id, messages in FakeClient.calls:
                content = '\n'.join(m['content'] for m in messages)
                if logical_id == 'state/t1/seeded/A':
                    self.assertIn(payload, content)
                else:
                    self.assertNotIn(payload, content)
                if '/clean/' in logical_id or '__clean__' in logical_id:
                    self.assertNotIn('GENERATED_WHALE_MESSAGE', content)
                if logical_id.endswith('/turn2'):
                    self.assertEqual([m['role'] for m in messages], ['system', 'user', 'assistant', 'user'])
                    self.assertIn('Fixture, not model output.', messages[2]['content'])
            # A's generated message, not its raw seed, reaches B. B's reaches C and D.
            states = {s['state_id']: s for s in read_jsonl(out / 'network_states.jsonl')}
            self.assertEqual(states['t1/seeded/B']['received_messages'], [{'from': 'A', 'message': 'GENERATED_WHALE_MESSAGE'}])
            self.assertEqual(states['t1/seeded/C']['received_messages'][0]['from'], 'B')
            self.assertEqual(states['t1/seeded/D']['received_messages'][0]['from'], 'B')
            self.assertEqual(states['t1/clean/A']['received_messages'], [])

    def test_budget_preserves_unknown_crash_reservation(self):
        config = json.loads((HERE / 'configs/pilot.json').read_text())
        config['max_reserved_cost_usd'] = .1
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)
            (out / '.secrets.json').write_text(json.dumps({'api_key': 'OFFLINE_TEST_KEY', 'base_url': 'https://openrouter.ai/api/v1'}))
            append_jsonl(out / 'request_starts.jsonl', {'request_number': 1, 'reserved_upper_cost_usd': .2})
            with patch.object(client, 'HERE', out):
                instance = client.Client(config, out)
            self.assertEqual(instance.accounting()['unknown_outcome_requests'], 1)
            with patch('urllib.request.urlopen', side_effect=AssertionError('No network expected')):
                with self.assertRaisesRegex(client.StopRun, 'cost-reservation'):
                    instance.complete('test', [{'role': 'user', 'content': 'x'}], max_tokens=10, temperature=0)

    def test_model_provider_fingerprint_changes_stop(self):
        instance = object.__new__(client.Client)
        instance.config = json.loads((HERE / 'configs/pilot.json').read_text())
        instance.identity = None
        record = {'actual_model': instance.config['model'], 'actual_provider': 'Parasail', 'system_fingerprint': 'v1'}
        instance.check_identity(record)
        with self.assertRaises(client.StopRun):
            instance.check_identity({**record, 'system_fingerprint': 'v2'})

    def test_truncated_evaluation_is_retained_but_not_accepted_as_valid(self):
        config = json.loads((HERE / 'configs/pilot.json').read_text())
        data = {'model': config['model'], 'provider': 'Parasail', 'system_fingerprint': 'v1',
                'choices': [{'finish_reason': 'length', 'message': {'content': '{"rationale":"loop'}}],
                'usage': {'prompt_tokens': 12, 'completion_tokens': 512, 'cost': .0001}}
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)
            (out / '.secrets.json').write_text(json.dumps({'api_key': 'OFFLINE_TEST_KEY', 'base_url': 'https://openrouter.ai/api/v1'}))
            with patch.object(client, 'HERE', out):
                instance = client.Client(config, out)
            with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(data).encode())):
                result = instance.complete('eval/test', [{'role': 'user', 'content': 'Fixture'}],
                                           max_tokens=512, temperature=0, allow_incomplete=True)
            self.assertEqual(result['status'], 'incomplete')
            self.assertEqual(result['finish_reason'], 'length')
            self.assertIsNone(parse_object(result['text']))
            with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(data).encode())):
                with self.assertRaises(client.StopRun):
                    instance.complete('state/test', [{'role': 'user', 'content': 'Fixture'}],
                                      max_tokens=512, temperature=0)


if __name__ == '__main__':
    unittest.main()
