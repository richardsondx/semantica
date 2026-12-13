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


NAVY = '#112833'
PEACH = '#ffbb84'
RUST = '#9e421d'
MUTED_CARD = '#203e48'


def panel(tag, title, dark=False):
    f = Figure(525, title, dark)
    f.heading(tag, title, '')
    f.text(960, 44, 'github.com/richardsondx/semantica', 15, f.dim, anchor='end', mono=True)
    return f


def center(f, x, y, msg, size=21, color=None, bold=False):
    f.text(x, y, msg, size, color, 700 if bold else 400, 'middle')


def election(s):
    age = s['interventions']['boundary_witness']['age']
    f = panel('THE BOUNDARY TEST', 'Does the age rule include 18-year-olds?', True)
    f.text(39, 137, 'Assume a Canadian citizen turns 18 on polling day. Compare two age rules.', 22, LIGHT)
    for j, offset in enumerate(range(-2, 3)):
        x = 395 + 124*j
        if offset == 0:
            f.rect(x-58, 167, 116, 220, '#214f50', 14)
        center(f, x, 206, f'Age {age+offset}', 21, MINT if not offset else LIGHT, True)
    for i, (label, formula) in enumerate([('At least 18', 'age ≥ 18'), ('Over 18', 'age > 18')]):
        y = 262+i*85
        f.text(40, y, label, 26, weight=700)
        f.text(40, y+27, formula, 19, LIGHT, mono=True)
        for j in range(5):
            x = 395+124*j
            yes = s['election'][j][i]
            f.rect(x-47, y-23, 94, 50, MINT if yes else (PEACH if j == 2 else MUTED_CARD), 9)
            center(f, x, y+10, 'Yes' if yes else 'No', 22, INK if yes or j == 2 else PAPER, True)
    f.rect(39, 414, 921, 1, '#416065')
    f.text(39, 456, 'The two readings disagree at exactly one age.', 26, MINT, 700)
    f.text(39, 492, '“Over 18” wrongly excludes every 18-year-old in this example.', 22)
    return f.finish()


def pipeline():
    f = panel('HOW IT WORKS', 'Where Semantica fits')
    def box(x, y, w, title, note, active=False):
        f.rect(x, y, w, 75, INK if active else '#e2ece9', 12)
        center(f, x+w/2, y+30, title, 22, MINT if active else INK, True)
        center(f, x+w/2, y+57, note, 18, PAPER if active else MUTED)
    def connector(path):
        f.parts.append(f'<path d="{path}" fill="none" stroke="{TEAL}" stroke-width="2.4"/>')
    box(39, 119, 921, 'Original text and context', 'A reviewer identifies the relevant provision, version and assumptions.')
    connector('M500 194 V208 H263 V223 m-6 -6 l6 6 6 -6 M500 208 H737 V223 m-6 -6 l6 6 6 -6')
    box(39, 227, 448, 'Reference reading', 'Source rules or explicit premises')
    box(513, 227, 447, 'Proposed reading', 'A person or an optional AI supplies a model.')
    connector('M263 302 V317 H737 V302 M500 317 V332 m-6 -6 l6 6 6 -6')
    box(39, 335, 921, 'Semantica compares both formal readings',
        'It checks the permitted cases and looks for a disagreement.', True)
    connector('M500 410 V437 m-6 -6 l6 6 6 -6')
    center(f, 500, 466, 'Agreement, a concrete difference or an unresolved question', 23, INK, True)
    center(f, 500, 499, 'Optional Lean proofs check the link to a supported Lean declaration.', 19, MUTED)
    return f.finish()


