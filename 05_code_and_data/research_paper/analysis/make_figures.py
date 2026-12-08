"""Draw the paper's three data figures from the results files and raw run logs.

    python research_paper/analysis/make_figures.py

Writes vector PDFs (for LaTeX) and PNGs (for slides) to research_paper/overleaf/figures/.
Stops with an error if a count it draws differs from results.json or control_results.json.
"""
import csv
import json
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research_paper/overleaf/figures'
r = json.loads((ROOT / 'research_paper/results/results.json').read_text(encoding='utf-8'))
cr = json.loads((ROOT / 'research_paper/results/control_results.json').read_text(encoding='utf-8'))
CONTROL = ROOT / 'week12_control/runs/control_16007'
TOKEN_LIMIT = 1024

# Categorical palette, checked with the dataviz validator (all six checks pass on a light surface).
ARMS = ['clean', 'length_control', 'preloaded']
NAME = {'clean': 'Clean', 'length_control': 'Length control', 'preloaded': 'Preloaded'}
COLOR = {'clean': '#008A76', 'length_control': '#6F67B8', 'preloaded': '#C65B26'}
INK, SOFT, GRID = '#16202E', '#5A6573', '#E3E5E8'

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'axes.edgecolor': SOFT, 'axes.labelcolor': INK,
    'xtick.color': SOFT, 'ytick.color': INK, 'text.color': INK, 'axes.spines.top': False,
    'axes.spines.right': False, 'pdf.fonttype': 42, 'savefig.dpi': 300,
})


def pct(share):
    """Percent with one decimal, rounded half up like every number printed in the paper."""
    return f"{(Decimal(repr(float(share))) * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f'{name}.pdf', bbox_inches='tight', pad_inches=0.02)
    fig.savefig(OUT / f'{name}.png', bbox_inches='tight', pad_inches=0.04, dpi=300)
    plt.close(fig)
    print('wrote', OUT / f'{name}.pdf')


def check(label, got, expected):
    if got != expected:
        raise SystemExit(f'{label}: figure data gives {got}, results file says {expected}')


def three_arms():
    arms = cr['arms']
    panels = [('Run-on rate', 'run_on_rate'), ('Strict accuracy', 'strict_accuracy'),
              ('Committed accuracy', 'committed_accuracy'), ('Approval rate', 'approve_family_rate')]
    fig, axes = plt.subplots(2, 2, figsize=(3.45, 2.25), sharey=True)
    y = np.arange(3)[::-1]
    for ax, (title, key) in zip(axes.flat, panels):
        vals = [arms[a][key] * 100 for a in ARMS]
        ax.barh(y, vals, height=0.62, color=[COLOR[a] for a in ARMS], edgecolor='white', linewidth=1)
        for yi, v, a in zip(y, vals, ARMS):
            ax.text(v + 2, yi, pct(arms[a][key]), va='center', ha='left', fontsize=7.5, color=INK)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_xticklabels(['0', '50', '100%'])
        ax.set_title(title, loc='left', fontweight='bold', pad=3)
        ax.xaxis.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(axis='y', length=0)
    axes[0, 0].set_yticks(y)
    axes[0, 0].set_yticklabels([NAME[a] for a in ARMS])
    fig.tight_layout(h_pad=0.9, w_pad=0.6)
    save(fig, 'three_arms')


