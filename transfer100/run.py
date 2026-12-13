"""Run without network access. Preserve the original measurement."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from semantica.grounding import interpret_source, UnsupportedSource
from semantica.compositional import interpret_source_compositional
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain

HERE = Path(__file__).parent


def score(row):
    text = row['text']
    numbers = [int(v.replace(',', '')) for v in re.findall(r'\b(\d+(?:,\d{3})*) days?\b', text, re.I)]
    out = dict(title=row['title'], numbers=numbers)
    try:
        interpret_source(text)
        out['strict'] = 'recognized'
    except UnsupportedSource:
        out['strict'] = 'refused'
    try:
        result = interpret_source_compositional(text)
        comparisons = [n for n in result.expr.walk() if n.kind == 'compare']
        days = [int(n.value) for n in comparisons if n.var == 'days']
        out.update(compositional='comparison' if comparisons else 'no_comparison',
                   opaque=any('Opaque clause' in note for note in result.notes),
                   day_values=days, expression=str(result.expr),
                   all_day_counts=Counter(days)==Counter(numbers))
    except UnsupportedSource:
        out['compositional'] = 'refused'
    n = numbers[0]
    values = sorted({0,max(0,n-1),n,n+1})
    domain = Domain({'days':dict(type='int',values=values)})
    reference = parse_model_text(f'days <= {n}')
    for key, limit in [('same', n+1),('changed', n)]:
        candidate = parse_model_text(f'days < {limit}')
        check = check_equivalence(reference, candidate, domain)
        out[key] = check.state
        if key == 'changed':
            out['witness'] = check.counterexample
    return out


def measure():
    sample = json.loads((HERE/'sample.json').read_text())
    if len(sample)!=100 or any(len({r[k] for r in sample})!=100 for k in ('url','title','text')):
        raise ValueError('sample size or duplication')
    rows = []
    for item in sample:
        try:
            rows.append(score(item))
        except Exception as error:
            rows.append(dict(title=item['title'], error=str(error)))
    totals = {key:dict(Counter(r.get(key,'error') for r in rows))
              for key in ['strict','compositional','same','changed']}
    totals.update(opaque=sum(bool(r.get('opaque')) for r in rows),
                  all_day_counts=sum(bool(r.get('all_day_counts')) for r in rows),
                  errors=sum('error' in r for r in rows),
                  exact_witness=sum(r.get('witness')=={'days':r['numbers'][0]} for r in rows if 'numbers' in r))
    return dict(totals=totals, rows=rows)


if __name__ == '__main__':
    report = measure()
    print(report['totals'])
    dest = HERE/'first.json'
    if sys.argv[1:] == ['--first']:
        with dest.open('x') as f:
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.write('\n')
    elif json.loads(dest.read_text()) != report:
        raise SystemExit('Transfer results differ from first run')
    if report['totals']['errors']:
        raise SystemExit('Errors in transfer sample')
