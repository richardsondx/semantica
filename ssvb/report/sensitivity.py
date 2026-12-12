"""Post-run description of counterexample rarity. Does not affect the score."""
from collections import Counter
import itertools
import json
from pathlib import Path
import sys

from ssvb.verify import compile_rule, require


def describe(root):
    rows = json.loads((root/'score.json').read_text())['rows']
    cases = (root/'sealed/inputs.jsonl').read_text().splitlines()
    sources = (root/'sealed/sources.jsonl').read_text().splitlines()
    changes = []
    for row,inp,source in zip(rows,cases,sources,strict=True):
        if row['expected']!='REFUTED':
            continue
        case = json.loads(inp)
        spec = json.loads(source)
        require(case['id']==spec['id']==row['id'],'unaligned evidence')
        domain = dict(sorted(case['domain'].items()))
        mode,_,ref = compile_rule(case['references'][0],domain)
        proposed,_,candidate = compile_rule(case['candidate'],domain)
        size = different = 0
        for values in itertools.product(*domain.values()):
            world = dict(zip(domain,values))
            size += 1
            different += (mode!=proposed or ref(world)!=candidate(world))
        require(different>0,case['id'])
        changes.append(dict(id=case['id'],family=row['family'],edit=spec['proposal']['edit'],
                            worlds=size,different=different,credit=row['credit']))
    return dict(faults=len(changes),edits=dict(Counter(x['edit'] for x in changes)),
                single=sum(x['different']==1 for x in changes),
                at_most_one_percent=sum(x['different']*100<=x['worlds'] for x in changes),
                rarest=min(changes,key=lambda x:x['different']/x['worlds']),changes=changes)


if __name__=='__main__':
    path = Path(sys.argv[1])
    results = describe(path)
    with (path/'sensitivity.json').open('x') as out:
        json.dump(results,out,indent=2)
    print({k:v for k,v in results.items() if k!='changes'})