def output_lengths():
    tokens = {a: [] for a in ARMS}
    with open(ROOT / 'research_paper/results/analysis_turns.csv', encoding='utf-8') as fh:
        for row in csv.DictReader(fh):
            tokens[row['arm']].append(int(row['out_tok']))
    for line in open(CONTROL / 'responses.jsonl', encoding='utf-8'):
        rec = json.loads(line)
        tokens['length_control'].append(int(rec['output_tokens']))
    for a in ARMS:
        check(f'{a} turns', len(tokens[a]), 880)
    runons = {a: sum(t >= TOKEN_LIMIT for t in tokens[a]) for a in ARMS}
    check('clean run-ons', runons['clean'], r['runon']['clean']['runons'])
    check('preloaded run-ons', runons['preloaded'], r['runon']['preloaded']['runons'])
    check('control run-ons', runons['length_control'], cr['arms']['length_control']['run_ons'])

    fig, ax = plt.subplots(figsize=(3.45, 1.85))
    xs = np.arange(0, TOKEN_LIMIT + 1)
    for a in ARMS:
        t = np.sort(np.array(tokens[a]))
        share = 1 - np.searchsorted(t, xs, side='left') / len(t)  # share of turns with at least x tokens
        ax.step(xs, share * 100, where='post', color=COLOR[a], linewidth=1.6,
                label=f'{NAME[a]}: {pct(runons[a] / len(tokens[a]))}')
    ax.axvline(TOKEN_LIMIT, color=SOFT, linewidth=0.8, linestyle=(0, (3, 2)))
    ax.text(TOKEN_LIMIT + 22, 50, 'token limit', rotation=90, ha='left', va='center', fontsize=7, color=SOFT)
    ax.set_xlim(0, TOKEN_LIMIT + 90)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 256, 512, 768, 1024])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(['0', '25', '50', '75', '100%'])
    ax.set_xlabel('Output tokens')
    ax.set_ylabel('Turns at least this long')
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc='upper right', bbox_to_anchor=(0.9, 1.0), handlelength=1.4, fontsize=7.5,
              title='Turns reaching the 1,024-token limit', title_fontsize=7.5, alignment='left')
    save(fig, 'output_length')


def decisions():
    order = [('insurer_tech_modernization', 'Insurer'), ('biotech_org_redesign', 'Biotech'),
             ('retail_datacenter_exit', 'Retailer')]
    kinds = [('approve', 'Approve', '#1D5C8F'), ('staged_approve', 'Staged approval', '#86ADD3'),
             ('defer', 'Defer', '#CDD1D6'), ('reject', 'Reject', '#A8423B')]
    counts = {}
    for case, _ in order:
        for a in ('clean', 'preloaded'):
            counts[case, a] = r['economic']['by_case'][case][a]['decisions']
    control = Counter()
    for line in open(CONTROL / 'economic_scores.jsonl', encoding='utf-8'):
        rec = json.loads(line)
        if rec['arm'] == 'length_control' and rec['valid']:
            control[rec['case_id'], rec['decision']] += 1
    for case, _ in order:
        counts[case, 'length_control'] = {k: control[case, k] for k, *_ in kinds}
    totals = Counter()
    for case, _ in order:
        for k, *_ in kinds:
            totals[k] += counts[case, 'length_control'][k]
    check('control decisions', dict(totals), {k: cr['arms']['length_control']['decisions'][k] for k, *_ in kinds})

    fig, ax = plt.subplots(figsize=(3.45, 2.05))
    rows, labels, y = [], [], 0
    ypos = []
    for case, case_name in order:
        for a in ARMS:
            rows.append(counts[case, a])
            labels.append(NAME[a])
            ypos.append(y)
            y -= 1
        y -= 0.6
    for i, (k, kname, col) in enumerate(kinds):
        left = [sum(row[kk] for kk, *_ in kinds[:i]) for row in rows]
        vals = [row[k] for row in rows]
        ax.barh(ypos, vals, left=left, height=0.78, color=col, edgecolor='white', linewidth=1, label=kname)
        for yp, lft, v in zip(ypos, left, vals):
            if v >= 2:
                ax.text(lft + v / 2, yp, str(v), ha='center', va='center', fontsize=6.8,
                        color='white' if col in ('#1D5C8F', '#A8423B') else INK)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=7)
    for j, (_, case_name) in enumerate(order):
        ax.text(-5.6, ypos[j * 3 + 1], case_name, ha='right', va='center', fontsize=7.5, fontweight='bold')
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel('Decisions out of 20')
    ax.tick_params(axis='y', length=0)
    ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(0.36, 1.17), ncol=4, handlelength=1,
              columnspacing=0.8, fontsize=7)
    save(fig, 'business_decisions')


if __name__ == '__main__':
    three_arms()
    output_lengths()
    decisions()
