"""Retain all verdicts and validate witnesses against independent truth tables."""
import json
import re
import sys
from .referee import HERE, cases, require
from ssvb.predict import predict
from semantica.parser import parse_model_text


def measure():
    rows = []
    for label,texts,names,worlds,tables,shapes in cases():
        checks = []
        for text,table in zip(texts,tables):
            try:
                expr = parse_model_text(text)
                checks.append(sum(expr.evaluate(w) is not bit for w,bit in zip(worlds,table)))
            except Exception as exc:
                checks.append(type(exc).__name__)
        for j,state in enumerate(['VERIFIED','REFUTED'],1):
            x = predict(dict(id=label,domain={n:list(range(7)) for n in names},
                             references=texts[:1],candidate=texts[j]))
            witness = x['witness']
            valid = x['state']==state and checks[0]==checks[j]==0
            if state=='REFUTED':
                valid = valid and witness in worlds and all(type(v) is int for v in witness.values())
                if valid:
                    i = worlds.index(witness)
                    valid = tables[0][i]!=tables[j][i]
            else:
                valid = valid and witness is None
            numbers = lambda t:set(re.findall(r'\b\d+\b',t))
            baseline = 'VERIFIED' if numbers(texts[0])==numbers(texts[j]) else 'REFUTED'
            rows.append(dict(**x,expected=state,credit=bool(valid),baseline=baseline,
                             profiles=dict(zip(names,shapes)),worlds=len(worlds),
                             reference_errors=checks[0],candidate_errors=checks[j],
                             different=sum(a!=b for a,b in zip(tables[0],tables[j]))))
    total = dict(credit=sum(r['credit'] for r in rows),
                 pairs=sum(a['credit'] and b['credit'] for a,b in zip(rows[::2],rows[1::2])),
                 false_verifications=sum(r['state']=='VERIFIED' and not r['credit'] for r in rows),
                 baseline=sum(r['baseline']==r['expected'] for r in rows),
                 worlds=sum(r['worlds'] for r in rows[::2]))
    total['pass'] = total['credit']>=24 and total['pairs']>=12 and not total['false_verifications']
    return dict(total=total,rows=rows)


if __name__=='__main__':
    report = measure()
    file = HERE/'first.json'
    if sys.argv[1:]==['--first']:
        with file.open('x') as out:
            json.dump(report,out,indent=2)
            out.write('\n')
    else:
        require(report==json.loads(file.read_text()), 'result drift')
    print(report['total'])
    for r in report['rows']:
        if not r['credit']:
            print(r['id'],r['state'],r['expected'],r['reference_errors'],r['candidate_errors'])
