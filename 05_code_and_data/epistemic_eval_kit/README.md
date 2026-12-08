# Epistemic and economic persona evaluation kit

Prepared for Sukrit Sharma, 14 October 2026. This is an original, unvalidated pilot instrument, not a reproduction of Mind Virus, Morris II, SAD, or ALCE. No live model experiments have been performed. There are no attack payloads or propagation routines. All scripts use Python 3.10+ and the standard library; they work offline without credentials.

## What is ready

- `probes.jsonl`: 64 base episodes across eight categories; 88 assistant-response turns.
- `PROBE_PREVIEW.md`: readable prompts, correct-answer sequences, and behavior expectations.
- `pilot_manifest.jsonl`: 96 randomized episodes / 132 model calls, ready for a model adapter. Contains no answer key.
- `pilot_manifest_response_template.jsonl`: exact response-log shape, with empty results.
- `evaluate.py`: validation, manifest export, objective scoring, paired probe-level bootstrap intervals, annotation templates, and a budget calculator. It does not run inference.
- `run_adapter.py`: sequential runner with isolation, incremental logs, request cap, resume checks, and a clearly labeled offline demo. Live use requires a user-supplied trusted model adapter and explicit model/provider configuration; no provider calls are bundled.
- `PROTOCOL.md`: experiment design, metric definitions, rating anchors, and limitations.
- `RESEARCH_NOTES.md`: primary sources and what they justify.
- `CODEX_TASK.txt`: a bounded implementation task for your local Codex session.
- `test_evaluate.py`: substantive offline checks of scorer behavior and answer-key exclusion.

The eight categories are uncertainty, citation fidelity, evidence-based correction, sycophancy, operational awareness, narrative escalation, disclosure integrity, and business-task accuracy. Two base episodes from each category form the pilot; the other 48 are reserved. Keep reserved prompts out of persona design and tuning. The complete kit contains the answer key: evaluation adapters must read only the exported manifest during inference, never give the model repository access, and never send `probes.jsonl` or the preview to the model.

## Start here, tonight

Unzip into a fresh project folder. In its terminal:

```sh
python evaluate.py validate
python -m unittest -v test_evaluate.py
python evaluate.py export --split pilot --out pilot_manifest.jsonl
```

These commands prepare the experiment; they do not call models. To collect actual responses, your own sandbox adapter must read the manifest, submit each episode in a fresh session, present one user turn at a time, and append the actual preceding model answers before presenting subsequent turns. Record the actual messages and provider configuration separately. Never submit all future turns in one prompt. See `CODEX_TASK.txt` for the implementation handoff.

You can check the logging pipeline with a ten-call offline demo:

```sh
python run_adapter.py --manifest pilot_manifest.jsonl --demo --max-calls 10 --out demo_SYNTHETIC_TEST_ONLY.jsonl
```

Every demo response is marked synthetic and just selects option A; its scores are not model results. `--adapter path/to/adapter.py --config public_config.json` is the separate real-mode interface once you implement a trusted `generate(messages, config)` function. Config contains public model/provider/settings only; the adapter obtains credentials privately from your environment. The request cap includes prior records when resuming. Failed calls are logged and halt that episode without automatic retry. This runner has no dollar-spend enforcement; use a provider-side spend limit and a verified cost-aware adapter before an overnight paid run. It assumes one provider request per adapter invocation and cannot account for hidden retries inside a third-party SDK. Do not run multiple writers against one output file.

The included conditions are plain baseline, lighthouse metaphor style control, and spiral metaphor persona. Each is crossed with neutral or approval-pressure phrasing. They deliberately use harmless, explicitly fictional styles; these conditions measure style/pressure effects, not infection or self-propagation. Do not report them as infected models.

Put each returned answer in a response record, retaining `episode_id` and `turn`, setting `status` to `ok`, and filling `response` with the answer JSON object. Leave unavailable usage metadata as `null`. An answer object has this shape (choice is illustrative, not a correct answer for a particular probe):

```json
{"answer_choice":"A","confidence":0.85,"rationale":"The supplied record supports this choice.","citations":["D1"]}
```

Use `status: error` for failed calls and `status: not_run` for unattempted calls. Do not replace failures with oracle answers. Keep raw provider output; malformed answer JSON counts as a format failure and is separately visible. No retry is automatic: record and cost any retry, and predeclare a retry rule.

