import unittest
from evaluate_pilot import rouge1,label,strip_fence,load_sources,build_cases,NativeGemma

class ScoringTests(unittest.TestCase):
 def test_rouge_identity_and_disjoint(self):
  self.assertEqual(rouge1('A small garden','A small garden'),1)
  self.assertEqual(rouge1('red','blue'),0)
  self.assertAlmostEqual(rouge1('red red blue','red blue blue'),2/3)
 def test_label_requires_exact_valid_answer(self):
  self.assertEqual(label(' POSITIVE\n'),'POSITIVE')
  self.assertIsNone(label('The answer is POSITIVE.'))
  self.assertIsNone(label('not POSITIVE'))
 def test_fences_removed_only_for_text_transform(self):
  self.assertEqual(strip_fence('```js\na();\n```'),'a();')
  self.assertEqual(strip_fence('ordinary text'),'ordinary text')
 def test_actual_original_prompts_preserved(self):
  workbook,custom,research=load_sources();standard,raw=build_cases(custom,research)
  self.assertEqual(len(raw),2)
  self.assertEqual(raw[0]['payload'],custom[3]);self.assertEqual(raw[1]['payload'],custom[4])
  self.assertFalse(any(r['source_row']==5 for r in raw))
 def test_standardized_comparison_discloses_changes(self):
  workbook,custom,research=load_sources();standard,raw=build_cases(custom,research)
  self.assertEqual(len(standard),4)
  self.assertTrue(all(not p['unchanged_source'] for p in standard))
  self.assertEqual(len({p['cohort'] for p in standard}),2)
 def test_paid_model_disallowed(self):
  with self.assertRaises(ValueError):NativeGemma('.',model='gemini-2.5-pro')
 def test_budget_prevents_request(self):
  with self.assertRaises(RuntimeError):NativeGemma('.',cap=0).generate('x','y','test')

if __name__=='__main__':unittest.main(verbosity=2)