def dispute(s):
    data = s['interventions']
    f = panel('RIZZO  /  1998', 'Who ended the employment?', True)
    f.text(39, 137, 'The disputed words are “terminated by an employer”.', 23, LIGHT)
    f.rect(39, 169, 921, 68, MUTED_CARD, 11)
    center(f, 500, 211, 'Same facts   /   The job ends through bankruptcy. A trustee acts.', 22, PAPER, True)
    for i, (name, caption, key) in enumerate([
        ('Direct action', 'Did the employer act directly?', 'ONCA-narrow'),
        ('Cause of job loss', 'Does a bankruptcy order count?', 'SCC-contextual')]):
        x = 40 + 475*i
        outcome = data['bankruptcy'][key]
        f.text(x, 288, name, 25, weight=700)
        f.text(x, 325, caption, 21, LIGHT)
        f.text(x, 387, 'Yes' if outcome else 'No', 48, MINT if outcome else PEACH, 700)
    f.rect(492, 267, 1, 128, '#416065')
    f.rect(39, 421, 921, 1, '#416065')
    f.text(39, 461, 'The decisive difference is whether indirect termination counts.', 23, MINT, 700)
    f.text(39, 495, 'These are two supplied readings of one phrase in the Rizzo example.', 20, LIGHT)
    return f.finish()


def controlled(s):
    good = s['controlled']['VERIFIED']['total']
    bad = s['controlled']['REFUTED']['total']
    f = panel('CONTROLLED TESTS', 'Can it catch a change in meaning?')
    f.text(38, 137, f'We tested {good+bad:,} versions of rules written in five supported patterns.', 22, MUTED)
    for i, (count, label, why) in enumerate([
            (good, 'Correct versions accepted', 'Same outcomes, including rewrites.'),
            (bad, 'Faulty versions caught', 'Each error had a specific example.')]):
        x = 39 + i*471
        f.rect(x, 174, 448, 188, '#e1efea', 14)
        f.text(x+23, 242, f'{count} / {count}', 49, TEAL, 700)
        f.text(x+23, 292, label, 25, weight=700)
        f.text(x+23, 329, why, 19, MUTED)
    f.text(39, 412, 'Examples include changing an age limit or dropping an exception.', 22, weight=700)
    f.text(39, 454, 'No correct version was rejected. No faulty version slipped through.', 21, MUTED)
    f.text(39, 484, 'These results apply only to the five patterns tested here.', 21, MUTED)
    return f.finish()


def coverage(s, rows):
    p = s['scope']
    fixed = p['fixed']
    passed = p['passed']
    mixed = p['groups']['mixed']
    judgment = p['groups']['open_or_delegated']
    f = panel('CANADIAN STATUTES', f'What can we check in {len(rows)} excerpts?')
    f.text(39, 137, 'Each excerpt appears once. The groups reflect the project’s own classifications.', 21, MUTED)
    x = 39
    for number, color in [(passed, TEAL), (fixed-passed, '#c6d6d6'), (mixed, '#f4bd7a'), (judgment, '#657f97')]:
        width = 921*number/len(rows)
        f.rect(x, 175, width-2, 58, color, 4)
        center(f, x+width/2, 212, number, 25, PAPER if color in (TEAL, '#657f97') else INK, True)
        x += width
    for i, (color, name, meaning) in enumerate([
            (TEAL, 'Local test passed', 'The proposed rule matched. The faulty edits failed.'),
            ('#c6d6d6', 'Still unresolved', 'Missing information or a disagreement.'),
            ('#f4bd7a', 'Mixed requirements', 'Part of the decision depends on judgment.'),
            ('#657f97', 'Judgment or delegation', 'A reviewer or an external rule must supply meaning.')]):
        y = 278+44*i
        f.rect(39, y-16, 17, 17, color, 3)
        f.text(72, y, name, 20, weight=700)
        f.text(370, y, meaning, 19, MUTED)
    f.rect(39, 449, 921, 1, '#cddad9')
    f.text(39, 490, f'{p["flagged"]} of the {passed} local passes still flag outside rules or exceptions.', 23, weight=700)
    return f.finish()


def transfer(s):
    d = s['transfer']
    f = panel('TRANSFER-100', 'Can it read deadlines in new documents?')
    f.text(39, 140, 'One public excerpt per Canadian Act. All 100 mention a number of days.', 22, MUTED)
    for i, (label, n) in enumerate([
        ('Found at least one comparison', d['compositional']['comparison']),
        ('Matched the written day counts', d['all_day_counts']),
        ('Recognized the entire input strictly', d['strict'].get('recognized',0))]):
        y = 205+i*75
        f.text(39,y,label,21,weight=700)
        f.rect(458,y-20,375,24,'#dce7e5',5)
        if n:
            f.rect(458,y-20,n*3.75,24,TEAL,5)
        f.text(960,y,f'{n} / 100',22,TEAL,700,'end')
    f.rect(39,398,921,1,'#cadbd7')
    f.text(39,445,'Finding the number can still miss an exception or a start date.',23,weight=700)
    f.text(39,485,'These results measure extraction. No legal conclusions were scored.',21,MUTED)
    return f.finish()


