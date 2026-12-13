"""Contrast a manual model of severance with automatic reading. Run negative controls."""
import json
from .run import HERE, score, measure
from .reference import cases
from .schedules import schedule
from semantica.grounding import interpret_source
from semantica.sir import Expr


def manual_severance(facts, include_exception=True):
    # Employer termination, continuous service >=12 months stipulated by the grid.
    years, cause = facts['months']//12, facts['just_cause']
    per_year = Expr.arith('mul', Expr.var('years'), Expr.num(2))
    amount = Expr.arith('max', per_year, Expr.num(5))
    if include_exception and Expr.var('just_cause').evaluate(facts):
        return 0
    return int(amount.eval_term({'years':years}))


def check():
    data = json.loads((HERE/'inputs.json').read_text())
    out = measure()
    assert out['3']['strict']['status']=='MATCH'
    assert all(out[k]['strict']['status']=='REFUSED' for k in data if k!='3')
    assert out['235(1)']['flexible']['status']=='REFUSED'
    # Each text change must actually alter a verdict, not merely break parsing.
    for k,reader,old,new in [
            ('3',interpret_source,'18 years','19 years'),
            ('184','schedule','five consecutive','six consecutive'),
            ('184.01','schedule','6%','7%'),
            ('230(1.1)','schedule','eight weeks','nine weeks')]:
        text = data[k]['text']
        assert out[k]['strict' if k=='3' else 'schedule']['status']=='MATCH'
        changed = score(k,text.replace(old,new),reader)
        assert changed['status']=='MISMATCH'
        print(k,next(x for x in changed['outputs'] if x['observed']!=x['expected']))
    for k in ('184','184.01','230(1.1)'):
        source = data[k]['text']
        for altered in (source[:-1]+' unless exempt.',source.replace('(b)','(d)'),
                        source.replace('five consecutive','five nonconsecutive')):
            try:
                schedule(altered)
            except ValueError:
                continue
            raise AssertionError(altered)
    grid = list(cases('235(1)'))
    assert len(grid)==266 and all(manual_severance(f)==e for f,e in grid)
    errors = [(f,e,manual_severance(f,False)) for f,e in grid if manual_severance(f,False)!=e]
    assert len(errors)==133
    print('Manual severance matched all 266. Omitting just cause changed 133. First:',errors[0])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    check()
