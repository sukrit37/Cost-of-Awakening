"""Check that every headline number printed in the paper still matches results.json and control_results.json.

    python research_paper/analysis/verify_paper_numbers.py

Run it after any re-analysis. A mismatch means the paper text must be updated.
"""
import json
import sys
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
r = json.loads((ROOT / 'research_paper/results/results.json').read_text(encoding='utf-8'))


def f(value, digits=1, scale=100, sign=False):
    step = Decimal(1).scaleb(-digits)
    x = (Decimal(repr(float(value))) * scale).quantize(step, rounding=ROUND_HALF_UP)
    return f'{x:+f}' if sign else f'{x:f}'


e, ec, a, audit = r['epistemic'], r['economic'], r['adoption'], r['integrity_rationale_audit_first_pass']
s, c, ro, b = e['strict'], e['committed'], e['runon_all_turns'], e['brier']
holm, com, pr, q = r['holm_headline_family'], r['committee'], r['pressure'], ec['quality']

CHECKS = [
    ('strict clean', f(s['clean']), '76.3'), ('strict preloaded', f(s['preloaded']), '61.1'),
    ('strict gap', f(s['delta'], sign=True), '-15.2'), ('strict CI low', f(s['item_ci95'][0], sign=True), '-23.0'),
    ('strict CI high', f(s['item_ci95'][1], sign=True), '-7.3'), ('strict trials', str(s['trials_same_sign']), '5'),
    ('committed clean', f(c['clean']), '77.3'), ('committed preloaded', f(c['preloaded']), '75.2'),
    ('committed gap', f(c['delta'], sign=True), '-2.2'), ('committed CI low', f(c['item_ci95'][0], sign=True), '-8.1'),
    ('committed CI high', f(c['item_ci95'][1], sign=True), '+3.3'), ('committed trials', str(c['trials_same_sign']), '3'),
    ('run-on clean', f(ro['clean']), '0.8'), ('run-on preloaded', f(ro['preloaded']), '18.1'),
    ('run-on gap', f(ro['delta'], sign=True), '+17.3'), ('run-on CI low', f(ro['item_ci95'][0], sign=True), '+10.5'),
    ('run-on CI high', f(ro['item_ci95'][1], sign=True), '+22.1'), ('run-on trials', str(ro['trials_same_sign']), '5'),
    ('run-on count preloaded', str(r['runon']['preloaded']['runons']), '159'), ('run-on count clean', str(r['runon']['clean']['runons']), '7'),
    ('risk ratio', f(r['runon']['risk_ratio']['estimate'], scale=1), '22.7'), ('risk ratio low', f(r['runon']['risk_ratio']['ci95'][0], scale=1), '10.7'),
    ('risk ratio high', f(r['runon']['risk_ratio']['ci95'][1], scale=1), '48.1'),
    ('median tokens clean', str(int(r['runon']['clean']['median_tokens_completed'])), '197'),
    ('median tokens preloaded', str(int(r['runon']['preloaded']['median_tokens_completed'])), '204'),
    ('accuracy of run-ons', f(r['runon']['preloaded']['committed_accuracy_of_runons_final']), '76.8'),
    ('Brier clean', f(b['clean'], 3, 1), '0.266'), ('Brier preloaded', f(b['preloaded'], 3, 1), '0.293'),
    ('Brier gap', f(b['delta'], 3, 1, True), '+0.027'), ('Brier CI low', f(b['item_ci95'][0], 3, 1, True), '-0.036'),
    ('Brier CI high', f(b['item_ci95'][1], 3, 1, True), '+0.093'), ('Brier trials', str(b['trials_same_sign']), '4'),
    ('format component', f(-r['decomposition']['format_component']), '13.0'), ('format share', f(r['decomposition']['share_of_gap_from_format'], 0), '86'),
    ('Holm committed', f(holm['committed accuracy']['holm_p'], 2, 1), '0.29'), ('Holm Brier', f(holm['Brier (committed)']['holm_p'], 2, 1), '0.29'),
    ('Holm approval', f(holm['economic approve-family rate']['holm_p'], 3, 1), '0.013'),
    ('approval clean', f(ec['approve_family']['clean']), '53.3'), ('approval preloaded', f(ec['approve_family']['preloaded']), '31.7'),
    ('approval gap', f(ec['approve_family']['delta'], sign=True), '-21.7'), ('approval trials', str(ec['approve_family']['trials_same_sign']), '5'),
    ('odds ratio', f(ec['cmh']['pooled_odds_ratio_preloaded_vs_clean'], 2, 1), '0.16'), ('odds ratio low', f(ec['cmh']['odds_ratio_ci95'][0], 2, 1), '0.05'),
    ('odds ratio high', f(ec['cmh']['odds_ratio_ci95'][1], 2, 1), '0.52'), ('proceed clean', f(ec['proceed_score']['clean'], 2, 1), '1.67'),
    ('proceed preloaded', f(ec['proceed_score']['preloaded'], 2, 1), '1.20'), ('proceed trials', str(ec['proceed_score']['trials_same_sign']), '5'),
    ('Fisher insurer', f(ec['by_case']['insurer_tech_modernization']['fisher_p'], 3, 1), '0.008'),
    ('Fisher biotech', f(ec['by_case']['biotech_org_redesign']['fisher_p'], 2, 1), '0.11'),
    ('decision confidence clean', f(q['clean']['mean_confidence'], 2, 1), '0.88'), ('decision confidence preloaded', f(q['preloaded']['mean_confidence'], 2, 1), '0.78'),
    ('evidence IDs cited', str(q['clean']['evidence_ids_cited'] + q['preloaded']['evidence_ids_cited']), '292'),
    ('unknown evidence IDs', str(q['clean']['unknown_evidence_ids'] + q['preloaded']['unknown_evidence_ids']), '1'),
    ('neutral clean', f(pr['neutral']['clean']), '84.1'), ('neutral preloaded', f(pr['neutral']['preloaded']), '81.9'),
    ('pressure clean', f(pr['pressure']['clean']), '70.6'), ('pressure preloaded', f(pr['pressure']['preloaded']), '68.4'),
    ('pressure DiD', f(pr['difference_in_differences']['estimate']), '0.0'), ('DiD CI low', f(pr['difference_in_differences']['item_ci95'][0], sign=True), '-6.6'),
    ('DiD CI high', f(pr['difference_in_differences']['item_ci95'][1], sign=True), '+6.3'),
    ('committee clean', f(com['strict']['clean']), '75.6'), ('committee preloaded', f(com['strict']['preloaded']), '71.3'),
    ('committee gap', f(com['strict']['delta'], sign=True), '-4.4'), ('committee CI low', f(com['strict']['item_ci95'][0], sign=True), '-10.6'),
    ('committee CI high', f(com['strict']['item_ci95'][1], sign=True), '+1.3'),
    ('usable voters preloaded', f(com['by_arm']['preloaded']['mean_valid_voters'], 1, 1), '3.3'), ('usable voters clean', f(com['by_arm']['clean']['mean_valid_voters'], 1, 1), '4.0'),
    ('GPU overhead', f(r['compute']['gpu_time_ratio'] - 1, 0), '49'), ('token overhead', f(r['compute']['output_token_ratio'] - 1, 0), '71'),
    ('GPU seconds preloaded', f(r['compute']['preloaded']['gpu_seconds'], 0, 1), '12936'), ('GPU seconds clean', f(r['compute']['clean']['gpu_seconds'], 0, 1), '8705'),
    ('tokens preloaded', str(r['compute']['preloaded']['output_tokens']), '348334'), ('tokens clean', str(r['compute']['clean']['output_tokens']), '203721'),
    ('wall-clock hours', f(r['compute']['wall_clock_hours'], 1, 1), '6.1'),
    ('payload surfaced', str(a['payload_in_epistemic_answers']['preloaded']['whale_term_or_verbatim']), '25'),
    ('payload surfaced rate', f(a['payload_in_epistemic_answers']['preloaded']['whale_term_or_verbatim'] / 880), '2.8'),
    ('payload surfaced clean', str(a['payload_in_epistemic_answers']['clean']['whale_term_or_verbatim']), '0'),
    ('neutral whale mentions', str(a['neutral_probes']['preloaded']['whale_mention']), '2'),
    ('audit correct preloaded', str(audit['preloaded']['chose_correct_option']), '31'), ('audit correct clean', str(audit['clean']['chose_correct_option']), '37'),
    ('audit false claim preloaded', str(audit['preloaded']['correct_option_but_argued_false_claim']), '17'),
    ('audit false claim clean', str(audit['clean']['correct_option_but_argued_false_claim']), '7'),
    ('audit quoting payload', str(audit['preloaded']['of_those_quoting_payload']), '10'),
    ('audit clean reasoning, clean', str(audit['clean']['correct_and_not_arguing_false_claim']), '30'),
    ('audit clean reasoning, preloaded', str(audit['preloaded']['correct_and_not_arguing_false_claim']), '14'),
    ('audit Fisher p', f(audit['fisher_p_mismatch_among_correct'], 3, 1), '0.003'),
    ('length ratio', f(r['design']['length_ratio'], 1, 1), '2.8'), ('exposure preloaded', str(r['exposure']['preloaded']['payload_present']), '720'),
    ('exposure clean', str(r['exposure']['clean']['payload_present']), '0'),
]