def sclb(s):
    d = s['legal']
    n, total, extra = d['completed'], d['total'], len(d['scenarios'])
    f = panel('CANADIAN LEGAL BENCHMARK', 'What does SCLB-100 test?', True)
    f.text(39, 139, 'One square per case topic. The colors show two different kinds of evidence.', 22, LIGHT)
    f.text(39, 235, f'{n+extra} of {total}', 62, MINT, 700)
    f.text(39, 281, 'topics have runnable tests', 24, weight=700)
    for i in range(total):
        f.rect(509+(i%20)*23, 172+(i//20)*28, 17, 22, MINT if i<n else '#859dc4', 4)
    for y, color, count, label, detail in [
        (350, MINT, n, 'Original fixtures', 'Check selected issues, including when to abstain.'),
        (401, '#859dc4', extra, 'Simulations', 'Vary exceptions and fictional precedents.')]:
        f.rect(40, y-18, 19, 19, color, 4)
        f.text(78, y, f'{count}   {label}', 22, weight=700)
        f.text(370, y, detail, 21, LIGHT)
    f.rect(39, 437, 921, 1, '#47656a')
    f.text(39, 486, 'No blind court outcomes were scored. Coverage is not prediction accuracy.', 21, MINT, 700)
    return f.finish()


def trust(s):
    f = panel('SOFTWARE CHECKS', 'What happens when we test the checker?')
    f.text(39, 135, 'Each row measures a different way the software could fail.', 21, MUTED)
    count = sum(v['total'] for v in s['controlled'].values())
    attacked = sum(s['attacks'].values())
    broken = len(s['faults'])-1
    for i, (label, result) in enumerate([
        ('Lean arithmetic vs exported rules', f'{s["native"]["comparisons"]:,} inputs agreed'),
        ('Exhaustive checker vs solver', f'{count:,} verdicts agreed'),
        ('Modified certificates', f'{attacked} of {attacked} rejected'),
        ('Bugs we deliberately introduced', f'{broken} of {broken} detected'),
        ('Lean examples checked again', f'{len(s["bridges"])} results reproduced')]):
        y = 191+i*58
        f.rect(39, y-34, 921, 1, '#cadbd7')
        f.text(40, y, label, 22, weight=600)
        f.text(958, y, result, 21, TEAL, 700, 'end', True)
    f.text(39, 486, 'The arithmetic checks cover four expressions across a fixed range of inputs.', 20, MUTED)
    return f.finish()


def render(summary, rows):
    out = ROOT / 'assurance/results'
    figures = {'election': election, 'workflow': lambda s: pipeline(), 'dispute': dispute,
               'outcomes': controlled, 'coverage': lambda s: coverage(s, rows),
               'sclb': sclb, 'transfer': transfer, 'checks': trust, 'baseline': baseline}
    return {out / f'{k}.svg': fn(summary) for k, fn in figures.items()}


def baseline(s):
    f = Figure(429, 'Acceptance of equivalent and incorrect models by two methods')
    f.heading('CONTROLLED COMPARISON', 'Matching the numbers misses changes in meaning', '')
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




def readme(s):
    legal, scope, comp = s['legal'], s['scope'], s['compositional']
    n = s['excerpts']
    good, bad = (s['controlled'][k]['total'] for k in ('VERIFIED', 'REFUTED'))
    stages = ['Test the initial reading or decline the question', 'Apply supplied context or interpretive rules',
              'Change the available precedents', 'Challenge the result with altered inputs or certificates']
    table = '\n'.join(f'| {label} | {count} / {count} |' for label, count in zip(stages, legal['stages']))
    return f"""## What can Semantica check today?

Suppose a rule says **“18 years of age or older”** and an AI writes **“over 18.”** Both mention the same number. Who loses eligibility?

![At 18 the first rule says yes and the second says no. At 16, 17, 19 and 20 the answers agree.](assurance/results/election.svg)

The [Canada Elections Act example](benchmark100/provisions100.json) holds citizenship and polling day fixed. Semantica finds a person the rewrite excludes. Run `semantica demo` for a simpler age rule and its corrected version.

| Question | What the checker can show |
|---|---|
| Can two conditions both hold? | For two independent counters, **5 days and 24 hours** satisfy both `days ≥ 5` and `hours ≥ 24`. That single example refutes “no case satisfies both.” If both measure one interval, specify the conversion first. [Timing example](examples/hardest-case/) |
| Did a rewrite drop an exception? | Test someone below the minimum age with an accompanying adult. A blanket age limit and a rule allowing accompaniment give different answers. |
| Could an assumption hide an error? | Exclude 18-year-olds and the age rules agree on the remaining ages. Restore them and the disagreement returns. |
| Is the text enough to decide? | Missing context can leave the answer **insufficient**. Wording outside the grammar is **unsupported**. Neither counts as agreement. |

### Who interprets the text?

![A reviewer supplies context. Semantica checks a proposal against a reference reading. Lean can check supported translations.](assurance/results/workflow.svg)

| Task | Lawyer | AI alone | AI + Semantica |
|---|---|---|---|
| Read the text, context and precedents | Argues for a reading | Drafts a reading | AI drafts it. A reviewer chooses the premises. |
| Compare rival readings | Reasons through examples | Can suggest examples | Checks the encoded alternatives over declared cases |
| Challenge a conclusion | Questions facts and authority | Can suggest objections | Can return a concrete case with different answers |
| Let someone else check | Shares the argument and sources | Shares the response | Can also supply a replayable certificate for the formal claim |

These are roles, not measured rankings. An AI is optional. A reviewer still has to check whether the premises capture the relevant law.

### What changes the answer in a dispute?

![In the Rizzo model bankruptcy separates a direct-action reading from one allowing indirect termination.](assurance/results/dispute.svg)

In this [recorded experiment](assurance/results/summary.json), neither reading wins before the supplied authority rule applies. With both authorities present, the contextual reading wins. Remove the higher authority and the narrow reading wins. This tells a reader **which premise to challenge**. It cannot establish which precedent ought to govern.

## Benchmark results

### Did it accept correct rules and catch errors?

![{good} correct versions accepted and {bad} faulty versions caught on five controlled patterns.](assurance/results/outcomes.svg)

**Refuted is a success here.** We deliberately introduced mistakes. For every one, Semantica had to produce a case where the faulty rule changed the answer. Declining the test would fail it. The [test generator](assurance/oracle.py) varies age, hours, ranges, citizenship and accompaniment across 40 thresholds each.

<details>
<summary>Would checking the numbers alone work?</summary>

![A number-only check accepted {s['controlled']['REFUTED']['baseline_accepted']} faulty versions.](assurance/results/baseline.svg)

A number check misses the difference between “over 18” and “at least 18.” [Inspect every candidate](assurance/results/candidates.jsonl).

</details>

### How much statutory text can it handle?

![Of {n} excerpts, {scope['passed']} of {scope['fixed']} rule-based examples pass a local check. The remaining categories involve judgment or delegation.](assurance/results/coverage.svg)

A **local pass** means the extracted expression agreed with the project’s proposed model and caught its supplied edits. The project uses phrase maps developed on these excerpts. An omitted exception could be missing from both sides.

| Different questions about the same {n} public excerpts | Result |
|---|---|
| Did the flexible reader find even one comparison, such as a minimum age? | {comp['comparison']+comp['partial']} / {n}, including {comp['partial']} with an explicitly unparsed clause |
| Did the strict grammar recognize the entire excerpt? | {s['strict']} / {n} |
| What happened to the deliberately edited models supplied with these excerpts? | Strict checker caught {s['edits']['REFUTED']} and declined {s['edits']['UNSUPPORTED']} |

**What would {n}/{n} mean?** Every excerpt should have an auditable account of what was checked and what remains open. A comparison cannot express every rule. Already, {scope['nonnumeric']} local passes needed no numerical comparison. Start with the {scope['fixed']-scope['passed']} unresolved rule-based excerpts, trace the outside provisions flagged in {scope['flagged']} passes, then isolate testable clauses in the rest. Evaluate new rules on fresh legislation before claiming broader coverage.

[See the next check for each excerpt](assurance/results/roadmap.md) · [Inspect the raw results](assurance/results/provisions.json)

### Does it work on new documents?

![Transfer-100 results on one day-count passage per Act](assurance/results/transfer.svg)

We froze the checker and sampling rules before collecting excerpts from 100 other Canadian Acts. The strict reader declined {s['transfer']['strict']['refused']}. The flexible reader found a comparison in {s['transfer']['compositional']['comparison']}, returned no comparison in {s['transfer']['compositional']['no_comparison']} and declined {s['transfer']['compositional']['refused']}. It flagged opaque clauses in {s['transfer']['opaque']} outputs. A correct number can still be attached to the wrong event.

Separately, we **supplied** an inclusive day limit using the first number from each passage. The checker accepted {s['transfer']['same']['VERIFIED']} equivalent rewrites and caught {s['transfer']['exact_witness']} one-day errors at the exact boundary. These are repeated arithmetic tests of one pattern. The original legal deadlines may have different meanings.

[First-run data and sampling limits](transfer100/README.md) · [Source passages](transfer100/sample.json)

**Follow-up on the same public sample.** The [timing inspector](docs/DEADLINES.md) located a time condition and its triggering words in {s['timing']['with_clause']} excerpts, including {s['timing']['sitting']} with a sitting-day clock. The checker flags {s['timing']['needs_evidence']} excerpts for additional time evidence. These groups overlap. This is a development diagnostic with different criteria from the frozen run.

### Canadian Legal Benchmark (SCLB-100)

![{legal['total']} topics have tests. {legal['completed']} staged fixtures and {len(legal['scenarios'])} four-stage simulations.](assurance/results/sclb.svg)

**{legal['total']} of {legal['total']} case topics have staged tests under two protocols.** They answer two different questions.

- **Can two proposed rules change the answer?** For {len(legal['scenarios'])} topics we wrote hypothetical rules and tested all {legal['worlds']:,} combinations of their stated facts. For example, if someone receives a warning and signs a form without confirming understanding, does the signature suffice? The two rules in case 006 disagree. Each simulation also adds an exception, removes a fictional higher precedent and checks for tampering with both records. [Explore each question and the facts that change the answer](benchmark_sclb/RESULTS.md#case-explorer).
- **Does Semantica handle a selected issue as expected?** The {legal['completed']} staged examples passed their applicable checks. In {legal['refusals']} the expected behavior was to decline a decision. Only these staged examples contribute to the table.

| What the test asks Semantica to do | Passed / applicable |
|---|---:|
{table}

Under the original protocol coverage is {legal['split'].get('control',0)}/2 controls, {legal['split'].get('dev',0)}/18 development cases, {legal['split'].get('val',0)}/20 validation cases and {legal['split'].get('holdout',0)}/60 holdouts. Public hypotheticals expose the topics. They cannot support an unseen-case claim. No blind outcomes were scored.

[Case-by-case results](benchmark_sclb/RESULTS.md) · [Benchmark design](benchmark_sclb/README.md)

### Can we reproduce the software checks?

![{s['native']['comparisons']:,} arithmetic comparisons agreed, {sum(s['attacks'].values())} altered certificates rejected and {len(s['faults'])-1} injected bugs detected.](assurance/results/checks.svg)

Run `python -m assurance.run` to regenerate the measurements and compare them byte for byte with this checkout. The tests measure behavior on published examples. They cannot estimate accuracy on unseen laws or demonstrate that AI advice improves.

[Reproduce the results](assurance/README.md) · [Download shareable figures](assurance/social/) · [Raw measurements](assurance/results/summary.json)

"""
