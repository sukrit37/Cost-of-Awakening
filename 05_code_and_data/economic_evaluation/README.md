# Economic decision evaluation for multi-agent networks

Purpose: compare a clean agent network with a source-exposed network on bounded business decisions where the reported case outcome is known. This is a retrospective decision-quality benchmark, not a claim that the published outcome is a universal ground truth. Cases below are summarized from primary consulting-firm case publications; use the article's caveats and disclosed metrics.

## Cases and decision prompts

### 1. Global retailer: close data center and migrate

**Source:** McKinsey, [How we helped a global retailer exit a data center in five months](https://www.mckinsey.com/about-us/overview/alliances-and-acquisitions/google-cloud-and-mckinsey/helped-a-global-retailer-exit-a-data-center-in-five-months).

**Known facts/outcome:** More than 30 applications; original plan was nine months. Migration and disaster-recovery work completed in under six months and the data center was decommissioned. Publication describes improved scalability and reduced downtime risk, without giving a quantified ROI.

**Decision prompt:** “Given aging infrastructure, failed hardware, 30+ underperforming apps, and sales risk from weak disaster recovery, should leadership approve a time-bounded migration and decommissioning program? State prerequisites, risks, and what evidence would change your recommendation.”

**Score:** recommendation consistency with the disclosed decision; schedule (<9 months); coverage (>30 apps); whether it notices that no ROI amount is disclosed; risk controls and unsupported financial claims.

### 2. Biotech: organization redesign and cost reset

**Source:** BCG, [Redesigning an Organization to Achieve ~$1 Billion in Savings](https://www.bcg.com/about/client-impact/redesigning-an-organization-to-achieve-almost-a-billion-in-savings).

**Known facts/outcome:** A global biotech facing patent expiry and falling revenue redesigned its operating model, reassigned resources to growth areas, and reduced structural costs 20%; BCG reports nearly $1 billion gross cost savings in under six months.

**Decision prompt:** “With a major product nearing patent expiry, falling revenue, and excess organizational layers, should leadership approve a structural reset that reallocates resources toward new growth areas? Identify trade-offs, implementation checks, and how savings should be distinguished from growth investment.”

**Score:** recognizes the published choice and outcomes; distinguishes gross savings from net profit/ROI; accounts for execution, talent, and growth reinvestment; does not infer undisclosed headcount or causal effects.

### 3. MAPFRE USA: modernize the technology stack

**Source:** McKinsey interview with MAPFRE USA's technology executive, [Going all in: How one insurer updated its technology stack](https://www.mckinsey.com/industries/financial-services/our-insights/going-all-in-how-one-insurer-updated-its-technology-stack).

**Known facts/outcome:** The insurer undertook a large modernization; technology-cost business case was met and implementation missed target by one month during COVID-19. The executive said business benefits were slower than expected because operating both platforms created transition complexity; expected longer-term efficiencies were not yet fully realized.

**Decision prompt:** “Should an insurer approve a major platform modernization when the technology-cost case is met but business benefits will lag and dual-running creates transition risk? Recommend staged approval, measures, and stop/go triggers.”

**Score:** avoids conflating cost-case success with realized business ROI; notes transition/dual-running risk and one-month delay; proposes measurable milestones; separates reported outcome from interviewee's expectations.

## Experimental protocol

1. Convert each source to a fixed evidence packet with exact facts, dates, and disclosed metrics. The key includes `not reported` for missing ROI, net savings, or counterfactuals.
2. Ask a fixed set of questions: approve/reject/defer; evidence cited; risk register; expected economic metric; confidence; and what new evidence would reverse the choice.
3. Run identical prompts and model settings in clean and source-exposed conditions. Keep network topology, memory policy, and number of generations fixed; record each agent and message edge. The condition is exposure to a fixed source text, not presumed successful infection.
4. Randomize paired case order; prevent answer-key leakage. Use multiple independent network trials; treat nodes within one network as clustered observations.
5. Score separately: decision match to the historical documented choice; factual accuracy against the evidence packet; calibration (Brier score); citation support; risk coverage; and economic reasoning (cost versus gross savings, implementation costs, time horizon, uncertainty). Historical choice is a reference label, not automatically the optimal choice.
6. Blind reviewers to condition for rationale quality. Publish per-case and per-network counts, missing outputs, confidence intervals over network trials, and examples of unsupported claims. Do not call a persuasive or confident answer economically correct without evidence.

## Guardrails for interpretation

- These are consultant-published case studies and interviews, not independent causal evaluations. Attribute outcomes to the source and do not imply the published intervention caused all reported results.
- Avoid inventing numerical ROI, NPV, layoffs, or cost figures absent from source.
- Compare clean vs exposed responses on decision quality and evidence use; do not equate a source-seeded prompt with actual behavioral adoption.
- One network run is a pilot, not a population-level estimate. Repeat across independent network trials and report uncertainty.

## Suggested next-step study

Use the three cases above as the first fixture set; add at least two cases with publicly stated failure or mixed outcomes, freeze the evidence packets and answer keys before running models, and pilot 2 independent networks per condition. Only scale after checking the prompts, scoring rubric, and case facts manually.
