"""Compare statutory interpretations against a separate reference, with explicit refusals."""
from pathlib import Path
import json
import sys
from semantica.grounding import interpret_source, UnsupportedSource
from semantica.compositional import interpret_source_compositional
from .schedules import schedule
from .reference import cases

HERE = Path(__file__).parent


def score(key, text, reader):
    grid = list(cases(key))
    try:
        if reader == 'schedule':
            try:
                kind, tiers, relation = schedule(text)
            except ValueError:
                return dict(status='REFUSED')
            def answer(facts):
                # Include all possible amounts in the list. No expected answers used.
                hits = [v for _,v in tiers if relation.evaluate(dict(facts,amount=v))]
                return hits[0] if len(hits)==1 else None
            details = dict(unit=kind,tiers=tiers)
        else:
            obj = reader(text)
            details = dict(expression=str(obj.expr))
            if type(grid[0][1]) is not bool or not obj.expr.variables() <= set(grid[0][0]):
                # These interfaces yield predicates. A bound on service alone
                # cannot supply an amount. Preserve the expression for review.
                return dict(status='INCOMPLETE', **details)
            answer = obj.expr.evaluate
    except UnsupportedSource as error:
        return dict(status='REFUSED',reason=str(error))
    outputs = [dict(facts=f, expected=e, observed=answer(f)) for f,e in grid]
    errors = [x for x in outputs if x['expected']!=x['observed'] or
              type(x['expected'])!=type(x['observed'])]
    return dict(status='MISMATCH' if errors else 'MATCH',errors=len(errors),outputs=outputs,**details)


def measure():
    data = json.loads((HERE/'inputs.json').read_text())
    if set(data) != {'3','184','184.01','230(1.1)','235(1)'}:
        raise ValueError('sample drift')
    return {key:dict(n=len(list(cases(key))), strict=score(key,r['text'],interpret_source),
                     flexible=score(key,r['text'],interpret_source_compositional),
                     schedule=score(key,r['text'],'schedule')) for key,r in data.items()}


if __name__=='__main__':
    result = measure()
    for k,row in result.items():
        print(k,row['n'],*[row[m]['status'] for m in ('strict','flexible','schedule')])
    serialized = json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    out = HERE/'results.json'
    if sys.argv[1:] == ['--record']:
        with out.open('x') as f:
            f.write(serialized)
    elif out.read_text()!=serialized:
        raise SystemExit('result drift')
