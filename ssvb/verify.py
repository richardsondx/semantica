"""Offline referee. Does not import Semantica or execute submitted code."""
import ast
from collections import Counter, defaultdict
import hashlib
import itertools
import json
import math
import operator
from pathlib import Path
import re
import sys

FAMILIES = ('limits','eligibility','exceptions','temporal','obligations',
            'permissions','references','competing','amendments','ambiguity')
OPS = {ast.Lt:operator.lt, ast.LtE:operator.le, ast.Eq:operator.eq, ast.NotEq:operator.ne,
       ast.Gt:operator.gt, ast.GtE:operator.ge}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def compile_rule(text, domain):
    """Restricted Python grammar with explicit semantics and structural fingerprint."""
    tree = ast.parse(text, mode='eval').body
    mode = 'plain'
    if isinstance(tree, ast.Call):
        require(isinstance(tree.func, ast.Name) and tree.func.id in ('must','may','must_not')
                and len(tree.args)==1 and not tree.keywords, text)
        mode, tree = tree.func.id, tree.args[0]

    def visit(n):
        if isinstance(n, ast.BoolOp):
            children = []
            def gather(item):
                if isinstance(item, ast.BoolOp) and type(item.op) == type(n.op):
                    for sub in item.values:
                        gather(sub)
                else:
                    children.append(visit(item))
            gather(n)
            fn = all if isinstance(n.op, ast.And) else any
            return (fn.__name__, tuple(sorted(c[0] for c in children))), lambda w: fn(c[1](w) for c in children)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            shape, child = visit(n.operand)
            return ('not',shape), lambda w: not child(w)
        if isinstance(n, ast.Name):
            require(type(domain[n.id][0]) is bool, text)
            return ('flag',), lambda w: w[n.id]
        if isinstance(n, ast.Compare) and len(n.ops)==1 and isinstance(n.left, ast.Name):
            k, value = n.left.id, n.comparators[0]
            require(type(domain[k][0]) is int and isinstance(value, ast.Constant)
                    and type(value.value) is int and value.value >= 0, text)
            op = OPS[type(n.ops[0])]
            return ('number',op.__name__), lambda w: op(w[k], value.value)
        raise ValueError(text)

    shape, run = visit(tree)
    return mode, shape, run


