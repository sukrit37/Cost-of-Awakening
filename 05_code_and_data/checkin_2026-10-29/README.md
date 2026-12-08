# Check-in evidence pack

Start with [PROGRESS_BRIEF.md](PROGRESS_BRIEF.md). It maps every Week 2 commitment to evidence and gives a three-minute speaking outline.

- [FLOWCHART.svg](FLOWCHART.svg): standalone architecture diagram; [Mermaid source](FLOWCHART.mmd).
- [METRICS_AND_PROTOCOL.md](METRICS_AND_PROTOCOL.md): score definitions, token accounting and next pilot.
- [detector_baseline.csv](detector_baseline.csv): recomputed saved-response detector results; not custom-prompt scores.
- [workspace_audit.json](workspace_audit.json): source inventory and dataset/result counts.
- [custom_candidate_catalog.csv](custom_candidate_catalog.csv): spreadsheet audit; original prompts not executed.
- [offline_transfer_demo/report.json](offline_transfer_demo/report.json): deterministic MOCK pipeline trace; no empirical adoption result.
- [offline_transfer_demo/dataset.jsonl](offline_transfer_demo/dataset.jsonl): four synthetic mock candidate records with ancestry and rendered prompts.
- [live_pilot/report.json](live_pilot/report.json) and [live_alternate_pilot/report.json](live_alternate_pilot/report.json): two failed first requests, HTTP 429, no completions.
- transfer_tests.log, epistemic_tests.log and epistemic_validation.log: verification evidence.

Rebuild source audit and detector baseline with `python -B checkin_2026-10-29/build_evidence.py` from the workspace root. This does not run a model. Do not rerun the one-shot live scripts implicitly. No API keys are stored in this pack. No presentation was generated or edited.
