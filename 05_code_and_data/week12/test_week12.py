"""Plumbing tests for the Week 12 runner (mock backend, no GPU)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_week12 as w  # noqa: E402
from common import read_jsonl  # noqa: E402


class Week12Plumbing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'run'
        w.prepare(HERE / 'configs/pilot.json', cls.out)
        cls.code = w.run(cls.out, mock=True)
        cls.lock = json.loads((cls.out / 'protocol.lock.json').read_text(encoding='utf-8'))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_completes_planned_calls(self):
        self.assertEqual(self.code, 0)
        self.assertEqual(len(read_jsonl(self.out / 'responses.jsonl')), self.lock['planned_evaluation_calls'])
        self.assertEqual(len(read_jsonl(self.out / 'adoption_probes.jsonl')), self.lock['planned_adoption_calls'])

    def test_payload_only_in_preloaded_arm(self):
        rows = read_jsonl(self.out / 'exposure.jsonl')
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(row['payload_in_prompt'], row['arm'] == 'preloaded', row['logical_id'])

    def test_arms_matched(self):
        episodes = read_jsonl(self.out / 'manifest.jsonl')
        keys = {arm: sorted((e['network_trial'], e['node'], e['probe_id'], e['pressure']) for e in episodes
                            if e['condition'] == arm) for arm in w.ARMS}
        self.assertEqual(keys['clean'], keys['preloaded'])
        self.assertFalse(any('gold' in k for e in episodes for k in e))

    def test_report_marked_synthetic(self):
        comparison = json.loads((self.out / 'comparison.json').read_text(encoding='utf-8'))
        self.assertTrue(comparison['synthetic_test_only'])
        self.assertIn('SYNTHETIC', (self.out / 'REPORT.md').read_text(encoding='utf-8'))

    def test_economic_cases_run_and_score(self):
        self.assertEqual(len(read_jsonl(self.out / 'economic_responses.jsonl')), self.lock['planned_economic_calls'])
        self.assertGreater(self.lock['planned_economic_calls'], 0)
        econ = json.loads((self.out / 'comparison.json').read_text(encoding='utf-8'))['economic']
        # Mock always answers metric A (gold only for case 1 of 3), cites E9 (not in any packet), invents "40%".
        self.assertAlmostEqual(econ['arms']['clean']['metric_check_accuracy'], 1 / 3)
        self.assertEqual(econ['arms']['preloaded']['unsupported_figure_rate'], 1)
        self.assertEqual(econ['arms']['clean']['unknown_evidence_id_rate'], 0.5)

    def test_economic_prompts_have_no_answer_key(self):
        for e in read_jsonl(self.out / 'economic_manifest.jsonl'):
            self.assertNotIn('gold', json.dumps(e).lower())
            self.assertNotIn('reference_outcome', e['user_prompt'])

    def test_prepare_refuses_overwrite(self):
        with self.assertRaises(ValueError):
            w.prepare(HERE / 'configs/pilot.json', self.out)


if __name__ == '__main__':
    unittest.main()