def fingerprint(bits, sizes):
    # Cofactor counts are invariant to variable names, order and numeric magnitude.
    groups = []
    stride = len(bits)
    for size in sizes:
        stride //= size
        buckets = [0]*size
        for i, bit in enumerate(bits):
            buckets[(i//stride)%size] += bit
        require(len(set(buckets)) > 1 or any(
            bits[i] != bits[i+stride] for i in range(len(bits)-stride)
            if (i//stride)%size < size-1), 'irrelevant dimension')
        groups.append(tuple(buckets))
    return tuple(sorted(groups))


def grade(rows, keys, predictions, banned, full=True):
    ids = [r['id'] for r in rows]
    require(ids and len(ids)==len(set(ids)) and
            all([item['id'] for item in group]==ids for group in [keys,predictions]),'missing/duplicate IDs')
    shapes, signatures, sources = set(),set(),set()
    results = []
    counts = defaultdict(Counter)
    for r,k,p in zip(rows,keys,predictions):
        uid, family, source = r['id'], r['family'], r['source']
        require(source and source not in banned and source not in sources, 'source overlap')
        sources.add(source)
        require(family in FAMILIES and r['origin'] in ('synthetic','external'),uid)
        domain = dict(sorted(r['domain'].items()))
        sizes = [len(v) for v in domain.values()]
        require(sizes and math.prod(sizes)<=8192 and all(len(v)>=2 and
                type(v[0]) in (int,bool) and all(type(x)==type(v[0]) for x in v)
                and sorted(set(v))==v for v in domain.values()), uid)
        worlds = [dict(zip(domain, vals)) for vals in itertools.product(*domain.values())]
        require(1<=len(r['references'])<=2,uid)
        rules = [compile_rule(t,domain) for t in r['references']+[r['candidate']]]
        tables = [[(m,fn(w)) for w in worlds] for m,_,fn in rules]
        mode,shape,_ = rules[0]
        require(shape not in shapes, 'repeated template')
        shapes.add(shape)
        sig = fingerprint([x[1] for x in tables[0]],sizes)
        require(sig not in signatures, 'repeated behavior')
        signatures.add(sig)
        require(k['mode']==mode and k['bits']==''.join(str(int(x[1])) for x in tables[0]),
                'independent translation mismatch '+uid)
        ambiguous = len(tables)==3 and tables[0]!=tables[1]
        expected = 'AMBIGUOUS' if ambiguous else ('VERIFIED' if tables[0]==tables[-1] else 'REFUTED')
        require(expected==k['label'],'label mismatch '+uid)
        state = p['state']
        valid = state==expected
        if valid and state in ('REFUTED','AMBIGUOUS'):
            witness = p.get('witness')
            valid = (isinstance(witness,dict) and witness.keys()==domain.keys() and
                     all(type(witness[key])==type(vals[0]) and witness[key] in vals for key,vals in domain.items()))
            if valid:
                i = worlds.index(witness)
                valid = tables[0][i]!=tables[1 if ambiguous else -1][i]
        if state=='VERIFIED' and p.get('witness') is not None:
            valid = False
        counts[family][expected]+=1
        nums = lambda s: set(re.findall(r'\b\d+\b',s))
        baseline = 'VERIFIED' if nums(r['references'][0])==nums(r['candidate']) else 'REFUTED'
        results.append(dict(id=uid,family=family,origin=r['origin'],expected=expected,state=state,
            witness=p.get('witness'),credit=int(valid and not ambiguous),
            correct_abstention=int(valid and ambiguous), false_verification=int(state=='VERIFIED' and not valid),
            false_refutation=int(state=='REFUTED' and not valid),number_match=int(expected==baseline)))
    if full:
        require(len(rows)==1000 and all(sum(counts[f].values())==100 for f in FAMILIES),'quotas')
        for label in ('VERIFIED','REFUTED'):
            require(sum(c[label] for c in counts.values())>=300 and
                    all(c[label] for c in counts.values() if c['AMBIGUOUS']<100),'balance')

    def summary(group):
        return dict(n=len(group),states=dict(Counter(x['state'] for x in group)),
                    labels=dict(Counter(x['expected'] for x in group)),
                    always_accept=sum(x['expected']=='VERIFIED' for x in group),always_decline=0,
                    **{key:sum(x[key] for x in group) for key in
                       ['credit','false_verification','false_refutation','correct_abstention','number_match']})
    return dict(total=summary(results),families={f:summary([x for x in results if x['family']==f])
                for f in counts}, origins={o:summary([x for x in results if x['origin']==o])
                for o in ['synthetic','external']},rows=results)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    root = Path(sys.argv[1])
    freeze = json.loads((root/'freeze.json').read_text())
    for name,h in freeze['files'].items():
        require(digest(Path(name))==h,name)
    paths = ['sealed/inputs.jsonl','sealed/keys.jsonl','predictions.jsonl']
    pins = json.loads((root/'sealed/hashes.json').read_text())
    require(digest(root/'sealed/hashes.json')==(root/'seal.sha256').read_text().strip(),'seal')
    require(digest(root/paths[-1])==(root/'predictions.sha256').read_text().strip(),'predictions')
    for path in paths[:2]:
        require(digest(root/path)==pins[Path(path).name],path)
    report = grade(*[[json.loads(line) for line in (root/p).read_text().splitlines()] for p in paths],
                   set(freeze['banned']))
    out = root/'score.json'
    if out.exists():
        require(json.loads(out.read_text())==report,'score drift')
    else:
        with out.open('x') as stream:
            json.dump(report,stream,indent=2,sort_keys=True)
    print(report['total'])
    if report['total']['credit']<750 or report['total']['false_verification']:
        raise SystemExit(1)
