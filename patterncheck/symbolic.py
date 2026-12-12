"""Post-run symbolic audit of the authored labels, independent of Semantica."""
import ast
import z3
from .referee import cases, require


def translate(text, variables):
    def rec(node):
        if isinstance(node,ast.Name):
            return variables[node.id]
        if isinstance(node,ast.Constant):
            return z3.IntVal(node.value)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.Not):
            return z3.Not(rec(node.operand))
        if isinstance(node,ast.BoolOp):
            return (z3.And if isinstance(node.op,ast.And) else z3.Or)(*[rec(x) for x in node.values])
        if isinstance(node,ast.Call) and node.func.id in ('min','max'):
            a,b = map(rec,node.args)
            return z3.If(a<b if node.func.id=='min' else a>b,a,b)
        if isinstance(node,ast.Compare) and len(node.ops)==1:
            a,b = rec(node.left),rec(node.comparators[0])
            return {ast.Lt:a<b,ast.LtE:a<=b,ast.Gt:a>b,ast.GtE:a>=b,ast.Eq:a==b}[type(node.ops[0])]
        if isinstance(node,ast.BinOp):
            a,b = rec(node.left),rec(node.right)
            if isinstance(node.op,ast.Div):
                require(isinstance(node.right,ast.Constant) and node.right.value>0,'denominator')
                return z3.ToReal(a)/b
            return {ast.Add:a+b,ast.Sub:a-b,ast.Mult:a*b}[type(node.op)]
        raise ValueError(text)
    return rec(ast.parse(text,mode='eval').body)


if __name__=='__main__':
    print('Z3',z3.get_version_string())
    for label,texts,names,*_ in cases():
        variables = {name:z3.Int(name) for name in names}
        a,b,c = [translate(t,variables) for t in texts]
        solver = z3.Solver()
        solver.set(timeout=5000)
        solver.add(*(x>=0 for x in variables.values()))
        rewrite = solver.check(a!=b)
        fault = solver.check(a!=c)
        print(label,rewrite,fault)
        require(rewrite==z3.unsat and fault==z3.sat,label)