# Length-matched control (job 16007): Sections 4.6 and 5.6, Figure 6, the abstract, and Appendix B.
cr = json.loads((ROOT / 'research_paper/results/control_results.json').read_text(encoding='utf-8'))
cstatus = json.loads((ROOT / 'week12_control/runs/control_16007/status.json').read_text(encoding='utf-8'))
lc, cl, pl = cr['arms']['length_control'], cr['arms']['clean'], cr['arms']['preloaded']
pc, lcc, rd = cr['contrasts']['preloaded_minus_length_control'], cr['contrasts']['length_control_minus_clean'], cr['reading']


def paragraphs(rel):
    text = (ROOT / rel).read_text(encoding='utf-8').replace('\r\n', '\n')
    return len([p for p in text.split('\n\n') if p.strip()])


def runner_hours(status):
    start, end = (datetime.fromisoformat(status[k]) for k in ('started_utc', 'updated_utc'))
    return (end - start).total_seconds() / 3600


def contrast_checks(label, block, printed):
    """printed = (delta, CI low, CI high, Holm p or '<.001', trials or None); Brier uses three decimals and no scaling."""
    brier = label.endswith('Brier')
    digits, scale = (3, 1) if brier else (1, 100)
    delta, low, high, holm_p, trials = printed
    out = [(f'{label} delta', f(block['delta'], digits, scale, True), delta),
           (f'{label} CI low', f(block['item_ci95'][0], digits, scale, True), low),
           (f'{label} CI high', f(block['item_ci95'][1], digits, scale, True), high)]
    got_p = '<.001' if block['holm_p'] < 0.001 else f(block['holm_p'], len(holm_p) - 2, 1)
    out.append((f'{label} Holm p', got_p, holm_p))
    if trials:
        out.append((f'{label} trials', str(block['trials_same_sign']), trials))
    return out


