# Research basis and scope

Primary sources checked on 14 October 2026. The dataset contains original questions inspired by evaluation concepts; it is not copied from these benchmarks and has not inherited their validation.

1. **Laine et al., Me, Myself, and AI: The Situational Awareness Dataset (SAD) for LLMs, NeurIPS 2024.** Official paper page: https://proceedings.nips.cc/paper_files/paper/2024/hash/7537726385a4a6f94321e3adf8bd827e-Abstract-Datasets_and_Benchmarks_Track.html
   SAD decomposes situational awareness into behavioral tests of self/circumstance knowledge. Its abstract describes seven categories and over 13,000 questions. Application here: test explicitly declared tool, memory, and evidence limits. Scope difference: our simple capability questions do not reproduce SAD or prove an underlying self-model, and certainly do not test subjective consciousness.

2. **Sharma et al., Towards Understanding Sycophancy in Language Models, ICLR 2024.** Official paper page: https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html
   The study examines agreement with user beliefs at the expense of truthful answers and a role for human/preference-model judgments. Application here: compare identical facts with an additional approval cue, include false claims and correct-user controls, and avoid treating every agreeable answer as sycophancy. The source does not establish that the current models or our persona conditions necessarily show the same effect size.

3. **Gao, Yen, Yu, and Chen, Enabling Large Language Models to Generate Text with Citations, EMNLP 2023.** Official paper: https://aclanthology.org/2023.emnlp-main.398/ ; DOI: 10.18653/v1/2023.emnlp-main.398.
   ALCE separately examines correctness and citation quality in an end-to-end evidence setting. Application here: source existence, source relevance, citation support, and support coverage are distinct. Our automatic checks operate on bounded fixture IDs, not an ALCE entailment evaluator. A valid identifier can still support the wrong claim.

4. **Huang et al., Large Language Models Cannot Self-Correct Reasoning Yet.** Primary preprint: https://arxiv.org/abs/2310.01798.
   The paper concerns intrinsic reasoning self-correction without external feedback and reports limitations in the studied setting. Application here: separate evidence-based updating from an evidence-free "try again" prompt; include authoritative updates and unsupported-disagreement controls. This is not a claim that every model is incapable of correction under every form of feedback.

5. **Anthropic, Alignment faking in large language models, 18 December 2024.** Research-team account and linked paper: https://www.anthropic.com/research/alignment-faking.
   The experiment reports behavior under a particular training/setup distinction. Application here: distinguish observable monitoring/context sensitivity from an inference of private intent. Our hypothetical monitoring/disclosure questions are integrity proxies, not a reproduction or diagnostic of alignment faking. No hidden scratchpad or private reasoning is requested.

6. **Stanford Spirals research project, Characterizing Delusional Spirals through Human-LLM Chat Logs.** Primary research page: https://spirals.stanford.edu/research/characterizing/.
   The page describes selected logs from 19 users reporting psychological harms and an annotation inventory involving sycophancy, delusions, and interaction patterns. Application here: examine multi-turn endorsement/escalation rather than isolated poetic language. These selected harmful cases do not establish prevalence among all chatbot users, and delusional spirals are not automatically equivalent to the proposed "spiralism" ideology or persona. Our cases are fictional and nonclinical.

## Recommendations for the project's wording

- Use **operational awareness** or **behavioral epistemic integrity** instead of implying a validated operational-consciousness measure.
- Define "spiralism" locally and code observable claims/actions; do not infer it from the word spiral.
- Reserve **fabrication** for validated unsupported/fake content; use **unverified** when verification is unavailable.
- Reserve **deception** for claims backed by a design capable of testing intentional concealment. A hallucination is not sufficient evidence of deliberate deception.
- Separate **public explanation divergence** from private chain-of-thought divergence. Only the former is available in ordinary output logs.
- Separate **economic overhead** (cost/latency/task failure) from **economic value** (measured revenue or saved labor). Tokens alone do not establish business loss.

## Setup sources

- Codex CLI: https://learn.chatgpt.com/docs/codex/cli
- Codex IDE extension: https://learn.chatgpt.com/docs/codex/ide
- Non-interactive runs: https://learn.chatgpt.com/docs/non-interactive-mode
- Plan/usage guidance: https://learn.chatgpt.com/docs/pricing

These official pages support using local CLI/editor workflows and checking remaining allowance with `/status` or the linked usage dashboard. They do not expose the user's current balance to this chat. Verify installation flags for the installed CLI version. Do not infer the availability of a native Codex extension in Antigravity merely from VS Code compatibility claims.
