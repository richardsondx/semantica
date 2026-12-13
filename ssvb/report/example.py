"""Show one post-run challenge, chosen for its low disagreement rate."""
from pathlib import Path
import sys
import json
import itertools
from assurance.charts import panel, MINT, PEACH, LIGHT, center
from ssvb.verify import compile_rule, require


def render(root):
    rare = json.loads((root/'sensitivity.json').read_text())['rarest']
    uid = 'd75c590422634905fd1858f3'
    require(rare['id']==uid, 'Different sample')
    def lookup(path):
        rows = [row for row in map(json.loads,(root/path).read_text().splitlines()) if row['id']==uid]
        require(len(rows)==1,uid)
        return rows[0]
    case = lookup('sealed/inputs.jsonl')
    witness = lookup('predictions.jsonl')['witness']
    domain = dict(sorted(case['domain'].items()))
    a,b = [compile_rule(expr,domain)[2] for expr in [case['references'][0],case['candidate']]]
    require(a(witness) and not b(witness) and witness['day']==32, uid)
    f = panel('SSVB-1000   /   SYNTHETIC EXAMPLE','One flipped condition changes four outcomes',True)
    f.text(39,137,'Each square is one combination of eight facts. Orange marks a disagreement.',21,LIGHT)
    size = differences = 0
    for j,day in enumerate(domain['day']):
        x = 47 + j*187
        center(f,x+77,189,f'Day {day}',21,MINT if day in (32,34) else LIGHT,True)
        for i,values in enumerate(itertools.product(*(domain[k] for k in domain if k!='day'))):
            world = dict(zip([k for k in domain if k!='day'],values),day=day)
            changed = a(world)!=b(world)
            require(not changed or day in (32,34),uid)
            size += 1
            differences += changed
            f.rect(x+10*(i%16),209+10*(i//16),8,8,PEACH if changed else '#36565c',1.5)
            if changed:
                f.rect(x+10*(i%16)-2,207+10*(i//16),12,12,PEACH,3)
    require(size==1280 and differences==4,uid)
    f.text(40,419,'The rewrite changed “provisional” to “not provisional”.',24,weight=700)
    f.text(40,461,'Semantica found a case on day 32 where the rule says yes and the rewrite says no.',20,LIGHT)
    f.text(40,494,'The two answers agreed in 1,276 of the 1,280 combinations tested.',21,MINT,700)
    Path(__file__).with_name('example.svg').write_bytes(f.finish())


if __name__=='__main__':
    render(Path(sys.argv[1]))
