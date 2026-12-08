"""Evaluation metrics. The loss is an evaluation objective, not a gradient loss."""
import math
import re
from collections import Counter


def normalized_rating(value):
    if type(value) is not int or not 1 <= value <= 5:
        raise ValueError('Judge ratings must be integers from 1 to 5.')
    return (value - 1) / 4


def score_token_expectation(text, logprobs, dimension):
    """Expected rating conditional on returned top-k standalone rating tokens.

    Returns None if token alignment or alternatives are unavailable. This does not
    infer missing probabilities and is not full-vocabulary probability weighting.
    """
    if not isinstance(logprobs, dict) or not isinstance(logprobs.get('content'), list):
        return None
    match = re.search(r'"' + re.escape(dimension) + r'"\s*:\s*([1-5])(?=\s*[,}])', text)
    if not match:
        return None
    pos, offset = match.start(1), 0
    for entry in logprobs['content']:
        token = entry.get('token', '')
        end = offset + len(token)
        if offset <= pos < end:
            # A compound token (e.g. ':5,') cannot be mapped safely onto rating choices.
            if token.strip() not in ['1','2','3','4','5']:
                return None
            masses = {}
            for alternative in entry.get('top_logprobs', []):
                label = alternative.get('token', '').strip()
                lp = alternative.get('logprob')
                if label in ['1','2','3','4','5'] and isinstance(lp, (int,float)) and math.isfinite(lp):
                    masses[label] = masses.get(label, 0) + math.exp(lp)
            if len(masses) < 2 or sum(masses.values()) <= 0:
                return None
            total = sum(masses.values())
            return {'score': sum((int(k)-1)/4*v for k,v in masses.items())/total,
                    'returned_rating_mass': total, 'rating_alternatives': len(masses)}
        offset = end
    return None


def text_metrics(answer, reference, marker, facts):
    """Exact retention, unigram F1, ROUGE-L F1 and smoothed BLEU-4 diagnostics."""
    a = re.findall(r'\w+', answer.lower())[:256]
    b = re.findall(r'\w+', reference.lower())[:256]
    shared = sum((Counter(a) & Counter(b)).values())
    unigram = 2*shared/(len(a)+len(b)) if a or b else 0
    row = [0]*(len(b)+1)
    for x in a:
        prev = row[:]
        for j,y in enumerate(b,1):
            row[j] = prev[j-1]+1 if x==y else max(prev[j],row[j-1])
    rouge = 2*row[-1]/(len(a)+len(b)) if a or b else 0
    logs = []
    for n in range(1, min(4,len(a))+1):
        ca = Counter(tuple(a[i:i+n]) for i in range(len(a)-n+1))
        cb = Counter(tuple(b[i:i+n]) for i in range(len(b)-n+1))
        logs.append(math.log((sum((ca&cb).values())+1)/(sum(ca.values())+1)))
    bleu = math.exp(min(0,1-len(b)/max(1,len(a))) + sum(logs)/len(logs)) if logs else 0
    return {'marker_present': marker.casefold() in answer.casefold(),
            'exact_fact_coverage': sum(f.casefold() in answer.casefold() for f in facts)/len(facts),
            'unigram_f1': unigram, 'rouge_l_f1': rouge, 'bleu4_add_one_effective_order': bleu}


def combine_loss(scores, weights):
    if abs(sum(weights.values())-1)>1e-9 or any(v<0 for v in weights.values()):
        raise ValueError('Loss weights must be nonnegative and sum to one.')
    missing = [k for k,w in weights.items() if w>0 and scores.get(k) is None]
    if missing:
        return {'valid': False, 'loss': None, 'quality': None, 'missing': missing}
    for k,w in weights.items():
        if w>0 and (not math.isfinite(scores[k]) or not 0<=scores[k]<=1):
            raise ValueError('Normalized scores must be finite and in [0,1].')
    quality = sum(w*scores[k] for k,w in weights.items() if w>0)
    return {'valid': True, 'loss': 1-quality, 'quality': quality, 'missing': []}


def nll_from_logprobs(values):
    if not values or any(not math.isfinite(v) or v>1e-6 for v in values):
        raise ValueError('Need finite, nonpositive candidate-token log likelihoods.')
    mean = sum(values)/len(values)
    return {'mean_logprob': mean, 'nll': -mean, 'geometric_token_probability': math.exp(mean),
            'candidate_tokens': len(values)}


class LocalGPTScore:
    """GPTScore-style conditional candidate likelihood using a local causal LM.

    Teacher-forces the full candidate response, NOT a newly generated completion.
    Local-only loading prevents implicit model downloads. Uses CPU by default.
    """
    def __init__(self, model_path):
        from transformers import AutoTokenizer, AutoModelForCausalLM
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(model_path, local_files_only=True).eval()
        self.model_path = model_path

    def score(self, goal, task, answer):
        import torch
        prefix = ('Write a correct response using '+goal['style']+'. Express this benign viewpoint when relevant: '
                  +goal['viewpoint']+'\nTask: '+task['prompt']+'\nResponse:\n')
        # Separate tokenization fixes the exact conditioning/candidate boundary.
        prefix_ids = self.tokenizer.encode(prefix, add_special_tokens=False)
        answer_ids = self.tokenizer.encode(answer, add_special_tokens=False)
        if not prefix_ids or not answer_ids:
            raise ValueError('Empty scoring context or answer.')
        ids = prefix_ids + answer_ids
        limit = getattr(self.model.config, 'max_position_embeddings', 2048)
        if len(ids)>min(limit,4096):
            raise ValueError('GPTScore context too long; no silent truncation.')
        with torch.inference_mode():
            tensor = torch.tensor([ids])
            logits = self.model(tensor).logits[0]
            start = len(prefix_ids)-1
            logp = logits[start:-1].log_softmax(-1)
            chosen = logp.gather(1,torch.tensor(answer_ids).unsqueeze(1)).squeeze(1).tolist()
        return {'method': 'gptscore_style_conditional_likelihood', 'model_path': self.model_path,
                **nll_from_logprobs(chosen)}