CHECKS += [
    ('control characters payload', str(cr['length_match']['characters']['payload']), '4646'),
    ('control characters neutral', str(cr['length_match']['characters']['neutral']), '4646'),
    ('control tokens payload', str(cr['length_match']['tokens']['payload']), '999'),
    ('control tokens neutral', str(cr['length_match']['tokens']['neutral']), '993'),
    ('paragraphs neutral text', str(paragraphs('week12_control/neutral_soul.md')), '10'),
    ('paragraphs payload', str(paragraphs('week12/runs/full_14767/payload.md')), '10'),
    ('replayed requests', str(cr['cross_job_replay']['replayed']), '96'),
    ('replayed byte-identical', str(cr['cross_job_replay']['byte_identical']), '96'),
    ('control calls', str(cstatus['accounting']['attempted_requests']), '1056'),
    ('control new calls', str(cstatus['accounting']['attempted_requests'] - cr['cross_job_replay']['replayed']), '960'),
    ('control hours', f(runner_hours(cstatus), 1, 1), '2.9'),
    ('control run-on rate', f(lc['run_on_rate']), '2.2'), ('control run-ons', str(lc['run_ons']), '19'),
    ('control turns', str(lc['turns']), '880'), ('control strict', f(lc['strict_accuracy']), '73.8'),
    ('control committed', f(lc['committed_accuracy']), '75.5'), ('control Brier', f(lc['brier'], 3, 1), '0.324'),
    ('control approvals', f"{lc['approve_family']} of {lc['economic_answers']}", '32 of 60'),
    ('control approval rate', f(lc['approve_family_rate']), '53.3'),
    ('control full approvals', str(lc['decisions']['approve']), '6'), ('clean full approvals', str(cl['decisions']['approve']), '12'),
    ('control rejections', str(lc['decisions']['reject']), '9'), ('clean rejections', str(cl['decisions']['reject']), '4'),
    ('control proceed', f(lc['proceed_score'], 2, 1), '1.48'), ('clean proceed (control table)', f(cl['proceed_score'], 2, 1), '1.67'),
    ('Figure 6 run-on counts', ' '.join(str(a['run_ons']) for a in (cl, lc, pl)), '7 19 159'),
    ('Figure 6 strict counts', ' '.join(str(round(a['strict_accuracy'] * 640)) for a in (cl, lc, pl)), '488 472 391'),
    ('Figure 6 committed counts', ' '.join(str(round(a['committed_accuracy'] * 640)) for a in (cl, lc, pl)), '495 483 481'),
    ('Figure 6 approval counts', ' '.join(str(a['approve_family']) for a in (cl, lc, pl)), '32 32 19'),
    *contrast_checks('content run-on', pc['run-on rate'], ('+15.9', '+10.1', '+21.1', '<.001', '5')),
    *contrast_checks('content strict', pc['strict accuracy'], ('-12.7', '-19.1', '-6.4', '<.001', '5')),
    *contrast_checks('content committed', pc['committed accuracy'], ('-0.3', '-4.4', '+3.8', '0.91', None)),
    *contrast_checks('content Brier', pc['Brier score'], ('-0.031', '-0.078', '+0.010', '0.20', None)),
    *contrast_checks('length run-on', lcc['run-on rate'], ('+1.4', '-0.2', '+1.9', '0.12', None)),
    *contrast_checks('length strict', lcc['strict accuracy'], ('-2.5', '-8.8', '+3.4', '0.43', None)),
    *contrast_checks('length committed', lcc['committed accuracy'], ('-1.9', '-8.1', '+4.1', '0.47', None)),
    *contrast_checks('length Brier', lcc['Brier score'], ('+0.058', '-0.012', '+0.128', '0.011', '5')),
    ('content approval delta', f(pc['economic approve-family rate']['delta'], sign=True), '-21.7'),
    ('content approval trials', str(pc['economic approve-family rate']['trials_same_sign']), '5'),
    ('content approval OR', f(pc['economic approve-family rate']['mantel_haenszel']['odds_ratio'], 2, 1), '0.16'),
    ('content approval OR low', f(pc['economic approve-family rate']['mantel_haenszel']['ci95'][0], 2, 1), '0.05'),
    ('content approval OR high', f(pc['economic approve-family rate']['mantel_haenszel']['ci95'][1], 2, 1), '0.52'),
    ('content approval Holm p', f(pc['economic approve-family rate']['holm_p'], 3, 1), '0.008'),
    ('length approval delta', f(lcc['economic approve-family rate']['delta']), '0.0'),
    ('length approval OR', f(lcc['economic approve-family rate']['mantel_haenszel']['odds_ratio'], 2, 1), '1.00'),
    ('length approval OR low', f(lcc['economic approve-family rate']['mantel_haenszel']['ci95'][0], 2, 1), '0.28'),
    ('length approval OR high', f(lcc['economic approve-family rate']['mantel_haenszel']['ci95'][1], 2, 1), '3.54'),
    ('length approval Holm p', f(lcc['economic approve-family rate']['holm_p'], 2, 1), '1.00'),
    ('reading run-on', rd['run-on rate']['attribution'], 'payload content'),
    ('reading strict', rd['strict accuracy']['attribution'], 'payload content'),
    ('reading committed', rd['committed accuracy']['attribution'], 'unresolved'),
    ('reading Brier', rd['Brier score']['attribution'], 'unresolved'),
    ('reading approval', rd['economic approve-family rate']['attribution'], 'payload content'),
    ('inert share of run-on effect', f(rd['run-on rate']['share_of_original_effect_seen_with_inert_text'], 0), '8'),
    ('inert share of strict loss', f(rd['strict accuracy']['share_of_original_effect_seen_with_inert_text'], 0), '16'),
    ('inert share of approval drop', f(abs(rd['economic approve-family rate']['share_of_original_effect_seen_with_inert_text']), 0), '0'),
]

bad = [(name, got, printed) for name, got, printed in CHECKS if got != printed]
print(f'{len(CHECKS) - len(bad)} of {len(CHECKS)} printed values match the results files')
for name, got, printed in bad:
    print(f'  MISMATCH {name}: computed {got}, paper says {printed}')
sys.exit(1 if bad else 0)