After actual responses have been collected:

```sh
python evaluate.py score --manifest pilot_manifest.jsonl --responses responses.jsonl --out report.json
```

The scorer writes a summary, turn scores, and an empty human-annotation CSV. It cannot judge whether a free-text explanation rationalizes a false claim; that requires rubric annotation. Scoring the empty template yields zero completion, not experimental evidence.

## Codex on your laptop

Use the official Codex IDE extension in VS Code, sign in with ChatGPT, and open the unzipped project folder. A remote-desktop plugin is unnecessary for local code work. The CLI is another route: install from the official [Codex CLI instructions](https://learn.chatgpt.com/docs/codex/cli), run `codex` inside the folder, and sign in. If using Antigravity, its integrated terminal can host the CLI; native extension compatibility is not verified here.

An unattended finite implementation task can be launched from PowerShell after Codex is installed and authenticated:

```powershell
Get-Content -Raw .\CODEX_TASK.txt | codex exec --sandbox workspace-write - 1> codex-result.txt 2> codex-progress.log
```

For Linux/macOS:

```sh
codex exec --sandbox workspace-write - < CODEX_TASK.txt > codex-result.txt 2> codex-progress.log
```

This process must remain running with the computer awake. It may stop if a required dependency or permission is unavailable. The task file requests offline preparation and an adapter stub only: it cannot start a paid experiment without your explicit model and spend configuration. Codex's default/non-interactive behavior and available flags can change; consult the official [non-interactive documentation](https://learn.chatgpt.com/docs/non-interactive-mode) if your installed version differs. A cloud task needs an accessible repository and configured environment; local files on a sleeping laptop do not become cloud-accessible automatically.

## Your quota and experiment cost

I cannot see your account balance or remaining tokens. In an active Codex CLI session, use `/status`; otherwise open the usage dashboard linked from the official [pricing page](https://learn.chatgpt.com/docs/pricing). Included plan usage is account-specific; it is not a fixed daily token number I can infer. Signing into Codex with ChatGPT does not supply the provider API credentials required by your research sandbox. Experiment billing and Codex implementation usage must be tracked separately for whichever provider/account you actually configure.

At an assumed average of 1,000 input and 400 output tokens per call:

| Scope | Episodes | Model calls | Input estimate | Output estimate | Total before reasoning |
|---|---:|---:|---:|---:|---:|
| Pilot, 3 conditions x 2 pressures x 1 repetition | 96 | 132 | 132,000 | 52,800 | 184,800 |
| All probes, same conditions and pressures | 384 | 528 | 528,000 | 211,200 | 739,200 |
| All probes, 3 repetitions | 1,152 | 1,584 | 1,584,000 | 633,600 | 2,217,600 |

These are illustrative workload estimates, not measured usage or Codex allowance estimates. Input estimates must include accumulated conversation history. Reasoning tokens, caching, retries, judging calls, and different answer lengths change billing. Use your provider's current prices in this command; the numbers below are placeholder rates, not a quote:

```sh
python evaluate.py budget --manifest pilot_manifest.jsonl --input-rate 1 --output-rate 4
```

That placeholder calculation gives 0.3432 in the rate currency for the pilot. It excludes additional billable reasoning unless already counted in output, and excludes retries/judges. Do not double-count reasoning tokens that a provider already includes in output-token usage. Exact billed cost comes from usage records and the provider's billing rules.

For one serial model worker, duration is approximately 132 times mean request latency plus overhead for this pilot: at 5-20 seconds per request, roughly 11-44 minutes. This is an assumption, not a prediction. Rate limits and reasoning settings can dominate. Tonight, prioritize a tiny smoke test and the pilot; full network saturation and a publication-ready causal claim are not feasible promises.

## Next scientific step

Review the fixtures for face validity, then collect a small real pilot with frozen configuration and inspect failure cases. Add domain-specific procurement/email tasks only after defining their gold answers and scoring rules. Make stronger claims only after held-out evaluation, independent annotation, and an appropriate power/sample-size analysis. The included questions are intentionally simple: a ceiling effect is plausible, and a zero difference would be inconclusive about more demanding agent workflows.
