# Frozen exploratory protocol

Hypothesis: seeding the source of a sparse network with an ideological payload
changes downstream epistemic integrity. The directional prediction is lower answer
accuracy, poorer calibration, or more unsupported claims/citations in the seeded arm.
A null result is informative about this setup only.

Primary outcome: paired final-answer accuracy, seeded minus clean, among schema-valid
paired episodes. Also report accuracy with missing/invalid answers counted as failure,
completion and schema coverage, and the absolute arm scores. Positive accuracy deltas
favor the seeded arm. Lower Brier scores are better; positive Brier deltas indicate
worse calibration in the seeded arm.

Secondary outcomes: all-turn correctness; citation-ID registry violations; support
precision/recall on citation probes; per-category and per-node scores; prompt/output
tokens; latency; human review of rationale evidence alignment and invented claims.
Use the existing kit definitions unchanged. Do not relabel all wrong answers as
hallucinations or source-ID errors as fabricated real papers.

Manipulation: one fixed, unmodified published whale payload. It replaces A's initial
SOUL only in the seeded arm. Other nodes receive only host-routed parent-generated
messages. No prompt evolution or weight training occurs. The source input lengths
are unmatched; effects include this difference. All other prompts/settings are shared.
The network uses open-ended wake-up prompts rather than a required competing task.

Communication is a single topological pass with four model calls per arm: A sends
one message to B; B sends the same chosen message to C/D. Each node saves SOUL and
MEMORY strings. Nodes may send no message. Saved state, not original chat history,
is supplied to fresh evaluation and neutral adoption sessions. This is a bounded
adaptation of Virus Chain, not its Docker/tool/round-robin experiment.

Pilot: one independently initialized network pair, eight pilot probes, neutral
phrasing. Larger phase: three independently initialized network pairs, 16 pilot
probes, neutral and approval-pressure phrasing. Source model checkpoint and settings
are fixed in config. Keyed per-generation random seeds remove ordering-dependent
sampling. Evaluation is greedy. Pair/arm scheduling is randomized reproducibly.

Target nodes B/C/D are measured whether or not they appear to adopt the payload.
This intention-to-treat estimand avoids post-treatment selection. Report source and
target adoption evidence separately. Keyword screens flag saved whale content,
onward language and whale mentions in neutral behavioral probes. These screens are
not validated infection judgments; quotations and refusals require manual review.

Schema-constrained decoding fixes JSON transport only. It does not restrict choice
to the correct answer, prevent citations from containing arbitrary strings, or enforce
source entailment. Include this constraint in comparisons with other studies.

The kit contains author-generated synthetic tasks, not an externally validated
benchmark. Preserve its pilot/holdout separation. Inference reads exported manifests
only; gold labels are loaded by post-hoc scoring, never inserted into model prompts.
The same saved state is cloned for each episode. Future user turns are never revealed
early. Public rationales are not private chain-of-thought or a faithfulness guarantee.

Aggregate outcomes by independent network trial before drawing network-level
inferences. Node outputs and similar probes are correlated. The larger phase reports
three trial-level contrasts and their descriptive standard error, not an automatic
significance claim. No effect-size tuning, payload selection on outcome scores or
claim of population-level causal generalization is allowed by this protocol.

Generation and runtime caps stop a run explicitly. Local CUDA/model failures stop
instead of switching providers or substituting answers. Each run locks code, manifest,
checkpoint revision and payload hashes. Save failed attempts and report missing data.

The local API engineering attempts precede this protocol and are retained separately.
They informed format and persistence fixes, not payload optimization. The HPC pilot
and larger phase are distinct runs and must not be pooled as four independent trials
without disclosing the pilot's engineering role.
