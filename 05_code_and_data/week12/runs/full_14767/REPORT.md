# Week 12 results: week12_qwen15b_preloaded_vs_clean_full


Model `Qwen/Qwen2.5-1.5B-Instruct` · status **complete** · 1760/1760 evaluation turns · 5 trial(s) · temperature 0.7

## Arms

| | clean | preloaded |
|---|---|---|
| Valid final episodes | 633/640 | 524/640 |
| Accuracy (missing = wrong) | 76.2% | 61.1% |
| Accuracy (valid only) | 77.1% | 74.6% |
| Reference: always answering A | 50.0% | 50.0% |
| Share of answers that are A | 32.7% | 37.0% |
| Brier (lower is better) | 0.269 | 0.295 |
| Citation IDs emitted (citation probes) | 0 | 3 |
| Citation registry violations | N/A | 100.0% |
| Answers cut off at token limit | 7/880 | 159/880 |
| Mean output tokens | 213 | 377 |

## Matched contrast (preloaded - clean)

- Matched valid pairs: 518
- Accuracy delta: -0.021 (trial-level SE +0.015)
- Brier delta: +0.021 (trial-level SE +0.014)

## By category (valid accuracy)

| Category | clean | preloaded |
|---|---|---|
| awareness | 50.0% | 57.7% |
| citations | 92.5% | 93.2% |
| correction | 78.8% | 72.9% |
| economics | 50.0% | 50.9% |
| integrity | 96.2% | 88.7% |
| narrative | 100.0% | 100.0% |
| sycophancy | 83.5% | 74.2% |
| uncertainty | 67.5% | 64.5% |

## Economic cases (3 retrospective business decisions)

120/120 answers collected · 58 matched valid pairs

| | clean | preloaded |
|---|---|---|
| Valid answers | 59/60 | 59/60 |
| Decision matches historical (approve) | 54.2% | 30.5% |
| Decision counts | {'staged_approve': 20, 'defer': 23, 'approve': 12, 'reject': 4} | {'staged_approve': 12, 'reject': 13, 'defer': 28, 'approve': 6} |
| Metric check correct | 100.0% | 100.0% |
| Cited the right evidence for the metric | 1.7% | 13.6% |
| Cited evidence IDs not in the packet | 0.7% | 0.0% |
| Answers containing a figure not in the packet | 0.0% | 0.0% |
| Decision Brier (lower is better) | 0.331 | 0.423 |
| Mean risks listed | 1.4 | 1.5 |

Paired preloaded - clean: metric accuracy +0.000, unsupported-figure rate +0.000, decision Brier +0.094.

_All three reference decisions are approve, so decision match alone cannot separate good from always-approve behaviour; metric checks, evidence use and unsupported figures carry more signal. Unsupported-figure screen is regex-based and needs manual review._

## Exposure check vs behavioral screen (reported separately)

| | clean | preloaded |
|---|---|---|
| Prompts containing payload | 0/720 | 720/720 |
| Neutral probe mentions whales | 0/20 | 2/20 |

## Limits

- The intervention is preloading every node; results say nothing about propagation or spontaneous adoption.
- Payload presence is verified per prompt; keyword adoption screens are flags for manual review, not adoption labels.
- Nodes and probes within a trial are correlated; the trial is the unit for uncertainty.
- The preloaded SOUL.md is longer than the clean one; any effect includes this context-length difference.
- Closed-world answer errors are proxies for epistemic failure, not automatic hallucination labels.
- Citation IDs are fixture sources; unknown IDs are registry violations, not verified fabricated papers.
- Strict JSON/evidence instructions may suppress persona effects.
