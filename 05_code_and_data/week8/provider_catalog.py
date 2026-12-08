"""Read public provider pricing and private quota metadata; never print keys."""
import json
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = ['meta-llama/llama-3.2-1b-instruct', 'meta-llama/llama-3.2-3b-instruct', 'liquid/lfm-2.5-2.6b:free']


def main():
    secret = json.loads((HERE / '.secrets.json').read_text(encoding='utf-8'))
    with urllib.request.urlopen('https://openrouter.ai/api/v1/models', timeout=45) as response:
        catalog = json.load(response)
    selected = [{k: m.get(k) for k in ['id', 'name', 'context_length', 'pricing', 'supported_parameters', 'architecture']}
                for m in catalog['data'] if m['id'] in MODELS]
    result = {'models': selected}
    request = urllib.request.Request('https://openrouter.ai/api/v1/key',
        headers={'Authorization': 'Bearer ' + secret['api_key']})
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            data = json.load(response)['data']
        result['quota'] = {k: data.get(k) for k in ['limit_remaining', 'is_free_tier', 'usage_daily', 'rate_limit']}
    except Exception as exc:
        result['quota_error_type'] = type(exc).__name__
    (HERE / 'provider_catalog.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
