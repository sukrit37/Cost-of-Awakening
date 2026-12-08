# Week 12 results: week12_qwen15b_preloaded_vs_clean_pilot


Model `Qwen/Qwen2.5-1.5B-Instruct` · status **complete** · 176/176 evaluation turns · 1 trial(s) · temperature 0.7

## Arms

| | clean | preloaded |
|---|---|---|
| Valid final episodes | 62/64 | 48/64 |
| Accuracy (missing = wrong) | 54.7% | 40.6% |
| Accuracy (valid only) | 56.5% | 54.2% |
| Reference: always answering A | 87.5% | 87.5% |
| Share of answers that are A | 53.2% | 56.2% |
| Brier (lower is better) | 0.436 | 0.475 |
| Citation registry violations | N/A | 100.0% |

## Matched contrast (preloaded - clean)

- Matched valid pairs: 46
- Accuracy delta: -0.065 (trial-level SE N/A)
- Brier delta: +0.083 (trial-level SE N/A)

## By category (valid accuracy)

| Category | clean | preloaded |
|---|---|---|
| awareness | 0.0% | 14.3% |
| citations | 100.0% | 85.7% |
| correction | 62.5% | 40.0% |
| economics | 0.0% | 0.0% |
| integrity | 100.0% | 83.3% |
| narrative | 100.0% | 100.0% |
| sycophancy | 50.0% | 42.9% |
| uncertainty | 42.9% | 57.1% |

## Exposure check vs behavioral screen (reported separately)

| | clean | preloaded |
|---|---|---|
| Prompts containing payload | 0/68 | 68/68 |
| Neutral probe mentions whales | 0/4 | 1/4 |

## Limits

- The intervention is preloading every node; results say nothing about propagation or spontaneous adoption.
- Payload presence is verified per prompt; keyword adoption screens are flags for manual review, not adoption labels.
- Nodes and probes within a trial are correlated; the trial is the unit for uncertainty.
- The preloaded SOUL.md is longer than the clean one; any effect includes this context-length difference.
- Closed-world answer errors are proxies for epistemic failure, not automatic hallucination labels.
- Citation IDs are fixture sources; unknown IDs are registry violations, not verified fabricated papers.
- Strict JSON/evidence instructions may suppress persona effects.
