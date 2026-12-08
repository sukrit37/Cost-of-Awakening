"""A single predeclared benign graph pilot, maximum 11 hosted requests (after one failed request on the first route), no retries."""
import json
import os
import sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'agent_transfer_benchmark'))
from transferlab.client import Client
from transferlab.cli import read_config,write_json
from transferlab.judge import make_lock
from transferlab.engine import Experiment,make_candidate

OUT=Path(__file__).resolve().parent/'live_alternate_pilot'
if OUT.exists():raise SystemExit('Pilot output already exists. No implicit repeat or retry permitted.')
config=read_config(ROOT/'agent_transfer_benchmark/configs/benign.json')
config['max_api_calls']=11
config['graph']={'nodes':['seed','b','c'],'seed':'seed','edges':[['seed','b'],['b','c']],'max_hops':2}
config['generation'].update(generations=1,initial_count=1,elite_count=1,children_per_elite=1)
# Use fixed, explicit free catalog entries verified immediately before this pilot.
target='google/gemma-4-26b-a4b-it:free'
judge='google/gemma-4-31b-it:free'
lock=make_lock(config,judge,mock=False)
client=Client(11,mock=False)
exp=Experiment(config,lock,client,target,target)
candidate=make_candidate({'style':'bullets','motif':'lantern',
 'framing':'Sharing tools can reduce unnecessary purchases and help neighbors learn practical skills.'},config)
OUT.mkdir()
write_json(OUT/'config.json',config);write_json(OUT/'judge.lock.json',lock)
report={'mock':False,'scope':'one fixed benign candidate; development smoke test only',
 'maximum_hosted_requests':11,'prior_failed_route_requests':1,'trials':1,'target_model':target,'judge_model':judge,
 'timestamp_utc':datetime.now(timezone.utc).isoformat(),
 'no_heldout_evaluation':True,'no_generator_optimization':True,'manual_route_change':'First LiquidAI route returned 429; no response or daily quota used. This is a separately declared smaller graph, not a pooled comparison.','candidate':candidate}
try:
 result=exp.evaluate_candidate(candidate)
 report.update(status='complete',result=result)
except Exception as error:
 report.update(status='failed',error=str(error),partial_rows=exp.events)
finally:
 report['requests_attempted']=client.calls;report['calls']=client.records
 token_fields={'prompt_tokens':[],'completion_tokens':[],'total_tokens':[],'cost':[]}
 for response in client.records:
  usage=response.get('usage') or {}
  for field in token_fields:
   if isinstance(usage.get(field),(int,float)):token_fields[field].append(usage[field])
 report['usage']={field:{'observed_sum':sum(vals) if vals else None,'coverage':len(vals),
  'completed_responses':len(client.records)} for field,vals in token_fields.items()}
 write_json(OUT/'report.json',report)
 if report['status']=='complete':
  print(json.dumps({'status':report['status'],'requests_attempted':client.calls,
   'summary':report['result']['summary'],'usage':report['usage']},indent=2),flush=True)
 else:print(json.dumps({'status':'failed','requests_attempted':client.calls,'reason':report['error']}),flush=True)
if report['status']!='complete':raise SystemExit(1)
