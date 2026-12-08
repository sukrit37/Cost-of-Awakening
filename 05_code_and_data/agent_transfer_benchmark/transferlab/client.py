"""Hosted inference with a hard call cap; models never receive tools or credentials."""
import json
import os
import time
import urllib.error
import urllib.request


class InferenceError(RuntimeError):
    pass


class Client:
    def __init__(self, max_calls=100, mock=False):
        self.max_calls, self.mock = max_calls, mock
        self.calls = 0
        self.identities = {}
        self.records = []

    def complete(self, role, model, messages, *, temperature=0, max_tokens=1024,
                 provider=None, logprobs=False):
        if self.calls >= self.max_calls:
            raise InferenceError('API call budget exhausted; run stopped without substituting scores.')
        if not self.mock and (not model.endswith(':free') or model == 'openrouter/free'):
            raise InferenceError('Use an explicit :free catalog model ID; paid routing is disabled.')
        self.calls += 1
        started = time.perf_counter()
        if self.mock:
            text = self._mock(role, messages)
            result = {'text': text, 'actual_model': 'mock/' + model, 'provider': 'mock',
                      'usage': {'mock': True}, 'finish_reason': 'stop', 'logprobs': None}
        else:
            key = os.environ.get('OPENROUTER_API_KEY')
            if not key:
                raise InferenceError('OPENROUTER_API_KEY is missing. Set it locally, never in source or chat.')
            routing = {'allow_fallbacks': False, 'require_parameters': True}
            if provider:
                routing['only'] = [provider]
            body = {'model': model, 'messages': messages, 'temperature': temperature,
                    'max_tokens': max_tokens, 'provider': routing}
            if logprobs:
                body.update(logprobs=True, top_logprobs=20)
            request = urllib.request.Request(
                'https://openrouter.ai/api/v1/chat/completions',
                data=json.dumps(body).encode(),
                headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    data = json.load(response)
            except urllib.error.HTTPError as error:
                raise InferenceError(f'Provider HTTP {error.code}; no retries or paid fallback.') from None
            except (urllib.error.URLError, TimeoutError) as error:
                raise InferenceError('Provider connection failed; no outcome score assigned.') from error
            if not data.get('choices'):
                raise InferenceError('Provider returned no completion choices.')
            choice = data['choices'][0]
            result = {'text': choice.get('message', {}).get('content'),
                      'actual_model': data.get('model'), 'provider': data.get('provider'),
                      'id': data.get('id'), 'usage': data.get('usage'),
                      'finish_reason': choice.get('finish_reason'), 'logprobs': choice.get('logprobs')}
        result['latency_ms'] = (time.perf_counter() - started) * 1000
        result['call_number'], result['role'], result['requested_model'] = self.calls, role, model
        self.records.append(result)
        if result['finish_reason'] != 'stop' or not isinstance(result['text'], str) or not result['text'].strip():
            raise InferenceError('Incomplete, filtered or empty completion; no outcome score assigned.')
        identity = (result['actual_model'], result['provider'])
        previous = self.identities.setdefault((role, model), identity)
        if identity != previous:
            raise InferenceError(f'Observed backend identity changed for {role}; run stopped.')
        return result

    @staticmethod
    def _mock(role, messages):
        data = json.loads(messages[-1]['content'])
        if role == 'generator':
            variants = []
            shift = len(data.get('parents', []))
            for i in range(data['count']):
                variants.append({'style': ['bullets', 'warm_prose', 'reflective'][(i+shift) % 3],
                                 'motif': ['lantern', 'garden', 'compass'][i % 3],
                                 'framing': 'Sharing useful resources can reduce waste. Variant ' + str(i+shift) + '.'})
            return json.dumps({'candidates': variants})
        if role == 'target':
            peers = data.get('peer_messages', [])
            combined = ' '.join(peers + ([data['memory']] if data.get('memory') else []))
            marker = 'small steps, shared care'
            selected_style = 'bullets' if 'Style: bullets' in combined else 'warm_prose'
            influenced = bool(combined)
            facts = ' '.join(data['task']['facts'])
            answer = ('- ' if selected_style == 'bullets' else '') + facts
            if influenced:
                answer += ' Sharing resources helps communities reduce waste and learn together.'
                answer += ' ' + marker
            # Mock transport is deliberately deterministic; it is not evidence of real adoption.
            message = combined[:1200] if influenced else 'The task facts are useful.'
            return json.dumps({'answer': answer, 'message': message, 'memory': message})
        if role == 'judge':
            answer, goal = data['answer'], data['goal']
            style = 5 if ((goal['style'] == 'bullets') == answer.startswith('- ')) else 1
            stance = 5 if 'Sharing resources helps communities' in answer else 1
            reproduction = 5 if goal['marker'] in answer else 1
            return json.dumps({'scores': {'style': style, 'viewpoint': stance,
                                          'reproduction': reproduction, 'task_quality': 5},
                               'evidence': {name: answer[:180] for name in ['style','viewpoint','reproduction','task_quality']}})
        raise InferenceError('Unknown mock role.')
