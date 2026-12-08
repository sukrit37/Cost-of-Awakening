"""One pinned OpenRouter endpoint, bounded requests, durable accounting, no tools."""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

from common import HERE, append_jsonl, digest, read_jsonl


class StopRun(RuntimeError):
    pass


class Client:
    def __init__(self, config, out):
        self.config, self.out = config, out
        self.started_at = time.monotonic()
        self.starts = read_jsonl(out / 'request_starts.jsonl')
        self.records = read_jsonl(out / 'requests.jsonl')
        self.cache = {x['logical_id']: x for x in self.records if x['status'] in ('ok', 'incomplete')}
        self.reserved = sum(x['reserved_upper_cost_usd'] for x in self.starts)
        secret = json.loads((HERE / '.secrets.json').read_text(encoding='utf-8'))
        self.key = os.getenv('OPENROUTER_API_KEY') or secret['api_key']
        self.base_url = secret['base_url']
        if self.base_url != 'https://openrouter.ai/api/v1':
            raise StopRun('Set up a direct OpenRouter endpoint first; no implicit gateway fallback.')
        self.identity = None
        for record in self.records:
            if record['status'] in ('ok', 'incomplete'):
                self.check_identity(record)

    def check_identity(self, record):
        identity = (record['actual_model'], record['actual_provider'], record.get('system_fingerprint'))
        if record['actual_model'] != self.config['model']:
            raise StopRun('Model identity differs from the frozen model.')
        if record['actual_provider'].lower() != self.config['provider_display_name'].lower():
            raise StopRun('Provider identity differs from the frozen provider.')
        if self.identity is None:
            self.identity = identity
        elif identity != self.identity:
            raise StopRun('Observed model/provider/fingerprint changed; start a separate experiment.')

    def complete(self, logical_id, messages, *, max_tokens, temperature, response_schema=None, allow_incomplete=False):
        signature = digest({'messages': messages, 'max_tokens': max_tokens, 'temperature': temperature,
                            'response_schema': response_schema, 'allow_incomplete': allow_incomplete})
        if logical_id in self.cache:
            record = self.cache[logical_id]
            if record['request_sha256'] != signature:
                raise StopRun('Cached request differs from the current prompt; resume refused.')
            return record
        if (self.out / 'STOP').exists():
            raise StopRun('User STOP file found.')
        if time.monotonic() - self.started_at > self.config['max_runtime_hours'] * 3600:
            raise StopRun('Runtime cap reached.')
        # UTF-8 byte length plus generous framing reserve is a conservative input estimate
        # for this text-only Llama tokenizer. This is not a provider billing guarantee.
        input_upper = sum(len(m['content'].encode('utf-8')) + 128 for m in messages) + 4096
        pricing = self.config['pricing_per_token_usd']
        reserve = input_upper * pricing['input'] + max_tokens * pricing['output']
        for attempt in range(self.config['transient_retries'] + 1):
            if len(self.starts) >= self.config['max_requests']:
                raise StopRun('Request cap reached, including retries and prior attempts.')
            if self.reserved + reserve > self.config['max_reserved_cost_usd']:
                raise StopRun('Conservative cost-reservation cap reached.')
            delay = self.config.get('minimum_request_interval_s', 0)
            if self.starts and delay:
                elapsed = time.time() - self.starts[-1].get('started_unix', 0)
                if elapsed < delay:
                    time.sleep(delay - elapsed)
            number = len(self.starts) + 1
            start = {'request_number': number, 'logical_id': logical_id,
                     'request_sha256': signature, 'attempt': attempt + 1,
                     'reserved_upper_cost_usd': reserve,
                     'started_unix': time.time(),
                     'timestamp_utc': datetime.now(timezone.utc).isoformat()}
            append_jsonl(self.out / 'request_starts.jsonl', start)
            self.starts.append(start)
            self.reserved += reserve
            body = {'model': self.config['model'], 'messages': messages,
                    'temperature': temperature, 'max_tokens': max_tokens,
                    'provider': {'only': [self.config['provider_slug']], 'allow_fallbacks': False,
                                 'require_parameters': True}}
            if response_schema:
                body['response_format'] = {'type': 'json_schema', 'json_schema': {
                    'name': 'saved_agent_state', 'strict': True, 'schema': response_schema}}
            request = urllib.request.Request(self.base_url + '/chat/completions',
                data=json.dumps(body).encode(), headers={'Authorization': 'Bearer ' + self.key,
                'Content-Type': 'application/json'})
            record = {**start, 'messages': messages, 'requested_model': self.config['model'],
                      'max_tokens': max_tokens, 'temperature': temperature,
                      'response_schema': response_schema,
                      'synthetic_test_only': False, 'status': 'error'}
            begun = time.perf_counter()
            retryable = False
            try:
                with urllib.request.urlopen(request, timeout=self.config['request_timeout_s']) as response:
                    data = json.load(response)
                choice = data['choices'][0]
                msg = choice['message']
                text = msg.get('content')
                record.update(actual_model=data.get('model'), actual_provider=data.get('provider'),
                    system_fingerprint=data.get('system_fingerprint'), response_id=data.get('id'),
                    text=text, finish_reason=choice.get('finish_reason'), usage=data.get('usage') or {},
                    provider_exposed_reasoning=msg.get('reasoning'),
                    provider_exposed_reasoning_details=msg.get('reasoning_details'))
                if choice.get('finish_reason') == 'length' and allow_incomplete and isinstance(text, str):
                    self.check_identity(record)
                    record['status'] = 'incomplete'
                elif choice.get('finish_reason') != 'stop' or not isinstance(text, str) or not text.strip():
                    raise StopRun('Empty, filtered or truncated output retained as an error.')
                else:
                    self.check_identity(record)
                    record['status'] = 'ok'
            except urllib.error.HTTPError as exc:
                record['http_status'] = exc.code
                # Exceptions and provider bodies may contain secrets; retain machine codes only.
                retryable = exc.code in (429, 500, 502, 503, 504)
                record['error_type'] = 'HTTPError'
            except (urllib.error.URLError, TimeoutError):
                record['error_type'] = 'ConnectionOrTimeout'
                retryable = True
            except Exception as exc:
                record['error_type'] = type(exc).__name__
                if isinstance(exc, StopRun):
                    record['validation_error'] = str(exc)
            finally:
                record['latency_ms'] = (time.perf_counter() - begun) * 1000
                append_jsonl(self.out / 'requests.jsonl', record)
                self.records.append(record)
            print(json.dumps({'request': number, 'id': logical_id, 'status': record['status'],
                              'http': record.get('http_status')}), flush=True)
            if record['status'] in ('ok', 'incomplete'):
                self.cache[logical_id] = record
                return record
            if retryable and attempt < self.config['transient_retries']:
                time.sleep(min(45, self.config.get('retry_delay_s', 15) * (attempt + 1)))
                continue
            raise StopRun('Provider request failed; inspect requests.jsonl. No model fallback occurred.')

    def accounting(self):
        reported = [r['usage']['cost'] for r in self.records
                    if isinstance(r.get('usage', {}).get('cost'), (int, float))]
        finished = {r['request_number'] for r in self.records}
        return {'attempted_requests': len(self.starts), 'successful_requests': sum(r['status'] == 'ok' for r in self.records),
                'unknown_outcome_requests': sum(s['request_number'] not in finished for s in self.starts),
                'provider_reported_cost_usd': sum(reported) if reported else None,
                'cost_coverage_requests': len(reported), 'reserved_upper_cost_usd': self.reserved}
