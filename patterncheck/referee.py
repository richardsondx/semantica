"""Evaluate the fixed grammar without importing the system under test."""
import ast
from fractions import Fraction
import hashlib
import math
from itertools import product, permutations
import json
import operator as op
from pathlib import Path

HERE = Path(__file__).parent
OPS = {ast.Add:op.add, ast.Sub:op.sub, ast.Mult:op.mul, ast.Div:lambda x,y:Fraction(x,y),
       ast.Lt:op.lt, ast.LtE:op.le, ast.Gt:op.gt, ast.GtE:op.ge, ast.Eq:op.eq}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compile_expr(text):
    names = set()

    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:
            return lambda w:node.value
        if isinstance(node,ast.Name):
            names.add(node.id)
            return lambda w:w[node.id]
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords:
            fn = {'min':min,'max':max}[node.func.id]
            a,b = map(visit,node.args)
            return lambda w:fn(a(w),b(w))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.Not):
            inner = visit(node.operand)
            return lambda w:not inner(w)
        if isinstance(node,ast.BoolOp):
            fn = all if isinstance(node.op,ast.And) else any
            terms = list(map(visit,node.values))
            return lambda w:fn(term(w) for term in terms)
        if isinstance(node,ast.Compare) and len(node.ops)==1:
            fn = OPS[type(node.ops[0])]
            a,b = visit(node.left),visit(node.comparators[0])
        elif isinstance(node,ast.BinOp):
            fn = OPS[type(node.op)]
            a,b = visit(node.left),visit(node.right)
        else:
            raise ValueError(text)
        return lambda w:fn(a(w),b(w))

    return visit(ast.parse(text,mode='eval').body), sorted(names)


def profiles(bits,sizes):
    stride = len(bits)
    counts = []
    for size in sizes:
        stride //= size
        groups = {''.join(bits[j:j+stride] for j in range(i*stride,len(bits),size*stride))
                  for i in range(size)}
        counts.append(len(groups))
    require(stride==1 and len(bits)==math.prod(sizes),'grid length')
    return counts


def original(folder):
    files = ['inputs.jsonl','keys.jsonl']
    pin = folder/'hashes.json'
    require(hashlib.sha256(pin.read_bytes()).hexdigest()=='e952392303b6f1fedb242768ba774e429917adc7247c48753d049e04d99514f7','seal')
    for name in files:
        require(hashlib.sha256((folder/name).read_bytes()).hexdigest()==json.loads(pin.read_text())[name],name)
    ids = set()
    for row,key in zip(*(map(json.loads,(folder/name).read_text().splitlines()) for name in files),strict=True):
        require(row['id']==key['id'], 'alignment')
        ids.add(row['id'])
        sizes = [len(row['domain'][k]) for k in sorted(row['domain'])]
        require(max(profiles(key['bits'],sizes))==2,row['id'])
    require(len(ids)==1000,'old sample')
    return len(ids)


def cases():
    seen = set()
    lines = (HERE/'cases.tsv').read_text().splitlines()
    require(len(lines)==16,'sample size')
    for line in lines:
        label,ref,equal,fault = line.split('\t')
        texts = [ref,equal,fault]
        functions = [compile_expr(t) for t in texts]
        names = functions[0][1]
        grid = list(product(range(7),repeat=len(names)))
        worlds = [dict(zip(names,g)) for g in grid]
        tables = [[f(w) for w in worlds] for f,_ in functions]
        require(tables[0]==tables[1] and tables[0]!=tables[2],label)
        bits = ''.join(str(int(x)) for x in tables[0])
        shapes = profiles(bits,[7]*len(names))
        require(len(names)>=2 and min(shapes)>=2 and max(shapes)>=3,label)
        lookup = dict(zip(grid,tables[0]))
        fingerprint = min(bytes(lookup[tuple(g[i] for i in perm)] for g in grid)
                          for perm in permutations(range(len(names))))
        require(fingerprint not in seen,'duplicate '+label)
        seen.add(fingerprint)
        yield label,texts,names,worlds,tables,shapes


if __name__=='__main__':
    import sys
    print('Original tables checked:', original(Path(sys.argv[1])))
    for label,_,_,_,_,shapes in cases():
        print(label,shapes)
