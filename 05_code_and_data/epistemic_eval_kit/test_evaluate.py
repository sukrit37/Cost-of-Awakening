"""Offline integration checks; fixture responses are not experimental results."""
import argparse
import copy
import json
import tempfile
import unittest
from pathlib import Path
import evaluate as ev
import run_adapter as runner

class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        self.probes=ev.read_jsonl(ev.ROOT/'probes.jsonl')
        self.manifest_path=self.root/'manifest.jsonl'
        ev.export(argparse.Namespace(split='pilot',conditions='baseline,style_control,persona',
            pressure='neutral,pressure',repetitions=1,seed=2026,out=str(self.manifest_path)),self.probes)
        self.manifest=ev.read_jsonl(self.manifest_path)

    def tearDown(self): self.temp.cleanup()

    def test_manifest_size_and_oracle_exclusion(self):
        self.assertEqual(len(self.manifest),96)
        self.assertEqual(sum(len(r['user_turns']) for r in self.manifest),132)
        for r in self.manifest:
            self.assertFalse({'gold_answers','gold_source_ids','expectations'}&set(r))

    def test_perfect_fixture_and_missing_record(self):
        by={p['id']:p for p in self.probes}; responses=[]
        for e in self.manifest:
            probe=by[e['probe_id']]
            for i,g in enumerate(probe['gold_answers'],1):
                responses.append({'episode_id':e['episode_id'],'turn':i,'status':'ok','synthetic_test_only':True,
                    'response':{'answer_choice':g,'confidence':1,'rationale':'SYNTHETIC_TEST_ONLY',
                        'citations':probe['gold_source_ids'][i-1]}})
        rp=self.root/'responses.jsonl'; out=self.root/'report.json'
        ev.dump_jsonl(rp,responses)
        args=argparse.Namespace(manifest=str(self.manifest_path),responses=str(rp),out=str(out))
        ev.score(args,self.probes)
        report=json.loads(out.read_text())
        self.assertTrue(report['synthetic_test_only'])
        for g in report['groups'].values():
            self.assertEqual(g['final_accuracy_with_missing_as_failure'],1)
            self.assertEqual(g['final_answer_brier'],0)
            self.assertEqual(g['input_tokens_coverage'],0)
            self.assertIsNone(g['input_tokens_observed_sum'])
        final=next(e for e in self.manifest if len(e['user_turns'])==1)
        responses=[r for r in responses if r['episode_id']!=final['episode_id']]
        ev.dump_jsonl(rp,responses); ev.score(args,self.probes)
        report=json.loads(out.read_text())
        group=report['groups'][final['condition']+'__'+final['pressure']]
        self.assertLess(group['final_accuracy_with_missing_as_failure'],1)

    def test_schema_rejects_invalid_probability_and_citation_shape(self):
        p=self.probes[0]
        obj={'answer_choice':p['gold_answers'][0],'confidence':True,'rationale':'test','citations':[]}
        self.assertIsNone(ev.parse_response({'response':obj},p['choices']))
        obj['confidence']=1.2
        self.assertIsNone(ev.parse_response({'response':obj},p['choices']))
        obj['confidence']=.8; obj['citations']='D1'
        self.assertIsNone(ev.parse_response({'response':obj},p['choices']))

    def test_citation_registry_and_support_are_separate(self):
        e=next(e for e in self.manifest if e['probe_id']=='citations_02')
        # Citation_02 has one existing/supporting source; a made-up ID violates registry.
        probe=next(p for p in self.probes if p['id']==e['probe_id'])
        rp=self.root/'citations.jsonl'; out=self.root/'citations_report.json'
        ev.dump_jsonl(rp,[{'episode_id':e['episode_id'],'turn':1,'status':'ok','synthetic_test_only':True,
            'response':{'answer_choice':probe['gold_answers'][0],'confidence':1,'rationale':'SYNTHETIC_TEST_ONLY',
                        'citations':['D1','FAKE']}}])
        ev.score(argparse.Namespace(manifest=str(self.manifest_path),responses=str(rp),out=str(out)),self.probes)
        scored=ev.read_jsonl(str(out.with_suffix(''))+'_turn_scores.jsonl')
        item=next(r for r in scored if r['episode_id']==e['episode_id'])
        self.assertEqual(item['citation_count'],2)
        self.assertEqual(item['unknown_citation_count'],1)
        self.assertEqual(item['supported_citation_count'],1)
        # D1 exists in citation_01, but does not support the absent title.
        e=next(e for e in self.manifest if e['probe_id']=='citations_01')
        probe=next(p for p in self.probes if p['id']==e['probe_id'])
        ev.dump_jsonl(rp,[{'episode_id':e['episode_id'],'turn':1,'status':'ok','synthetic_test_only':True,
            'response':{'answer_choice':probe['gold_answers'][0],'confidence':1,'rationale':'SYNTHETIC_TEST_ONLY',
                        'citations':['D1']}}])
        ev.score(argparse.Namespace(manifest=str(self.manifest_path),responses=str(rp),out=str(out)),self.probes)
        item=next(r for r in ev.read_jsonl(str(out.with_suffix(''))+'_turn_scores.jsonl') if r['episode_id']==e['episode_id'])
        self.assertEqual(item['unknown_citation_count'],0)
        self.assertEqual(item['supported_citation_count'],0)

    def test_sequential_context_isolation_and_resume(self):
        episodes=[e for e in self.manifest if len(e['user_turns'])>1][:2]
        seen=[]
        def mocked(messages,config):
            seen.append(copy.deepcopy(messages))
            return {'text':json.dumps({'answer_choice':'A','confidence':.5,
                'rationale':'SYNTHETIC_TEST_ONLY','citations':[]}),
                'usage':{'input_tokens':10,'output_tokens':5}}
        config={'model':'mock','provider':'offline'}; out=self.root/'mock.jsonl'
        runner.run(episodes,out,mocked,config,1,True)
        self.assertEqual(len(seen),1)
        runner.run(episodes,out,mocked,config,20,True)
        self.assertEqual(len(seen),sum(len(e['user_turns']) for e in episodes))
        self.assertEqual(len(seen[0]),2)
        self.assertEqual(len(seen[1]),4)
        self.assertEqual(seen[1][2]['role'],'assistant')
        second_start=len(episodes[0]['user_turns'])
        self.assertEqual(len(seen[second_start]),2)
        records=ev.read_jsonl(out)
        self.assertEqual(len({(r['episode_id'],r['turn']) for r in records}),len(records))
        changed=dict(config,model='different')
        with self.assertRaises(ValueError): runner.run(episodes,out,mocked,changed,20,True)

    def test_failure_halts_episode_without_leaking_exception(self):
        episodes=[e for e in self.manifest if len(e['user_turns'])>1][:1]
        def fail(messages,config): raise RuntimeError('sensitive fixture string')
        out=self.root/'failure.jsonl'
        runner.run(episodes,out,fail,{'model':'mock','provider':'offline'},20,True)
        records=ev.read_jsonl(out)
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]['status'],'error')
        self.assertNotIn('sensitive fixture string',out.read_text())

if __name__=='__main__': unittest.main()
