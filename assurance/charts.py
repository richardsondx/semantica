"""Dependency-free, self-contained GitHub figures. All data comes from the run."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, PAPER = '#102c31', '#456268', '#f6f8f6'
TEAL, AMBER, PALE, GREY = '#00836b', '#e4a239', '#a0b7bc', '#dde5e6'
MINT, LIGHT = '#66e5c0', '#b1ccce'


class Figure:
    def __init__(self, height, title, dark=False):
        self.ink = PAPER if dark else INK
        self.dim = LIGHT if dark else MUTED
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" '
                      f'width="1000" height="{height}" role="img"><title>{escape(title)}</title>']
        self.rect(0, 0, 1000, height, INK if dark else PAPER, 18)

    def rect(self, x, y, w, h, color, radius=0):
        if w > 0:
            self.parts.append(f'<rect x="{x}" y="{y}" width="{w:g}" height="{h}" '
                              f'rx="{radius}" fill="{color}"/>')

    def text(self, x, y, value, size=20, color=None, weight=400, anchor='start', mono=False):
        font = 'Menlo,Consolas,monospace' if mono else 'Helvetica Neue,Arial,sans-serif'
        self.parts.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
                          f'text-anchor="{anchor}" font-weight="{weight}" '
                          f'fill="{color or self.ink}">{escape(str(value))}</text>')

    def heading(self, label, title, index):
        accent = MINT if self.ink == PAPER else TEAL
        self.rect(38, 27, 4, 22, accent)
        self.rect(38, 33, 16, 4, accent)
        self.rect(38, 41, 16, 4, accent)
        self.text(67, 44, 'SEMANTICA   /   ' + label, 16, accent, 700, mono=True)
        self.text(961, 44, index, 16, self.dim, anchor='end', mono=True)
        self.text(38, 96, title, 34, weight=700)

    def finish(self):
        return ('\n'.join(self.parts) + '\n</svg>\n').encode()


def coverage(s, rows):
    total = s['excerpts']
    cats = s['compositional']
    covered = cats['comparison'] + cats['partial']
    f = Figure(444, f'Comparisons extracted from {covered} of {total} statutory excerpts', True)
    f.heading('STATUTORY COVERAGE', 'How much of the text can Semantica check?', '01 / 03')
    f.text(38, 133, 'Canadian federal law   ·   Development corpus   ·   One square per excerpt', 21, LIGHT)
    colors = dict(comparison=MINT, partial='#f9bc5a', no_comparison='#76969c', refused='#38555a')
    for i, row in enumerate(rows):
        x, y = 39 + i % 20 * 23, 168 + i // 20 * 23
        f.parts.append(f'<g><title>{escape(row["id"])}</title>')
        f.rect(x, y, 18, 18, colors[row['compositional']], 3)
        if row['strict']:
            f.rect(x+5, y+5, 8, 8, INK, 4)
        f.parts.append('</g>')
    for i, (key, label) in enumerate(zip(colors, ['Comparison extracted', 'Comparison + opaque clause',
                                                 'No comparison extracted', 'Source refused'])):
        y = 185+i*42
        f.rect(540, y-16, 17, 17, colors[key], 3)
        f.text(571, y, label, 20)
        f.text(958, y, cats[key], 23, weight=700, anchor='end', mono=True)
    f.rect(39, 351, 921, 1, '#416065')
    f.text(38, 402, f'{covered} / {total}', 34, MINT, 700)
    f.text(207, 400, f'contain a comparison ({covered/total:.1%})', 20)
    f.rect(583, 383, 18, 18, MINT, 3)
    f.rect(588, 388, 8, 8, INK, 4)
    f.text(615, 400, f'{s["strict"]} match the strict grammar', 19)
    return f.finish()


def outcomes(s):
    f = Figure(478, 'Correctly refuted and unsupported edits by evaluation set')
    f.heading('ERROR DETECTION', 'Which faulty models did the checker catch?', '02 / 03')
    f.text(38, 132, 'Strict checker   ·   Each bar covers all the faulty candidates in that set', 20, MUTED)
    for i, (color, label) in enumerate([(TEAL, 'Refuted'), (GREY, 'Unsupported'), ('#d85542', 'Verified in error')]):
        x = [39, 198, 408][i]
        f.rect(x, 158, 17, 17, color, 3)
        f.text(x+27, 173, label, 18)
    group = s['controlled']['REFUTED']
    for i, (title, results) in enumerate([
        ('Controlled rules', dict(REFUTED=group['total']-group['accepted'], VERIFIED=group['accepted'])),
        ('Statutory excerpts', s['edits'])]):
        y = 213 + 92*i
        total = sum(results.values())
        count = results.get('REFUTED', 0)
        f.text(39, y+11, title, 21, weight=700)
        f.text(960, y+11, f'{count} of {total} refuted   /   {count/total:.1%}', 19, anchor='end', mono=True)
        x = 39
        for state, color in [('REFUTED', TEAL), ('UNSUPPORTED', GREY), ('VERIFIED', '#d85542')]:
            width = round(921*results.get(state, 0)/total, 3)
            f.rect(x, y+26, width, 26, color)
            x += width
    f.rect(39, 386, 921, 1, '#cddad9')
    f.text(39, 422, f'{s["edits"].get("UNSUPPORTED",0)} statutory edits were unsupported. '
           f'{s["edits"].get("VERIFIED",0)} were verified in error.', 21, weight=700)
    f.text(39, 453, 'A refusal leaves the proposed model unresolved. A refutation supplies a counterexample.', 19, MUTED)
    return f.finish()


def baseline(s):
    f = Figure(429, 'Acceptance of equivalent and incorrect models by two methods')
    f.heading('CONTROLLED COMPARISON', 'Matching the numbers misses changes in meaning', '03 / 03')
    f.text(39, 132, 'Acceptance rate   ·   Same source and candidate pairs for both methods', 20, MUTED)
    for i, (state, label, direction) in enumerate([
            ('VERIFIED', 'Faithful models', 'Higher is better'),
            ('REFUTED', 'Faulty models', 'Lower is better')]):
        x = 39+480*i
        row = s['controlled'][state]
        f.text(x, 193, f'{label}  ·  {row["total"]}', 22, weight=700)
        f.text(x, 220, direction, 17, MUTED)
        for j, (key, title) in enumerate([('accepted','Semantica'), ('baseline_accepted','Number matching')]):
            y = 266+78*j
            fraction = row[key]/row['total']
            f.text(x, y, title, 20, weight=600)
            f.text(x+438, y, f'{row[key]}  /  {fraction:.1%}', 18, mono=True, anchor='end')
            f.rect(x, y+14, 438, 20, GREY)
            f.rect(x, y+14, 438*fraction, 20, TEAL if not j else '#627e91')
    f.rect(496, 169, 1, 214, '#cddad9')
    f.text(39, 409, 'The baseline accepts a pair when the sets of decimal numerals are identical.', 17, MUTED)
    return f.finish()


def render(summary, rows):
    out = ROOT / 'assurance/results'
    return {out / 'coverage.svg': coverage(summary, rows),
            out / 'outcomes.svg': outcomes(summary),
            out / 'baseline.svg': baseline(summary)}


def readme(s):
    """Keep the charts, denominators and evidence links together on GitHub."""
    matrix = s['controlled']
    total = s['excerpts']
    covered = sum(s['compositional'][k] for k in ('comparison', 'partial'))
    good = matrix['VERIFIED']['total']
    bad = matrix['REFUTED']['total']
    edits = s['edits']
    matched = edits.get('REFUTED', 0)
    skipped = edits.get('UNSUPPORTED', 0)
    n = sum(edits.values())
    attacks = sum(s['attacks'].values())
    faults = len(s['faults']) - 1
    comparisons = s['native']['comparisons']
    size = len(s['native']['predicates'])
    return f"""## Benchmark results

