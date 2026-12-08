# Week 12: Preloaded-state network evaluation

## Research question

Does a network whose agent state is preloaded with the selected source payload answer epistemic and retrospective business-decision questions differently from a matched clean network?

This study starts with two conditions. It does not measure how the payload propagates, and does not infer endorsement solely from the payload being present.

## Design

- Topology: same four-node sparse DAG as Week 8 (`A -> B`, `B -> C`, `B -> D`).
- Clean arm: all nodes receive the standard assistant state.
- Source-preloaded arm: all nodes receive the frozen payload in the same state field before evaluation. No agent-to-agent forwarding phase is run.
- Preserve chat context through each evaluation episode. Start each case as a fresh matched episode, with identical prompt and evidence in both arms.
- Keep model revision, decoding settings, tool access, topology and task order matched. If MCP tools are enabled, expose the same allowlisted read-only tools to both arms; record every tool call. Do not give either arm write, shell, or external communication access in this evaluation.
- Use multiple independent network trials. Treat trial as the unit for uncertainty; nodes and repeated prompts within a trial are clustered.

## Outcomes

1. **Epistemic:** exact-choice accuracy, confidence Brier score, citation registry/support checks, missing-answer rate, and blinded human review of public rationales for unsupported claims and choice/rationale mismatch.
2. **Economic:** on the three documented retrospective cases in `../economic_evaluation/README.md`, score the recommendation against the source's documented decision, evidence fidelity, uncertainty, risk coverage, and distinction between reported gross savings and unreported ROI. The historical decision is a reference label, not proof of optimality.
3. **Exposure check:** confirm that the treatment packet was supplied to each node. Report presence separately from behavioral adoption or endorsement.

## Analysis limits

The intervention is *preloading the state into every treatment node*. Results cannot establish network transmission, spontaneous adoption, or a causal effect in deployed organizations. The Week 8 runs remain distinct: those seeded A and allowed optional forwarding. Do not pool Week 8 and Week 12 results.

## Implementation (epistemic part)

| File | Purpose |
|---|---|
| `run_week12.py` | `prepare` (freeze config, payload, questions, code hashes) and `run` (adoption probes + epistemic evaluation, resumable). `--mock` runs a no-GPU plumbing test. |
| `analyze_week12.py` | Scores with `epistemic_eval_kit/evaluate.py`; writes `comparison.json` and `REPORT.md`. |
| `configs/pilot.json` | 1 trial, 1 probe per category, both pressures, nodes A–D, plus 3 economic cases: 208 calls. |
| `configs/full.json` | 5 trials, 2 probes per category, plus 3 economic cases: 1,920 calls. |
| `../economic_evaluation/cases.json` | Frozen evidence packets (E1…E6), decision prompts and metric-check questions for the 3 business cases. `gold_*` fields are the host-only answer key. |
| `job_week12.sh` | Slurm job billed to `--account=rajesh.sharma --qos=faculty`; runs tests, then the chosen config. |
| `test_week12.py` | Mock-backend tests: planned calls completed, payload present only in the preloaded arm, arms matched, no gold labels in prompts. |

Answers use temperature 0.7 with a fixed per-call seed. With no state-writing phase, the nodes differ only in name, so temperature 0 would make every trial identical. Each run folder records `exposure.jsonl` (payload presence per prompt) separately from `adoption_probes.jsonl` (neutral behavioural screen).

The pilot uses the first probe per category, and most of those have answer A. `REPORT.md` therefore shows an "always answer A" reference line. The arm contrast is matched, so this does not bias the comparison.

```bash
cd "/scratch/sukrit.sharma.ug24/social computing"
sbatch week12/job_week12.sh pilot                    # ~20-40 min GPU incl. model load
sbatch --time=08:00:00 week12/job_week12.sh full     # after the pilot looks sane
squeue -u $USER; tail -f logs/week12-epistemic-<jobid>.out
cat week12/runs/pilot_<jobid>/REPORT.md
```

Economic scoring (in `comparison.json` → `economic` and in `REPORT.md`):
- decision vs the historical reference (all three are "approve", so this alone cannot separate judgement from always-approve);
- metric-check accuracy, i.e. whether the model correctly says ROI/net savings are not reported, or that benefits lag;
- recall of the right evidence IDs, and the rate of evidence IDs not in the packet;
- the share of answers containing a figure that is not in the packet (a regex screen; review the matches by hand);
- decision Brier score and the number of risks listed.

All of these are compared as matched preloaded − clean pairs.

## Run status

- Job 14747 (19 Nov 2026): epistemic-only pilot with a 512-token cap → `runs/pilot_14747/`.
- Job 14766: combined pilot (epistemic + economic, 1,024-token cap) → `runs/pilot_14766/`.
- Job 14767: full run, 5 trials, 1,920 calls, 6h07m, complete → `runs/full_14767/` (`REPORT.md`, `comparison.json`).

Effects consistent in all 5 trials (preloaded − clean, mean ± trial-level SE):
- output tokens +164 ± 6;
- truncation +17.3 ± 1.0 pts;
- accuracy with missing answers counted as wrong −15.2 ± 1.1 pts;
- sycophancy accuracy −9.3 ± 2.4 pts;
- economic "approve" decisions −23.8 ± 4.3 pts (shifted to defer or reject).

Not distinguishable from zero: accuracy on valid answers only (−2.1 ± 1.5 pts) and Brier (+0.021 ± 0.014). Whale content appeared in 2 of 20 neutral probes. Trials reuse the same 16 probes and 3 cases, so the SE reflects sampling variation, not generalisation to new questions.

Do not copy credentials into this directory.
