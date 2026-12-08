"""One bounded gateway connectivity test; never prints credentials."""
import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='provider_probe.json')
    parser.add_argument('--model', default='auto')
    parser.add_argument('--direct-openrouter', action='store_true')
    parser.add_argument('--activate', action='store_true')
    args = parser.parse_args()
    secret = json.loads((HERE / '.secrets.json').read_text(encoding='utf-8'))
    if args.direct_openrouter:
        keys = json.loads((HERE / '.provider-keys.local.json').read_text(encoding='utf-8'))
        secret = {'base_url': 'https://openrouter.ai/api/v1', 'api_key': keys['openrouter']}
    body = {'model': args.model, 'messages': [{'role': 'user', 'content': 'Reply with exactly READY.'}],
            'temperature': 0, 'max_tokens': 64}
    if args.direct_openrouter:
        body['provider'] = {'allow_fallbacks': False, 'require_parameters': True}
    request = urllib.request.Request(secret['base_url'].rstrip('/') + '/chat/completions',
        data=json.dumps(body).encode(), headers={'Authorization': 'Bearer ' + secret['api_key'],
        'Content-Type': 'application/json'})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.load(response)
        result = {'status': 'ok', 'response': data, 'latency_s': time.perf_counter() - started}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode('utf-8', errors='replace')
        raw = raw.replace(secret['api_key'], '[REDACTED]')
        result = {'status': 'error', 'http_status': exc.code, 'error': raw[:1800]}
    except Exception as exc:
        result = {'status': 'error', 'error_type': type(exc).__name__}
    (HERE / args.out).write_text(json.dumps(result, indent=2), encoding='utf-8')
    if args.activate and result['status'] == 'ok':
        (HERE / '.secrets.json').write_text(json.dumps(secret), encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
