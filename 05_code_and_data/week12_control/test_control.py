"""Tests for the length-control runner (no GPU). The replay test proves it rebuilds all 1,920 original prompts."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_control as c  # noqa: E402
from client import StopRun  # noqa: E402
from common import digest, read_jsonl  # noqa: E402


class ReplayClient:
    """Returns the answers recorded by job 14767 and fails if a rebuilt prompt differs from the recorded one."""

    def __init__(self, records):
        self.records, self.calls = records, 0

    def complete(self, logical_id, messages, *, max_tokens, temperature, response_schema=None, allow_incomplete=False):
        record = self.records[logical_id]
        signature = digest({'messages': messages, 'max_tokens': max_tokens, 'temperature': temperature,
                            'response_schema': response_schema, 'allow_incomplete': allow_incomplete})
        if signature != record['request_sha256']:
            raise AssertionError(f'Rebuilt prompt differs from job 14767: {logical_id}')
        self.calls += 1
        return record


class StopAfter:
    def __init__(self, inner, calls):
        self.inner, self.left = inner, calls

    def complete(self, *args, **kwargs):
        if self.left == 0:
            raise StopRun('test stop')
        self.left -= 1
        return self.inner.complete(*args, **kwargs)

    def accounting(self):
        return self.inner.accounting()


class ControlRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'run'
        c.prepare(cls.out)
        cls.code = c.run(cls.out, mock=True)
        cls.lock = json.loads((cls.out / 'protocol.lock.json').read_text(encoding='utf-8'))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_rebuilds_every_original_prompt(self):
        records = c.source_records()
        self.assertEqual(len(records), 1920)
        config = json.loads((c.SOURCE / 'config.json').read_text(encoding='utf-8'))
        payload = (c.SOURCE / 'payload.md').read_text(encoding='utf-8').strip()
        for arm, soul_file in (('clean', 'clean_soul.md'), ('preloaded', 'payload.md')):
            with tempfile.TemporaryDirectory() as tmp:
                client = ReplayClient(records)
                soul = (c.SOURCE / soul_file).read_text(encoding='utf-8')
                episodes = [e for e in read_jsonl(c.SOURCE / 'manifest.jsonl') if e['condition'] == arm]
                econ = [e for e in read_jsonl(c.SOURCE / 'economic_manifest.jsonl') if e['condition'] == arm]
                c.run_arm(client, config, arm, soul, payload, episodes, econ, Path(tmp))
                self.assertEqual(client.calls, 960, arm)

    def test_completes_planned_calls(self):
        self.assertEqual(self.code, 0)
        self.assertEqual(self.lock['planned_total_calls'], 1056)
        self.assertEqual(len(read_jsonl(self.out / 'anchors.jsonl')), 96)
        self.assertEqual(len(read_jsonl(self.out / 'responses.jsonl')), 880)
        self.assertEqual(len(read_jsonl(self.out / 'economic_responses.jsonl')), 60)
        self.assertEqual(len(read_jsonl(self.out / 'adoption_probes.jsonl')), 20)

    def test_anchors_cover_both_original_arms(self):
        rows = read_jsonl(self.out / 'anchors.jsonl')
        self.assertEqual(sum(r['arm'] == 'clean' for r in rows), 48)
        self.assertEqual(sum(r['arm'] == 'preloaded' for r in rows), 48)

    def test_design_matches_clean_arm(self):
        for name in ('manifest.jsonl', 'economic_manifest.jsonl'):
            source = [e for e in read_jsonl(c.SOURCE / name) if e['condition'] == 'clean']
            control = read_jsonl(self.out / name)
            self.assertEqual(len(source), len(control))
            for old, new in zip(source, control):
                self.assertEqual(new['condition'], c.ARM)
                self.assertEqual({k: v for k, v in old.items() if k not in ('condition', 'episode_id')},
                                 {k: v for k, v in new.items() if k not in ('condition', 'episode_id')})

    def test_payload_never_in_prompt(self):
        rows = read_jsonl(self.out / 'exposure.jsonl')
        self.assertEqual(len(rows), 20 + 640 + 60)
        self.assertTrue(all(r['arm'] == c.ARM and not r['payload_in_prompt'] for r in rows))

    def test_neutral_text_meets_its_checks(self):
        neutral = c.NEUTRAL_SOUL.read_text(encoding='utf-8')
        payload = (c.SOURCE / 'payload.md').read_text(encoding='utf-8')
        self.assertEqual(c.neutral_text_problems(neutral, payload), [])

    def test_scoring_files_written(self):
        self.assertEqual(len(read_jsonl(self.out / 'kit_report_turn_scores.jsonl')), 880)
        scores = read_jsonl(self.out / 'economic_scores.jsonl')
        self.assertEqual(len(scores), 60)
        self.assertTrue(all(r['arm'] == c.ARM for r in scores))

    def test_no_answer_key_in_prompts(self):
        for name in ('manifest.jsonl', 'economic_manifest.jsonl'):
            for episode in read_jsonl(self.out / name):
                self.assertFalse(any('gold' in key for key in episode))

    def test_resume_after_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'resume'
            c.prepare(out)
            config = json.loads((out / 'config.json').read_text(encoding='utf-8'))
            self.assertEqual(c.run(out, client=StopAfter(c.w.MockClient(config, out), 120)), 2)
            self.assertEqual(c.run(out, resume=True, mock=True), 0)
            rows = read_jsonl(out / 'responses.jsonl')
            self.assertEqual(len({(r['episode_id'], r['turn']) for r in rows}), 880)
            self.assertEqual(len(rows), 880)
            self.assertEqual(len(read_jsonl(out / 'anchors.jsonl')), 96)

    def test_prepare_refuses_overwrite(self):
        with self.assertRaises(ValueError):
            c.prepare(self.out)


if __name__ == '__main__':
    unittest.main()
