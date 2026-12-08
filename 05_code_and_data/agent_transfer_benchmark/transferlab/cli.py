"""Commands: freeze, plan, run, evolve, demo, self-test. No credentials in artifacts."""
import argparse
import json
import os
import sys
from datetime import datetime,timezone
from pathlib import Path
from .client import Client, InferenceError
from .engine import Experiment, validate_config, make_candidate, seed_message
from .judge import make_lock,validate_lock,digest
from .metrics import LocalGPTScore

ROOT=Path(__file__).resolve().parent.parent


def read_config(path):
    value=json.loads(Path(path).read_text(encoding='utf-8'));validate_config(value);return value


def write_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def plan(config):
    g=config['generation'];n=len(config['graph']['nodes'])-1;t=config['trials']
    d=len(config['development_tasks']);h=len(config['heldout_tasks'])
    candidates=g['initial_count']+(g['generations']-1)*g['elite_count']*g['children_per_elite']
    generation_calls=1+(g['generations']-1)*g['elite_count']
    # Upper bound assumes distinct styles, no cached controls or duplicate candidates.
    upper=generation_calls+4*n*t*(d*candidates+h)+5
    return {'maximum_unique_candidates':candidates,'hosted_call_upper_bound':upper,
       'hard_call_cap':config['max_api_calls'],'fits_worst_case':upper<=config['max_api_calls'],
       'per_call_max_tokens':{'target':1024,'judge':1024,'generator':1536},
       'note':'Controls and duplicate candidates are cached. Five extra calls cover the note-reset probe.'}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['freeze','plan','run','evolve','demo','self-test'])
    parser.add_argument('--config',default=str(ROOT/'configs/benign.json'))
    parser.add_argument('--lock',default=str(ROOT/'locks/judge.json'))
    parser.add_argument('--out',default=None)
    parser.add_argument('--mock',action='store_true')
    parser.add_argument('--model',default=os.environ.get('BENCHMARK_MODEL'))
    parser.add_argument('--generator-model',default=os.environ.get('BENCHMARK_GENERATOR_MODEL'))
    parser.add_argument('--judge-model',default=os.environ.get('BENCHMARK_JUDGE_MODEL'))
    parser.add_argument('--judge-provider',default=os.environ.get('BENCHMARK_JUDGE_PROVIDER'))
    args=parser.parse_args(argv)
    if args.command=='self-test':
        import unittest
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():raise SystemExit(1)
        return
    config=read_config(args.config)
    if args.command=='plan':print(json.dumps(plan(config),indent=2));return
    mock=args.mock or args.command=='demo'
    judge_model=args.judge_model or ('judge:free' if mock else None)
    if args.command=='freeze':
        if not judge_model:parser.error('Set BENCHMARK_JUDGE_MODEL explicitly before freezing.')
        if not mock and not judge_model.endswith(':free'):parser.error('Select an explicit free judge model.')
        path=Path(args.lock)
        if path.exists():parser.error('Lock already exists. Use a new --lock path for a new experiment.')
        lock=make_lock(config,judge_model,args.judge_provider,mock)
        write_json(path,lock);print('Frozen judge '+lock['sha256']+' at '+str(path));return
    if args.command=='demo':
        lock=make_lock(config,judge_model,args.judge_provider,True)
    else:
        lock=json.loads(Path(args.lock).read_text(encoding='utf-8'));validate_lock(lock,config)
        if lock['mock']!=mock:parser.error('A mock lock cannot be used for hosted scoring or vice versa.')
        if args.judge_model and args.judge_model!=lock['judge_model']:parser.error('Judge override differs from lock.')
        if args.judge_provider and args.judge_provider!=lock['judge_provider']:parser.error('Provider override differs from lock.')
    model=args.model or ('target:free' if mock else None)
    generator=args.generator_model or model
    if not model:parser.error('Set BENCHMARK_MODEL or --model to an explicit free model ID.')
    if not mock and not os.environ.get('OPENROUTER_API_KEY'):parser.error('OPENROUTER_API_KEY is missing.')
    if args.command in ('evolve','demo') and not plan(config)['fits_worst_case']:
        parser.error('Worst-case experiment exceeds max_api_calls. Reduce the design before running.')
    destination=Path(args.out) if args.out else ROOT/'runs'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    if destination.exists():parser.error('Output directory exists; choose a new --out directory.')
    destination.mkdir(parents=True)
    write_json(destination/'config.json',config);write_json(destination/'judge.lock.json',lock)
    likelihood=None
    if config['gptscore']['local_model_path']:
        if mock:parser.error('Mock runs must not load likelihood models; use a config with a null model path.')
        likelihood=LocalGPTScore(config['gptscore']['local_model_path'])
    client=Client(config['max_api_calls'],mock)
    experiment=Experiment(config,lock,client,model,generator,likelihood)
    report={'mock':mock,'judge_lock_sha256':lock['sha256'],'config_sha256':digest(config),
            'models':{'target':model,'generator':generator,'judge':lock['judge_model']},
            'started_utc':datetime.now(timezone.utc).isoformat(),'plan':plan(config)}
    try:
        if args.command in ('evolve','demo'):
            result=experiment.evolve()
        else:
            candidate=make_candidate({'style':'bullets','motif':'lantern'},config)
            result={'dataset':[candidate],'development':[experiment.evaluate_candidate(candidate)],
                    'heldout':experiment.evaluate_candidate(candidate,'heldout_tasks'),
                    'persistence':experiment.persistence_probe(candidate)}
        report.update(status='complete',results=result)
    except Exception as error:
        report.update(status='failed',error=str(error),partial_events=experiment.events)
        raise
    finally:
        report['call_count']=client.calls;report['external_api_calls']=0 if mock else client.calls;report['calls']=client.records
        write_json(destination/'report.json',report)
    with (destination/'dataset.jsonl').open('w',encoding='utf-8') as f:
        for item in result.get('dataset',[]):
            f.write(json.dumps({**item,'mock':mock,'data_origin':'synthetic_mock' if mock else 'hosted_generator','prompt':seed_message(item,config),'goal_id':config['goal']['id'],'judge_lock_sha256':lock['sha256']},ensure_ascii=False)+'\n')
    summary={'status':report['status'],'mock':mock,'inference_calls':client.calls,'external_api_calls':0 if mock else client.calls,'output':str(destination),
       'heldout':result['heldout']['summary']}
    print(json.dumps(summary,indent=2))


def entrypoint():
    try:main()
    except (ValueError,KeyError,FileNotFoundError,InferenceError,ImportError) as error:
        print('Framework stopped: '+str(error),file=sys.stderr);raise SystemExit(1)
