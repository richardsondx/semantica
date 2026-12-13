"""Render the frozen outcome and baseline comparisons from audited local records."""
from pathlib import Path
from collections import Counter
import json
import sys

from assurance.charts import panel, MINT, LIGHT, MUTED_CARD, PEACH
from ssvb.verify import digest, FAMILIES

OUT = Path(__file__).resolve().parent
NAMES = ['Numerical limits', 'Eligibility', 'Exceptions', 'Time conditions',
         'Obligations and prohibitions', 'Permissions and discretion',
         'Cross-references', 'Competing readings', 'Amendments', 'Ambiguity']
STATE = ['VERIFIED','REFUTED','AMBIGUOUS']


def counts(rows):
    return Counter(x['expected'] for x in rows if x['credit'])


def render(root):
    report = json.loads((root/'score.json').read_text())
    audit = json.loads((root/'verdict.json').read_text())
    if audit['score_sha256'] != digest(root/'score.json'):
        raise ValueError('Unbound audit')
    verdict = audit['verdict']
    if verdict not in ('PASS','FAIL','INCONCLUSIVE'):
        raise ValueError('Invalid verdict')
    t = report['total']
    rows = report['rows']
    n, credit = t['n'], t['credit']
    if n != len(rows) or n != 1000 or credit != sum(x['credit'] for x in rows):
        raise ValueError('Denominator or credit changed')
    if verdict == 'PASS' and (credit < 750 or t['false_verification']):
        raise ValueError('Invalid pass')
    v, r = (counts(rows)[k] for k in STATE[:2])
    a = t['correct_abstention']
    other = n-credit-a
    synth = report['origins']['synthetic']['n']
    subtitle = f'{synth:,} synthetic problems and {n-synth:,} external problems across ten families'
    f = panel('SSVB-1000   /   '+verdict, 'Can the checker spot a change in meaning?', True)
    f.text(40, 139, subtitle, 22, LIGHT)
    f.text(39, 225, f'{credit/n:.1%}', 68, MINT, 700)
    f.text(313, 196, f'{credit:,} of {n:,} correct, decisive answers', 29, weight=700)
    f.text(313, 229, f'{t["false_verification"]} false verifications observed   /   75% target', 21, LIGHT)
    x = 40
    items = [(v,'Correct agreements',MINT),(r,'Errors caught','#91c4f3'),
             (a,'Correct abstentions',PEACH),(other,'Other outcomes','#ce9ebb')]
    for number, label, color in items:
        w = number*920/n
        f.rect(x,265,max(0,w-2),42,color,4)
        x += w
    for i,(number,label,color) in enumerate(items):
        x = 40+232*i
        f.text(x,354,number,30,color,700)
        f.text(x,385,label,19)
    f.rect(40,413,920,1,MUTED_CARD)
    f.text(40,453,'The checker compared supplied rules over declared cases.',23,weight=700)
    f.text(40,491,'Abstentions earn no credit. This test does not measure legal advice or text extraction.',20,LIGHT)
    (OUT/'coverage.svg').write_bytes(f.finish())

    lines = ['# SSVB-1000 · '+verdict,'','![Formal comparison results](coverage.svg)','',
             f'{credit:,} correct decisive answers out of {n:,} enrolled. The target was 750. '
             f'{a} justified abstentions earned no credit. Other uncredited outcomes numbered {other}.','',
             '| Family | Correct agreements | Correct refutations | Justified abstentions | False verifications | False refutations | Credit / 100 |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for key,name in zip(FAMILIES,NAMES):
        g = report['families'][key]
        c = counts([x for x in rows if x['family']==key])
        lines.append(f'| {name} | {c["VERIFIED"]} | {c["REFUTED"]} | {g["correct_abstention"]} | '
                     f'{g["false_verification"]} | {g["false_refutation"]} | {g["credit"]} |')
    lines.extend(['','## Baselines on the same inputs','',
                  '| Method | Correct decisive answers / 1,000 |','|---|---:|',
                  f'| Semantica | {credit} |',f'| Same set of decimal numerals | {t["number_match"]} |',
                  f'| Always accept | {t["always_accept"]} |','| Always decline | 0 |',
                  '', '## Scope and audit','',subtitle+'.',
                  'These are finite comparisons of supplied formal expressions. The domain can omit real possibilities. '
                  'Changing a premise can change the outcome. The families share a grammar and may share generation mechanisms. '
                  'A population confidence interval would be misleading. Zero observed errors cannot prove soundness.',
                  '', 'See the [frozen protocol](../PROTOCOL.md) and [disposable integrity checks](../proof.py). '
                  'The score counts every enrolled problem. An ambiguous problem contributes zero even when correctly identified.',
                  '', '### Observed output states',''])
    for state,total in sorted(t['states'].items()):
        lines.append(f'- {state} · {total}')
    details = json.loads((root/'sensitivity.json').read_text())
    lines += ['', '### What changed in the faulty proposals?', '',
              '| Edit | Count |', '|---|---:|']
    for label,number in sorted(details['edits'].items()):
        lines.append(f'| {label.title()} | {number} |')
    lines += ['', '## Where does one word matter?', '',
              '![Four combinations change after reversing a condition](example.svg)', '',
              f'In {details["at_most_one_percent"]} faulty proposals, the answers differed in at most 1% of '
              'their declared combinations. This follow-up example was selected after scoring for having '
              'the lowest disagreement rate. It illustrates why checking only a few examples can miss a fault.', '',
              'In synthetic amendment problem `d75c590422634905fd1858f3`, the rule excludes a vested '
              'case with a provisional extension. The rewrite excludes a vested case with a non-provisional '
              'extension instead. On day 32, notice was given, the filing was pending and an extension was in '
              'effect. The case was vested and not provisional. There was no waiver, renewal or new filing. '
              'The original rule returned yes and the proposal returned no.', '',
              'The domain samples days 31, 32, 34, 35 and 36. It says nothing about other days. '
              'The witness is sufficient to disprove equivalence. The ratio of grid cells is not a probability.']
    lines += ['', '### Reference labels', '']
    for state,total in sorted(t['labels'].items()):
        lines.append(f'- {state} · {total}')
    lines += ['', '## How the result was checked', '',
              'The runner and grading rules were frozen at `255f587`. A separate agent specified the synthetic '
              'policies and a bit-set oracle before sampling. The custodian discarded 1,684 draws under fixed '
              'eligibility and diversity filters. The 1,000 retained specifications use 50 shared mechanisms '
              'and define 1,467,936 combinations of facts in total. Each specification counts once.',
              '', 'The prediction file was locked before the coordinator received labels. A fresh verifier '
              'reproduced the sealed sample and independently evaluated the original rules and expressions. '
              'It checked 408 truth-value differences, 42 changes in the force of a rule and 100 witnesses '
              'of conflicting readings. An extra similarity check flagged 22 pairs after removing rule details. '
              'None matched when polarity, test type, direction and force were retained.',
              '', 'The 100 ambiguous cases set a ceiling of 900 credits. No outside organization audited '
              'the study. Agents ran in separate contexts on a shared machine, without an external timestamp '
              'or enforced file isolation. The original evidence and independent audit script are held locally. '
              'The repository alone cannot reproduce the sealed sample.']
    lines += ['', '### Run commitments', '']
    for p in ['freeze.json','sealed/hashes.json','predictions.jsonl','score.json','verdict.json']:
        lines.append(f'- `{p}` SHA-256 `{digest(root/p)}`')
    (OUT/'README.md').write_text('\n'.join(lines)+'\n')
    (OUT/'totals.json').write_text(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2,sort_keys=True)+'\n')


if __name__ == '__main__':
    render(Path(sys.argv[1]))