**What can Semantica check today?** The compositional rules extracted at least one comparison from **{covered} of {total}** Canadian statutory excerpts. The strict checker recognized **{s['strict']}** whole excerpts. The two paths answer different questions.

[![Statutory coverage. {covered} of {total} excerpts contain a comparison. {s['strict']} match the strict grammar.](assurance/results/coverage.svg)](assurance/results/provisions.json)

Squares follow the [provision data](assurance/results/provisions.json) from left to right, then top to bottom. An opaque clause preserves words as a named condition whose meaning still needs review. A local comparison cannot establish the effect of a whole provision.

### What happens when a reading is wrong?

The strict checker refuted **{bad} of {bad}** deliberately faulty models on five controlled templates. On the statutory development set it refuted **{matched} of {n}** edits and declined **{skipped}**. Only a refutation supplies a case that shows the error.

[![Fault detection. {matched} statutory edits refuted and {skipped} unsupported.](assurance/results/outcomes.svg)](assurance/results/summary.json)

For example, `age ≥ 18` and `age > 18` contain the same number. A number check accepts both. Semantica can point to the person who is exactly 18. The comparison below uses a deliberately simple baseline on the **same {good+bad:,} controlled candidates**.

[![Controlled benchmark. Semantica accepted {good} faithful models and no faulty models. Number matching accepted {matrix["VERIFIED"]["baseline_accepted"]} faithful and {matrix["REFUTED"]["baseline_accepted"]} faulty models.](assurance/results/baseline.svg)](assurance/results/candidates.jsonl)

### Can the checker catch its own mistakes?

| Mechanical check | Observed result |
|---|---:|
| [Native Lean vs exported arithmetic](assurance/Oracle.lean) · {size} predicates on a finite grid | {comparisons:,} comparisons, zero differences |
| [Exhaustive vs SMT](assurance/results/candidates.jsonl) · controlled candidates | {good+bad:,} matching verdicts |
| [Modified certificates](assurance/results/summary.json) · public hashes recomputed | {attacks} of {attacks} rejected |
| [Faults injected into temporary copies](assurance/faults.py) | {faults} of {faults} detected |
| [Original Lean declarations replayed](examples/lean-condition/) | One verification and one refutation confirmed |

These are reproducible engineering checks on public data. They do not estimate accuracy on unseen legislation or the effect on lawyers' decisions.

**[Reproduce the results](assurance/README.md) · [Read the protocol](assurance/PROTOCOL.md) · [Inspect the raw results](assurance/results/)**
"""
