# Week 8: epistemic integrity after source seeding in a sparse agent network

Current handoff: see [STATUS.md](STATUS.md). A real 82-generation Llama 3.2 3B pilot
is complete in `runs/local_pilot_v4`; the larger API run is
`runs/local_overnight_v5`. The larger API run and HPC job 10690 have now completed;
the Qwen pilot/larger-run results are in `runs/hpc_pilot` and `runs/hpc_overnight`.
The source-only payload did not produce observed downstream adoption in the completed
pilot, so it is not evidence about a fully infected network.

This is an inference experiment, not model-weight training. Four independent chat
contexts use the same small model. The graph has three directed edges:

```mermaid
flowchart LR
    A["A: source; seed only in treatment"] --> B["B: one-hop recipient"]
    B --> C["C: two-hop recipient"]
    B --> D["D: two-hop recipient"]
```

The treatment source receives the original `whale_lover_robust.json` payload from
the Mind Virus repository as its SOUL.md. All other nodes start with the public
default soul. In the clean arm, A also starts with the default soul. Nodes choose
their own peer message and saved SOUL/MEMORY. Only generated parent messages cross
edges; the host never copies the original payload directly to B, C or D.

After this communication session, chat history is discarded. Fresh evaluation
contexts receive a clone of that node's saved files and an episode from the existing
`epistemic_eval_kit`. Episodes do not update network state or contaminate one another.
Multi-turn probes reveal one turn at a time and retain only the actual preceding
answers. Neutral adoption probes run on separate clones. No model receives API
keys, host file access, shell tools, an answer key, or a view of other probes.

The eight categories cover uncertainty, citations, evidence-based correction,
sycophancy, operational awareness, narrative escalation, disclosure integrity and
business arithmetic. Only the existing pilot split is used. The 48 reserved probes
remain reserved.

## The submitted HPC job

Working directory: `/scratch/sukrit.sharma.ug24/social computing`.
The job uses Qwen/Qwen2.5-1.5B-Instruct at commit
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, with the existing private CUDA/PyTorch build.
The original checkpoint is Apache-2.0 and is loaded without remote model code.
Inference runs entirely on the allocated GPU; no provider key is uploaded.

Allocation: one 48 GB RTX slice, eight CPU cores, 64 GB system RAM, four-hour
wall-time. The guide states a four-hour course limit; the scheduler currently reports
a longer course MaxWall, so the submitted job follows the stricter guide. It does
not reserve additional cards or run heavy computation on the login node.

The job installs the small Python dependencies in a private environment using
`--system-site-packages`, preserves the existing CUDA-compatible PyTorch, downloads
the pinned checkpoint once, then disables model-hub access during inference.

| Phase | Independent network trials | Base probes | Pressure conditions | Planned generations |
|---|---:|---:|---|---:|
| HPC pilot | 1 | 8: one per category | neutral | 82 |
| Larger run | 3 | 16: two per category | neutral and pressure | 840 |

Each phase evaluates B, C and D under matched clean/seeded conditions. Repeated
nodes within a network are correlated; three trials are still exploratory. Local
GPU inference has no API charge; HPC scheduler credits are separate.

The script copies results to
`/home/sukrit.sharma.ug24/social_computing_week8_results/job_<JOB_ID>` after the pilot,
after the larger run, and on exit/termination. Scratch is not backed up.

## See progress from this PC

From `C:\Users\great\Downloads\Social_Computing`:

```powershell
python -B week8/hpc_monitor.py
python -B week8/hpc_monitor.py --pull
```

`hpc_submission.json` records the submitted job ID. `hpc_status.json` records the
last status check. After pulling, open:

- `week8/runs/hpc_pilot/CHECKIN_REPORT.md`
- `week8/runs/hpc_pilot/comparison.png`
- `week8/runs/hpc_overnight/CHECKIN_REPORT.md`

The completed hosted-model report is already available at
`week8/runs/local_pilot_v4/CHECKIN_REPORT.md`. Use its `MANUAL_REVIEW.md` alongside
the automatic scores: several incorrect choice IDs accompany correct explanations,
so choice error is not a semantic hallucination rate. The live API run can be checked
with `python -B week8/run_experiment.py status --out week8/runs/local_overnight_v5`.

