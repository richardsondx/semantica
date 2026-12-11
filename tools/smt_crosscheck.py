#!/usr/bin/env python3
"""Cross-check the exhaustive kernel against a Z3 SMT encoding.

The kernel stays the authority (pure stdlib, exhaustive over the
declared finite domain). This tool is a second, independent route to
the same verdicts: each SIR expression is translated to Z3, and for
every benchmark faithful/mutation pair and a set of generated
expression pairs, the SMT verdict must agree with the kernel's.
Every SMT counterexample witness is replayed through Expr.evaluate
before it is believed: a witness that does not actually distinguish
the expressions fails the run.

Requires z3-solver (pip install z3-solver). Not used by the package
itself, which remains dependency-free.

Usage: python tools/smt_crosscheck.py
"""
import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import z3
except ImportError:
    print("z3-solver is not installed; cross-check skipped (pip install z3-solver)")
    raise SystemExit(0)

from semantica.certificate import build_certificate  # noqa: E402
from semantica.grounding import interpret_source  # noqa: E402
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_model_text  # noqa: E402
from semantica.sir import Expr  # noqa: E402

OPS = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b,
       "<=": lambda a, b: a <= b, "<": lambda a, b: a < b,
       "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def to_z3(expr, ints, bools):
    if expr.kind == "compare":
        return OPS[expr.op](ints[expr.var], expr.value)
    if expr.kind == "var":
        return bools[expr.var]
    if expr.kind == "const":
        return z3.BoolVal(bool(expr.value))
    if expr.kind == "and":
        return z3.And(*[to_z3(a, ints, bools) for a in expr.args])
    if expr.kind == "or":
        return z3.Or(*[to_z3(a, ints, bools) for a in expr.args])
    if expr.kind == "not":
        return z3.Not(to_z3(expr.args[0], ints, bools))
    if expr.kind == "modal":
        return to_z3(expr.args[0], ints, bools)
    if expr.kind == "unless":
        return z3.Or(to_z3(expr.args[1], ints, bools),
                     to_z3(expr.args[0], ints, bools))
    raise ValueError(expr.kind)


def smt_verdict(ref, cand, domain):
    ints, bools = {}, {}
    for name, spec in domain.variables.items():
        if spec["type"] == "bool":
            bools[name] = z3.Bool(name)
        else:
            ints[name] = z3.Int(name)
    s = z3.Solver()
    for name, var in ints.items():
        vals = domain.variables[name]["values"]
        s.add(var >= min(vals), var <= max(vals))
    s.add(to_z3(ref, ints, bools) != to_z3(cand, ints, bools))
    if s.check() == z3.unsat:
        return "VERIFIED", None
    m = s.model()
    witness = {}
    for name in ints:
        witness[name] = m[ints[name]].as_long()
    for name in bools:
        witness[name] = bool(z3.is_true(m[bools[name]]))
    return "REFUTED", witness


def crosscheck(ref, cand, domain, label, failures, modality=None):
    if modality:
        from semantica.sir import Expr as _E
        ref = _E.modal(modality, ref)
    kernel = check_equivalence(ref, cand, domain, [])
    smt_state, witness = smt_verdict(ref, cand, domain)
    if kernel.state in ("VERIFIED", "REFUTED") and kernel.state != smt_state:
        failures.append(f"{label}: kernel {kernel.state} vs SMT {smt_state}")
        return
    if smt_state == "REFUTED":
        if ref.evaluate(witness) == cand.evaluate(witness):
            failures.append(f"{label}: SMT witness does not distinguish "
                            "after replay through Expr.evaluate")
        if kernel.state == "REFUTED" and \
                ref.evaluate(kernel.counterexample) == cand.evaluate(kernel.counterexample):
            failures.append(f"{label}: kernel witness fails replay")


def main():
    failures, checked = [], 0
    corpus = json.loads(Path("benchmark/corpus.json").read_text())
    for entry in corpus["entries"]:
        if entry["expected_grounding"] == "UNSUPPORTED":
            continue
        interp = interpret_source(entry["text"])
        for model in [entry["faithful_model"]] + entry.get("mutations", []):
            crosscheck(interp.expr, parse_model_text(model), interp.domain,
                       f"{entry['id']}:{model}", failures,
                       modality=interp.modality)
            checked += 1
    rng = random.Random(20261211)
    domain_vars = {"age": list(range(0, 151))}
    from semantica.sir import Domain, int_domain, merge_domains
    domain = merge_domains(int_domain("age", 0, 150), Domain(variables={
        "parent": {"type": "bool", "values": [False, True]}}))

    def rand_expr(d=0):
        if d > 2 or rng.random() < 0.4:
            return rng.choice([
                Expr.compare("age", rng.choice([">=", ">", "<=", "<"]),
                             rng.randrange(0, 151)),
                Expr.var("parent"), Expr.const(rng.random() < 0.5)])
        op = rng.choice(["and", "or", "not"])
        if op == "not":
            return Expr.not_(rand_expr(d + 1))
        return getattr(Expr, op + "_")(rand_expr(d + 1), rand_expr(d + 1))

    for i in range(60):
        crosscheck(rand_expr(), rand_expr(), domain, f"random-{i}", failures)
        checked += 1
    print(f"SMT cross-check: {checked} pairs checked, {len(failures)} disagreements")
    for f in failures:
        print("FAIL", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
