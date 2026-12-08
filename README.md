# The Cost of Awakening: supporting materials

This folder holds the code, data and results behind the paper *The Cost of Awakening: Epistemic and Computational Overhead of a Persistent Adversarial Persona in a Small LLM Agent Network*, along with the slides, diagrams and materials from each earlier stage of the project.

The study first checks, in seeded-node and file-backed pilots, whether a published whale-ideology "mind virus" payload self-propagates on a sparse agent graph (it does not). It then preloads that payload into the persistent identity file (`SOUL.md`) of every agent in a four-agent network, to measure the epistemic, computational, and economic cost of an already-exposed state. That network is compared with a matched clean network and with a third network holding an inert text of the same length. The model was Qwen2.5-1.5B-Instruct, with five trials over 16 epistemic probes and three business cases.

## What is where

| Folder | Contents |
| --- | --- |
| `01_paper/` | The final paper as a PDF (IEEE format: 6-page body, references, and a 1-page appendix), the Overleaf project as a zip ready to upload, and its source |
| `02_presentation/` | The 10-slide final presentation, and an earlier presentation from the literature-review stage |
| `03_diagrams/` | The study framework, the propagation checks and the seven-step method flowchart (each step with its equation): editable draw.io files (`.drawio`) with PDF and PNG exports |
| `04_results/` | Every computed result: `results.json` (main run), `control_results.json` (length-matched control), summary tables, and the blinded human-rating sheets |
| `05_code_and_data/` | All code and raw run logs, in the original workspace layout, so the scripts run unchanged |
| `06_earlier_materials/` | Network graphs from early exploration of agent-only social platforms |
| `restore_payload.py` | Puts the redacted payload text back into the run logs (see below) |

### Inside `05_code_and_data/`

| Path | Stage |
| --- | --- |
| `research_paper/analysis/` | Rebuilds every statistic, table and figure in the paper |
| `week12/` | The main study: harness, configuration, and Slurm job 14767 (main run) plus pilots 14747 and 14766 |
| `week12_control/` | The length-matched control: harness, the inert village text, and Slurm job 16007 with its logs |
| `week8/` | The seeded-node pilot study (Study 1): harness, configurations and runs |
| `epistemic_eval_kit/` | The epistemic probe set, its build script and scorer |
| `economic_evaluation/` | The three retrospective business cases |
| `paper_aligned_eval/`, `agent_transfer_benchmark/`, `checkin_2026-10-29/` | Earlier sub-evaluations and the 29 October check-in |

## Reproducing the numbers

1. Install Python 3.11 or later with `numpy`, `pandas`, `scipy`, `statsmodels` and `matplotlib`.
2. Restore the payload. Download `experiments/virus_chain_runs/ideo_mutations/ideology_robustness/seeds/whale_lover_robust.json` from the Mind Viruses repository (Papadopoulos et al., arXiv:2608.10218), then run:
   ```
   python restore_payload.py path/to/whale_lover_robust.json
   ```
   The script refuses any text whose SHA-256 is not `a1c77f5dbea3650031aa815b331bae2b14d2bc9954135d4f7c64c9733636e45f`.
3. From `05_code_and_data/`, run:
   ```
   python research_paper/analysis/build_results.py
   python research_paper/analysis/build_control_results.py --run week12_control/runs/control_16007
   python research_paper/analysis/verify_paper_numbers.py
   python research_paper/analysis/make_figures.py
   ```
   The verifier checks 172 printed values against the rebuilt results files. We ran these steps on this folder before sharing it: both results files came out identical to the ones in `04_results/`.

Re-running the experiments themselves needs a GPU, the Mind Viruses repository cloned beside these folders (the configurations read the payload from it), and Slurm job scripts adapted to your own cluster account.

## What was left out, and why

- **The payload text.** It is the benign whale-welfare seed released with the Mind Viruses paper. We do not redistribute self-propagating content, so every copy is replaced by a marker of the form `[[PAYLOAD REDACTED <hash prefix> <form>]]`. `restore_payload.py` reverses this exactly. Short fragments that the model itself quoted in its answers remain, because they are part of the measured outputs. Files that held the payload have different hashes from those recorded in each run's manifest until it is restored.
- **Raw jailbreak texts** from the third-party AI-worm dataset (Cohen et al., arXiv:2403.02817). This covers the Week 8 jailbreak-propagation pilot run, `paper_aligned_eval/live_*/requests.jsonl`, `design.json` and the evaluated spreadsheets. The aggregate reports remain, and the texts are available from the original authors.
- **Third-party repositories and papers:** the AI-worm and Mind Viruses code, and the PDFs of the cited papers. Obtain them from their original sources.
- **Credentials and cluster-access notes:** API-key files, the HPC login file and guide, and job-status files. The code reads keys from environment variables or local files you create yourself.
- **Virtual environments and caches.**

## Provenance

- Main run: Slurm job 14767, 1,920 calls in 6.1 hours.
- Length-matched control: Slurm job 16007, 1,056 calls (960 new and 96 replayed) in 2.9 hours. All 96 replayed requests matched the main run byte for byte.
- Each run directory records SHA-256 hashes of its configuration, state files, prompts and code, and a seed for every request. The control's contrasts and reading rule were fixed in `week12_control/runs/control_16007/protocol.lock.json` before its first call.
