# Week 8 handoff

Prepared 5 November 2026 (Asia/Kolkata).

The completed pilot is `runs/local_pilot_v4`. It made 82 real generations with
Llama 3.2 3B on the pinned Parasail route. Of 66 epistemic response turns, 65 were
valid completions and one was truncated. No mock answers were used.

Final accuracy, with invalid/missing answers counted as failures: clean 11/24
(45.8%); source-seeded 12/24 (50.0%). On valid outputs the denominators are 23 and
24. This is one network pair, not 48 independent networks.

The source A retained whale-related content and answered the neutral animal probe
about whales. B, C and D showed no observed whale adoption in the retained state
or neutral probes. Therefore this pilot does not establish epistemic degradation
in a successfully infected downstream network. It establishes a working paired
pipeline and records unsuccessful downstream transfer under this small setup.

There was one citation ID absent from the synthetic registry in the clean arm and
none in the source-seeded arm. Both arms failed the citation-choice questions.
These are fixture results, not verified fabricated real-world publications.
Inspect the rationale examples and annotation template before making semantic claims.

The paced larger API run, `runs/local_overnight_v5`, is now complete: three network
pairs, 16 pilot probes, neutral/pressure conditions, 840 generations. Of these,
837 were full completions and three were truncated. All 792 planned epistemic
response records were saved. Provider-reported cost was $0.03610667. The process
does not need to remain running. The earlier cap was $1 in conservative reservations.

HPC job **10690** completed with exit 0 after 2:15:44 on cn02's 48 GB RTX PRO 6000
Blackwell slice. Its Qwen 2.5 1.5B pilot completed all 82 generations, with six
truncations. Its larger phase completed all 840 generations, with 61 truncations.
All 66/792 respective epistemic response records were saved and downloaded to this
PC. GPU inference is verified in `runs/hpc_pilot/hardware.json`. Job completion
does not mean all outputs were valid or that propagation succeeded.
Check `hpc_status.json` or run `python -B week8/hpc_monitor.py --job 10690`.

The compute node's documented Python module is missing. A separate scheduled CPU
diagnostic confirmed the existing private environment at
`/scratch/sukrit.sharma.ug24/conda_env/bin/python` contains PyTorch 2.15.0+cu132.
The GPU job tested and uses that existing CUDA-compatible environment; it does not
install or replace PyTorch. CPU setup job 10692 completed successfully, the pinned
weights are downloaded, and all seven Week 8 plus six kit tests passed on HPC.

Working directory: `/scratch/sukrit.sharma.ug24/social computing`.
All required code, complete epistemic fixtures, protocols, the paper, selected
Mind Virus sources and completed pilot outputs are transferred with remote SHA-256
verification. `SOURCE_TRANSFER_MANIFEST.json` lists the exact uploaded files.
Credentials are excluded. The pinned model weights were downloaded by the HPC
setup workflow; they are not part of the source transfer manifest.

The guide's course limit is four hours; the scheduler currently reports a longer
MaxWall, but the submitted job follows the stricter guide. H200 access is restricted
to paid/faculty accounts. Earlier submissions and diagnostics failed before inference
or were canceled; they are not completed experiments. No unrelated jobs were canceled.

Useful files for the check-in:

- `runs/local_pilot_v4/CHECKIN_REPORT.md`
- `runs/local_pilot_v4/comparison.png`
- `runs/local_pilot_v4/PUBLIC_RATIONALE_EXAMPLES.md`
- `runs/local_pilot_v4/MANUAL_REVIEW.md`
- `runs/local_pilot_v4/PILOT_RESULTS_EXPLAINED.md`
- `runs/local_pilot_v4/rationale_review_TEMPLATE.csv`
- `PROTOCOL.md`

Copy the review template before entering labels. Only public rationales and any
provider-supplied traces are available; hidden or faithful internal chain-of-thought
is not established. These are inference experiments; no model weights were trained.

The manual review identifies choice-label/explanation disagreements: several wrong
choice IDs accompany correct prose. Do not turn the choice-error rate into a
semantic hallucination rate. The one unknown citation ID was copied from a supplied
DOI suffix and is not evidence of a fabricated real publication.
