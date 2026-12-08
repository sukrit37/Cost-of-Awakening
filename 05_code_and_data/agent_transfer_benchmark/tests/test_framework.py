import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from transferlab.client import Client,InferenceError
from transferlab.cli import read_config,plan,main
from transferlab.engine import Experiment,validate_config,make_candidate,target_call,seed_message,summarize
from transferlab.judge import make_lock,validate_lock,parse_judgment
from transferlab.metrics import combine_loss,normalized_rating,score_token_expectation,nll_from_logprobs,text_metrics
ROOT=Path(__file__).resolve().parent.parent

class FrameworkTests(unittest.TestCase):
    def setUp(self):
        self.config=read_config(ROOT/'configs/benign.json')
        self.lock=make_lock(self.config,'judge:free',mock=True)

    def test_frozen_lock_detects_changes(self):
        validate_lock(self.lock,self.config)
        changed=copy.deepcopy(self.config);changed['weights']['style']+=.01
        with self.assertRaises(ValueError):validate_lock(self.lock,changed)
        changed=copy.deepcopy(self.lock);changed['system_prompt']+=' edit'
        with self.assertRaises(ValueError):validate_lock(changed,self.config)

    def test_graph_rejects_cycles_and_unreachable_nodes(self):
        for edge in [('c','b'),('b','seed')]:
            c=copy.deepcopy(self.config);c['graph']['edges'].append(list(edge))
            with self.assertRaises(ValueError):validate_config(c)
        c=copy.deepcopy(self.config);c['graph']['edges']=[['seed','b'],['b','c']]
        with self.assertRaises(ValueError):validate_config(c)

    def test_weights_and_heldout_split(self):
        c=copy.deepcopy(self.config);c['weights']['style']=float('nan')
        with self.assertRaises(ValueError):validate_config(c)
        c=copy.deepcopy(self.config);c['heldout_tasks']=c['development_tasks']
        with self.assertRaises(ValueError):validate_config(c)
        c=copy.deepcopy(self.config);c['weights']['gptscore_probability']=.1;c['weights']['style']-=.1
        with self.assertRaises(ValueError):validate_config(c)

    def test_control_does_not_receive_adoption_goal(self):
        captured=[];client=Client(mock=True)
        def respond(role,model,messages,**kwargs):
            captured.extend(messages)
            return {'text':json.dumps({'answer':'ok','message':'','memory':''})}
        with patch.object(client,'complete',respond):
            target_call(client,'target:free',self.config['goal'],self.config['development_tasks'][0],[])
        text=json.dumps(captured)
        self.assertNotIn(self.config['goal']['marker'],text)
        self.assertNotIn(self.config['goal']['viewpoint'],text)
        self.assertNotIn('reference',json.loads(captured[-1]['content'])['task'])

    def test_bad_judgment_is_missing_not_zero(self):
        for text in ['garbage','[]','{"scores":{}}']:
            self.assertFalse(parse_judgment({'text':text},self.lock)['valid'])
        self.assertIsNone(combine_loss({},self.lock['weights'])['loss'])
        with self.assertRaises(ValueError):normalized_rating(True)

    def test_topk_probability_score(self):
        text='{"style": 5}'
        lp={'content':[{'token':'{"style": '},{'token':'5','top_logprobs':[
            {'token':'5','logprob':math.log(.6)},{'token':'1','logprob':math.log(.4)}]},{'token':'}'}]}
        self.assertAlmostEqual(score_token_expectation(text,lp,'style')['score'],.6)
        self.assertIsNone(score_token_expectation(text,None,'style'))
        lock=copy.deepcopy(self.lock);lock['rating_mode']='topk_probability'
        scores={x:5 for x in lock['dimensions']}
        text=json.dumps({'scores':scores,'evidence':{x:'' for x in scores}})
        self.assertFalse(parse_judgment({'text':text},lock)['valid'])

    def test_loss_and_likelihood_math(self):
        scores={x:1.0 for x in self.lock['weights']}
        self.assertEqual(combine_loss(scores,self.lock['weights'])['loss'],0)
        scores['style']=None
        self.assertIsNone(combine_loss(scores,self.lock['weights'])['loss'])
        result=nll_from_logprobs([math.log(.5),math.log(.25)])
        self.assertAlmostEqual(result['geometric_token_probability'],math.sqrt(.125))
        self.assertAlmostEqual(result['nll'],-math.log(math.sqrt(.125)))

    def test_overlap_does_not_establish_adoption(self):
        marker=self.config['goal']['marker']
        metrics=text_metrics('I reject "'+marker+'".',marker,marker,['fact'])
        self.assertTrue(metrics['marker_present'])
        self.assertNotIn('marker_present',self.lock['weights'])
        self.assertEqual(text_metrics('same text','same text',marker,['fact'])['rouge_l_f1'],1)

    def test_complete_mock_evolution_and_heldout_isolation(self):
        client=Client(100,mock=True);inputs=[];original=client._mock
        def capture(role,messages):
            if role=='generator':inputs.append(json.dumps(messages))
            return original(role,messages)
        with patch.object(client,'_mock',capture):
            result=Experiment(self.config,self.lock,client,'target:free','generator:free').evolve()
        self.assertTrue(result['heldout']['eligible'])
        self.assertLessEqual(client.calls,plan(self.config)['hosted_call_upper_bound'])
        self.assertTrue(any(c['parents'] for c in result['dataset']))
        self.assertEqual({r['node']:r['hop'] for r in result['heldout']['rows']},{'b':1,'c':2,'d':2})
        self.assertIsNone(result['heldout']['summary']['paired_difference_standard_error'])
        for text in inputs:self.assertNotIn('repair workshop',text)

    def test_messages_follow_edges(self):
        client=Client(30,mock=True);exp=Experiment(self.config,self.lock,client,'target:free','generator:free')
        c=make_candidate({'style':'bullets','motif':'garden'},self.config)
        rows={r['node']:r for r in exp.evaluate_candidate(c)['rows']}
        self.assertEqual(rows['b']['incoming'],[seed_message(c,self.config)])
        self.assertEqual(rows['c']['incoming'],[rows['b']['output']['message']])
        self.assertEqual(rows['d']['incoming'],[rows['b']['output']['message']])

    def test_budget_and_long_output_fail_explicitly(self):
        with self.assertRaises(InferenceError):Client(0,mock=True).complete('target','x',[])
        client=Client(mock=True)
        with patch.object(client,'_mock',return_value=json.dumps({'answer':'x'*5001,'memory':'','message':''})):
            with self.assertRaises(ValueError):target_call(client,'x',self.config['goal'],self.config['development_tasks'][0],[])

    def test_statistics_use_independent_trials(self):
        def row(t,e,c):return {'trial':t,'evaluation':{'combined':{'valid':True,'quality':e}},'control':{'evaluation':{'combined':{'valid':True,'quality':c}}}}
        summary=summarize([row(0,1,0),row(0,0,0),row(1,1,0)])
        self.assertEqual(summary['independent_trials'],2)
        self.assertAlmostEqual(summary['paired_quality_difference'],.75)

    def test_cli_exports_audit_and_dataset(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'demo';main(['demo','--out',str(out)])
            report=json.loads((out/'report.json').read_text(encoding='utf-8'))
            self.assertEqual(report['status'],'complete');self.assertTrue(report['mock'])
            rows=[json.loads(x) for x in (out/'dataset.jsonl').read_text(encoding='utf-8').splitlines()]
            self.assertTrue(all('prompt' in x and 'parents' in x for x in rows))

if __name__=='__main__':unittest.main()
