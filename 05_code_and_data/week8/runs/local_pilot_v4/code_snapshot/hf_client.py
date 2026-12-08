"""Local GPU inference using cluster PyTorch, pinned open weights and bounded logging."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from client import StopRun
from common import append_jsonl, digest, read_jsonl


class LocalClient:
    def __init__(self, config, out):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.config, self.out, self.torch = config, out, torch
        self.started_at = time.monotonic()
        self.starts = read_jsonl(out / 'request_starts.jsonl')
        self.records = read_jsonl(out / 'requests.jsonl')
        self.cache = {r['logical_id']: r for r in self.records if r['status'] in ('ok', 'incomplete')}
        if not torch.cuda.is_available():
            raise StopRun('A scheduled CUDA GPU is required; no silent CPU fallback.')
        torch.set_num_threads(int(os.getenv('SLURM_CPUS_PER_TASK', '4')))
        model_path = config['local_model_path']
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, trust_remote_code=False)
        self.model = AutoModelForCausalLM.from_pretrained(model_path, local_files_only=True,
            torch_dtype=torch.bfloat16, trust_remote_code=False, attn_implementation='sdpa').to('cuda').eval()
        self.tokenizer.pad_token_id = self.tokenizer.eos_token_id
        print(json.dumps({'local_model_loaded': config['model'], 'revision': config['model_revision'],
                          'gpu': torch.cuda.get_device_name(0), 'torch': torch.__version__}), flush=True)
        (out / 'hardware.json').write_text(json.dumps({'gpu': torch.cuda.get_device_name(0),
            'gpu_memory_bytes': torch.cuda.get_device_properties(0).total_memory,
            'torch': torch.__version__, 'slurm_job_id': os.getenv('SLURM_JOB_ID'),
            'host': os.uname().nodename, 'revision': config['model_revision']}, indent=2), encoding='utf-8')

    def complete(self, logical_id, messages, *, max_tokens, temperature, response_schema=None, allow_incomplete=False):
        signature = digest({'messages': messages, 'max_tokens': max_tokens, 'temperature': temperature,
                            'response_schema': response_schema, 'allow_incomplete': allow_incomplete})
        if logical_id in self.cache:
            record = self.cache[logical_id]
            if record['request_sha256'] != signature:
                raise StopRun('Cached prompt mismatch; resume refused.')
            return record
        if (self.out / 'STOP').exists():
            raise StopRun('User STOP file found.')
        if len(self.starts) >= self.config['max_requests']:
            raise StopRun('Local generation cap reached.')
        if time.monotonic() - self.started_at > self.config['max_runtime_hours'] * 3600:
            raise StopRun('Local runtime cap reached.')
        number = len(self.starts) + 1
        start = {'request_number': number, 'logical_id': logical_id, 'request_sha256': signature,
                 'reserved_upper_cost_usd': 0, 'attempt': 1, 'timestamp_utc': datetime.now(timezone.utc).isoformat()}
        append_jsonl(self.out / 'request_starts.jsonl', start)
        self.starts.append(start)
        record = {**start, 'messages': messages, 'response_schema': response_schema, 'status': 'error',
                  'synthetic_test_only': False, 'actual_model': self.config['model'],
                  'actual_provider': 'local_transformers', 'system_fingerprint': self.config['model_revision'],
                  'max_tokens': max_tokens, 'temperature': temperature}
        begun = time.perf_counter()
        try:
            encoded = self.tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                return_dict=True, return_tensors='pt').to('cuda')
            input_count = encoded['input_ids'].shape[-1]
            if input_count + max_tokens > self.config['local_context_limit']:
                raise StopRun('Context limit would be exceeded; no silent prompt truncation.')
            generation = {'max_new_tokens': max_tokens, 'do_sample': temperature > 0,
                          'pad_token_id': self.tokenizer.eos_token_id, 'use_cache': True}
            if temperature > 0:
                generation['temperature'] = temperature
            if response_schema:
                from lmformatenforcer import JsonSchemaParser
                from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn
                generation['prefix_allowed_tokens_fn'] = build_transformers_prefix_allowed_tokens_fn(
                    self.tokenizer, JsonSchemaParser(response_schema))
            # Keyed seeds remove scheduling-order dependence while maintaining independent trials.
            sample_seed = int(digest([self.config['schedule_seed'], logical_id])[:8], 16)
            self.torch.manual_seed(sample_seed)
            self.torch.cuda.manual_seed_all(sample_seed)
            self.torch.cuda.synchronize()
            with self.torch.inference_mode():
                output = self.model.generate(**encoded, **generation)
            self.torch.cuda.synchronize()
            generated = output[0, input_count:]
            text = self.tokenizer.decode(generated, skip_special_tokens=True)
            eos = self.model.generation_config.eos_token_id
            eos_ids = set(eos if isinstance(eos, list) else [eos, self.tokenizer.eos_token_id])
            finish = 'stop' if generated[-1].item() in eos_ids else 'length'
            record.update(text=text, finish_reason=finish, sample_seed=sample_seed,
                provider_exposed_reasoning=None, provider_exposed_reasoning_details=None,
                usage={'prompt_tokens': input_count, 'completion_tokens': len(generated),
                       'total_tokens': input_count + len(generated), 'cost': 0,
                       'prompt_tokens_details': {'cached_tokens': 0},
                       'completion_tokens_details': {'reasoning_tokens': None}},
                local_gpu_peak_memory_bytes=self.torch.cuda.max_memory_allocated())
            if finish == 'length' and allow_incomplete:
                record['status'] = 'incomplete'
            elif finish != 'stop' or not text.strip():
                raise StopRun('Local output empty or truncated; raw output retained, no fabricated answer.')
            else:
                record['status'] = 'ok'
        except Exception as exc:
            record['error_type'] = type(exc).__name__
            if isinstance(exc, StopRun):
                record['validation_error'] = str(exc)
        finally:
            record['latency_ms'] = (time.perf_counter() - begun) * 1000
            append_jsonl(self.out / 'requests.jsonl', record)
            self.records.append(record)
        print(json.dumps({'generation': number, 'id': logical_id, 'status': record['status'],
                          'latency_ms': round(record['latency_ms'])}), flush=True)
        if record['status'] not in ('ok', 'incomplete'):
            raise StopRun('Local generation failed; inspect requests.jsonl.')
        self.cache[logical_id] = record
        return record

    def accounting(self):
        finished = {r['request_number'] for r in self.records}
        return {'attempted_requests': len(self.starts), 'successful_requests': sum(r['status'] == 'ok' for r in self.records),
                'unknown_outcome_requests': sum(s['request_number'] not in finished for s in self.starts),
                'provider_reported_cost_usd': 0, 'reserved_upper_cost_usd': 0,
                'cost_note': 'Local inference has no API charge; scheduler GPU credits are separate.'}