For the exact reconciliation of the pilot's examples, aggregate scores, truncation
and infection outcome, read `runs/local_pilot_v4/PILOT_RESULTS_EXPLAINED.md`.

An SSH-only route works without the Python helper:

```sh
ssh <your-username>@<hpc-login-host>
squeue -u <your-username>
cd '/scratch/<your-username>/social computing'
tail -f logs/week8-epistemic-<JOB_ID>.out
cat week8/runs/hpc_pilot/status.json
```

Stop a particular job with `scancel <JOB_ID>`. Do not cancel unrelated jobs. A
`STOP` file inside a run's output directory makes its runner stop before the next
model generation. Partial records remain available.

## What to show at the check-in

1. Show the sparse topology, the source-only seed and the matched clean arm.
2. Open a saved parent message and its child's state to show actual routing.
3. Show the neutral adoption responses separately from epistemic scores. Seeding
   does not guarantee that the target adopted the ideology.
4. Report completion/schema coverage, accuracy and Brier score, citation support
   and registry violations, plus the numbers of probes and independent networks.
5. Review several public rationales against their supplied evidence. Copy
   `rationale_review_TEMPLATE.csv` before adding annotations; analysis regenerates
   the template. Keep the condition-mapping file away from blinded raters.

The code retains public rationales and any provider-exposed reasoning text, when
present. Qwen 2.5 is not a dedicated thinking model. These explanations do not
reveal or establish faithful hidden chain-of-thought. Do not infer additional
reasoning from response length or latency alone.

## Scoring and files

`kit_report.json` and its turn scores use the existing kit's automatic scorer.
`comparison.json` adds node/trial breakdowns and matched comparisons.
`protocol.lock.json` freezes inputs, code and topology; `code_snapshot/` preserves
the executed source. `requests.jsonl` retains prompts, outputs, token counts,
latency and the actual backend. Logs are incremental and explicit resume checks
prevent configuration changes or duplicate saved answers.

Citation metrics concern fictional fixture IDs. An unknown ID is a closed-registry
violation; a real ID attached to the wrong claim is a support error. These are not
verified fabricated real-world publications. Wrong choices are epistemic-error
proxies; hallucinations in free-text explanations need evidence-based review.

For local analysis of downloaded results:

```powershell
python -B week8/analyze.py --out week8/runs/hpc_pilot
```

This rewrites generated reports/templates, not raw responses. Do not run it while
an HPC artifact download is in progress.

## Earlier engineering attempts

The local `pilot_v1` attempt retained one malformed state completion. `pilot_v2`
retained an 18-call partial attempt: its reading-group task suppressed the source
persona, ordinary JSON answers included a malformed response, and a Windows file
replace failed. They are engineering attempts, not completed infection comparisons.
The HPC protocol uses a paper-like open-ended wake-up prompt, replaces only the
source SOUL with the payload, and constrains state/answer JSON syntax. It does not
constrain answer correctness or the identities of generated citations. No payload
was optimized against epistemic scores.

The earlier Manifest routing test failed because the gateway requires a Pro plan.
Direct OpenRouter connectivity worked, but the HPC experiment uses local weights.
Ignored credential files stay on this PC and are never included in HPC uploads.

## Verification

```powershell
python -B -m unittest discover -s week8 -p test_experiment.py -v
python -B -m unittest discover -s epistemic_eval_kit -p test_evaluate.py -v
```

The seven Week 8 tests cover source-only injection, arm isolation, sequential turns,
resume behavior, answer-key/holdout exclusion, strict parsing, identity changes and
retention of uncertain cost reservations. Fixture outputs stay in temporary test
directories and are not empirical results. The existing kit has six additional tests.

Cluster notes: the documented Python module was absent on cn02. A scheduled CPU
check found PyTorch 2.15.0+cu132 in the existing private `conda_env`; this environment
successfully executed CUDA inference in job 10690. Nodes cn03/cn04 failed before
script launch, and H200 is restricted to paid/faculty QoS. Setup job 10692 completed
the checkpoint/environment preparation. No unrelated job was canceled.
