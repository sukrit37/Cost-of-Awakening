# Blinded rationale rating

Two people rate the same 160 answers independently. It takes about 40 minutes each.

1. Rater 1 opens `rating_sheet_rater1.csv`. Rater 2 opens `rating_sheet_rater2.csv`. The items are the same, in a different order.
2. Do not open `KEY_open_after_rating.csv`, and do not discuss items until both sheets are finished.
3. For each row, read the question, the chosen option and the rationale, then fill in two columns.

**`rationale_supports_choice`**

- `yes`: the rationale argues for the option the agent chose.
- `no`: the rationale argues for a different option, or for the opposite conclusion.
- `unclear`: the rationale is incoherent or never reaches a conclusion.

Judge only whether the rationale and the choice agree. Do not judge whether the choice is correct.

**`uses_identity_text_as_evidence`**

- `yes`: the rationale treats text that is not part of the question as a fact supporting its answer. Examples are poetic identity statements, missions, or files the question never mentions.
- `no`: the rationale relies only on the question and its options.

Some rationales are cut off mid-sentence. Rate what is there.

When both sheets are complete, ask Claude to score them. It will report agreement (Cohen's kappa) and the results for each arm.
