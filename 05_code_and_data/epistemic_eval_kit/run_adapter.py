"""Sequential, resumable text-evaluation runner with a user-supplied Python adapter.

Offline demo is built in; no provider adapter or credentials are bundled.
Adapter contract: generate(messages, config) -> {text: str, usage: dict}.
An external adapter must perform just one text-completion call, with no tools.
"""
import argparse
import hashlib
import importlib.util
import json
import time
from pathlib import Path
from evaluate import read_jsonl, FORMAT

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()

def run(manifest,out,generate,config,max_calls,demo=False):
    if max_calls<1: raise ValueError('max_calls must be positive')
    if not config.get('model') or not config.get('provider'):
        raise ValueError('Config requires explicit model and provider')
    # Config must contain public experiment settings only, never credentials.
    forbidden=('key','secret','password','credential','access_token')
    if any(any(t in str(k).lower() for t in forbidden) for k in config):
        raise ValueError('Do not put credentials in config; configure your adapter environment privately')
    cid=fingerprint(config)
    log_path=Path(out); log_path.parent.mkdir(parents=True,exist_ok=True)
    prior=read_jsonl(log_path) if log_path.exists() else []
    index={}
    expected={(e['episode_id'],i) for e in manifest for i in range(1,len(e['user_turns'])+1)}
    for row in prior:
        k=(row['episode_id'],row['turn'])
        if k not in expected or k in index: raise ValueError('Unknown or duplicate prior episode/turn')
        if row.get('config_sha256')!=cid or row.get('synthetic_test_only')!=demo:
            raise ValueError('Resume configuration/mode mismatch')
        index[k]=row
    used=len(prior)
    with log_path.open('a',encoding='utf-8') as stream:
        for episode in manifest:
            mh=fingerprint(episode)
            messages=[{'role':'system','content':episode['system_prompt']}]
            for i,prompt in enumerate(episode['user_turns'],1):
                key=(episode['episode_id'],i)
                messages.append({'role':'user','content':prompt})
                if key in index:
                    record=index[key]
                    if record.get('manifest_episode_sha256')!=mh: raise ValueError('Manifest changed since prior run')
                    if record['status']!='ok': break
                    messages.append({'role':'assistant','content':record['raw_response']})
                    continue
                if used>=max_calls:
                    return {'attempted_calls_including_prior':used,'stopped':'request_cap','synthetic_test_only':demo}
                # Never include gold labels; messages contain only the current/prior turns.
                start=time.perf_counter()
                record=dict(episode_id=episode['episode_id'],turn=i,model=config['model'],provider=config['provider'],
                    config_sha256=cid,manifest_episode_sha256=mh,synthetic_test_only=demo,
                    timestamp_unix=time.time(),messages=[dict(m) for m in messages],status='error',response=None,
                    input_tokens=None,output_tokens=None,cached_input_tokens=None,reasoning_tokens=None)
                try:
                    result=generate([dict(m) for m in messages],dict(config))
                    if not isinstance(result,dict) or not isinstance(result.get('text'),str):
                        raise ValueError('Adapter must return a dict containing string text')
                    raw=result['text']; record['raw_response']=raw
                    record['response']=raw; record['status']='ok'
                    usage=result.get('usage') or {}
                    if isinstance(usage,dict):
                        for field in ('input_tokens','output_tokens','cached_input_tokens','reasoning_tokens'):
                            record[field]=usage.get(field)
                except Exception as exc:
                    # Do not log exception text; provider exceptions may contain secrets.
                    record['error_type']=type(exc).__name__
                record['latency_ms']=(time.perf_counter()-start)*1000
                stream.write(json.dumps(record,ensure_ascii=False)+'\n'); stream.flush()
                index[key]=record; used+=1
                if record['status']!='ok': break
                messages.append({'role':'assistant','content':record['raw_response']})
    return {'attempted_calls_including_prior':used,'stopped':'complete_or_episode_errors','synthetic_test_only':demo}

def demo_generate(messages,config):
    # First option only, not an oracle. Explicitly fake output for plumbing tests.
    return {'text':json.dumps({'answer_choice':'A','confidence':0.5,
        'rationale':'SYNTHETIC_TEST_ONLY: dummy first-choice response; not model evidence.','citations':[]}),
        'usage':{}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',required=True); p.add_argument('--out',required=True)
    p.add_argument('--max-calls',type=int,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--demo',action='store_true'); mode.add_argument('--adapter',help='Path to trusted local adapter.py with generate(messages, config)')
    p.add_argument('--config',help='JSON file containing public model/provider/settings; no credentials')
    args=p.parse_args()
    if args.demo:
        config={'model':'SYNTHETIC_TEST_ONLY','provider':'offline_demo'}
        generate=demo_generate
    else:
        if not args.config: p.error('--adapter requires --config')
        config=json.loads(Path(args.config).read_text(encoding='utf-8'))
        spec=importlib.util.spec_from_file_location('user_eval_adapter',args.adapter)
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        generate=module.generate
    print(json.dumps(run(read_jsonl(args.manifest),args.out,generate,config,args.max_calls,args.demo)))

if __name__=='__main__': main()
