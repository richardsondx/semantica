"""Proof-producing second opinion for large-domain VERIFIED verdicts.

The exhaustive kernel is the authority on domains it can enumerate.
Above the enumeration limit, a VERIFIED verdict from the SMT
backend rests on a solver's unsatisfiability answer. This module
hardens that answer:

1. A second, independent solver (cvc5) must agree the difference
   query is unsatisfiable. Disagreement is a soundness alarm and
   the caller must not issue VERIFIED.
2. cvc5 runs with proof production on, and the proof object it
   returns is serialized and hashed (SHA-256). The certificate
   pins the hash, the solver name and version, and the format, so
   the proof artifact that justified the verdict cannot be swapped
   later without detection.

What this is not: an independent proof *checker*. Checking an
Alethe/cvc5 proof needs an external checker (carcara). When
carcara is on PATH, tools/check_proof.py runs it; otherwise the
artifact is produced and pinned, and the docs say plainly that
independent checking is the remaining step. Nothing here claims
otherwise.
"""
from __future__ import annotations

import hashlib

from .sir import Expr
from .smt import SMTUnavailable


def _term_to_cvc5(cvc5, tm, term: Expr, ints: dict):
    """Encode a linear integer arithmetic term for cvc5.
    Anything outside linear integer arithmetic (a product of
    two variables, a non-integral rational) raises
    SMTUnavailable: proof production declines rather than
    approximates."""
    from fractions import Fraction
    k = cvc5.Kind
    if term.kind == "var":
        return ints[term.var]
    if term.kind == "num":
        v = term.value
        if isinstance(v, Fraction):
            if v.denominator != 1:
                raise SMTUnavailable(
                    "non-integral rational in a term; cvc5 proof "
                    "production covers linear integer terms only")
            v = v.numerator
        return tm.mkInteger(v)
    if term.kind == "arith":
        vals = [_term_to_cvc5(cvc5, tm, a, ints) for a in term.args]
        if term.value == "add":
            return tm.mkTerm(k.ADD, *vals)
        if term.value == "sub":
            return tm.mkTerm(k.SUB, vals[0], vals[1])
        if term.value == "mul":
            if sum(1 for a in term.args if a.kind != "num") > 1:
                raise SMTUnavailable(
                    "a product of two variables is outside linear "
                    "integer proof production")
            return tm.mkTerm(k.MULT, *vals)
        if term.value == "min":
            return tm.mkTerm(k.ITE, tm.mkTerm(k.LEQ, vals[0], vals[1]),
                             vals[0], vals[1])
        if term.value == "max":
            return tm.mkTerm(k.ITE, tm.mkTerm(k.GEQ, vals[0], vals[1]),
                             vals[0], vals[1])
    raise SMTUnavailable(f"term kind {term.kind} has no cvc5 encoding")


def _to_cvc5(cvc5, tm, expr: Expr, ints: dict, bools: dict, enums=None):
    k = cvc5.Kind
    if expr.kind == "compare":
        from fractions import Fraction
        op = {">=": k.GEQ, ">": k.GT, "<=": k.LEQ, "<": k.LT,
              "==": k.EQUAL, "!=": k.DISTINCT}[expr.op]
        if expr.args:  # generalized term comparison
            return tm.mkTerm(op,
                             _term_to_cvc5(cvc5, tm, expr.args[0], ints),
                             _term_to_cvc5(cvc5, tm, expr.args[1], ints))
        if enums and expr.var in enums and isinstance(expr.value, str):
            # An enum label encodes as its declared index.
            return tm.mkTerm(op, ints[expr.var],
                             tm.mkInteger(enums[expr.var].index(expr.value)))
        x = ints[expr.var]
        if isinstance(expr.value, Fraction):
            v = tm.mkRational(expr.value.numerator, expr.value.denominator)
            x = tm.mkTerm(k.INT_TO_REAL, x)
        else:
            v = tm.mkInteger(expr.value)
        return tm.mkTerm(op, x, v)
    if expr.kind == "var":
        return bools[expr.var]
    if expr.kind == "const":
        return tm.mkBoolean(bool(expr.value))
    if expr.kind == "and":
        return tm.mkTerm(k.AND, *[_to_cvc5(cvc5, tm, a, ints, bools, enums)
                                   for a in expr.args])
    if expr.kind == "or":
        return tm.mkTerm(k.OR, *[_to_cvc5(cvc5, tm, a, ints, bools, enums)
                                  for a in expr.args])
    if expr.kind == "not":
        return tm.mkTerm(k.NOT, _to_cvc5(cvc5, tm, expr.args[0], ints, bools, enums))
    if expr.kind == "unless":
        base = _to_cvc5(cvc5, tm, expr.args[0], ints, bools, enums)
        exc = _to_cvc5(cvc5, tm, expr.args[1], ints, bools, enums)
        return tm.mkTerm(k.OR, exc, base)
    if expr.kind == "modal":
        return _to_cvc5(cvc5, tm, expr.args[0], ints, bools, enums)
    if expr.kind == "decide":
        args = expr.args
        out = _to_cvc5(cvc5, tm, args[-1], ints, bools, enums)
        for i in range(len(args) - 3, -1, -2):
            out = tm.mkTerm(k.ITE,
                            _to_cvc5(cvc5, tm, args[i], ints, bools, enums),
                            _to_cvc5(cvc5, tm, args[i + 1], ints, bools, enums), out)
        return out
    raise SMTUnavailable(f"expression kind {expr.kind} has no cvc5 encoding")


def unsat_proof(reference: Expr, candidate: Expr, domain,
                assumptions: list) -> dict | None:
    """Ask cvc5, with proof production, whether reference and
    candidate can differ on any admissible world.

    The proof query constrains each integer variable to the
    bounding interval of its declared values, so an UNSAT answer
    over the interval implies UNSAT over the declared values. A
    SAT answer may name a world outside the declared values; the
    caller decides what that means.

    Returns {"kind": "unsat", solver, format, sha256, proof} when
    cvc5 proves unsatisfiability, {"kind": "sat", "witness": ...}
    when it finds a differing world in the interval, and None when
    the two claims carry different deontic force (no UNSAT claim
    arises). Raises SMTUnavailable when cvc5 is not installed.
    """
    try:
        import cvc5
    except ImportError:
        raise SMTUnavailable(
            "cvc5 is not installed; proof production unavailable "
            "(pip install cvc5)")
    if any(spec.get("type") == "date" for spec in domain.variables.values()):
        raise SMTUnavailable("date variables are not supported in "
                             "proof production yet")
    if any(spec.get("type") not in ("int", "bool", "enum")
           for spec in domain.variables.values()):
        raise SMTUnavailable("only int, bool and enum variables "
                             "are supported in proof production yet")
    from .kernel import _modal_subterms, _split_modal
    rmode, rinner = _split_modal(reference)
    cmode, cinner = _split_modal(candidate)
    if rmode != cmode:
        return None  # force differs: REFUTED territory, no UNSAT claim
    if _modal_subterms(rinner) != _modal_subterms(cinner):
        # The cvc5 encoding, like the Z3 encoding, reads a modal
        # node as its content, so it cannot see force inside a
        # compound claim. A pair that differs only there is
        # REFUTED territory as well: no UNSAT claim arises, and
        # this proof must not be offered as agreement with a
        # VERIFIED verdict. (Prompt 1 campaign.)
        return None
    tm = cvc5.TermManager()
    slv = cvc5.Solver(tm)
    slv.setLogic("QF_LIA")
    slv.setOption("produce-proofs", "true")
    ints, bools, enums = {}, {}, {}
    for name, spec in domain.variables.items():
        if spec["type"] in ("int", "enum"):
            ints[name] = tm.mkConst(tm.getIntegerSort(), name)
            if spec["type"] == "enum":
                enums[name] = list(spec["values"])
                lo, hi = 0, len(spec["values"]) - 1
            else:
                lo, hi = min(spec["values"]), max(spec["values"])
            slv.assertFormula(tm.mkTerm(
                cvc5.Kind.AND,
                tm.mkTerm(cvc5.Kind.GEQ, ints[name], tm.mkInteger(lo)),
                tm.mkTerm(cvc5.Kind.LEQ, ints[name], tm.mkInteger(hi))))
        else:
            bools[name] = tm.mkConst(tm.getBooleanSort(), name)
    for a in assumptions:
        slv.assertFormula(_to_cvc5(cvc5, tm, a, ints, bools, enums))
    diff = tm.mkTerm(cvc5.Kind.DISTINCT,
                     _to_cvc5(cvc5, tm, rinner, ints, bools, enums),
                     _to_cvc5(cvc5, tm, cinner, ints, bools, enums))
    slv.assertFormula(diff)
    result = slv.checkSat()
    if result.isSat():
        witness = {}
        for name, const in ints.items():
            witness[name] = slv.getValue(const).getIntegerValue()
        for name, const in bools.items():
            witness[name] = slv.getValue(const).getBooleanValue()
        return {"kind": "sat", "witness": witness}
    if not result.isUnsat():
        raise SMTUnavailable("cvc5 returned neither sat nor unsat")
    proofs = slv.getProof()
    if not isinstance(proofs, (list, tuple)):
        proofs = [proofs]
    text = "\n".join(_serialize_proof(pr) for pr in proofs)
    return {
        "kind": "unsat",
        "solver": "cvc5",
        "format": "cvc5-proof-tree-canonical",
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "proof": text,
    }


def _serialize_proof(proof, depth: int = 0) -> str:
    """A canonical text form of a cvc5 proof tree: rule name, the
    proved term, the proof arguments, then children recursively.
    This is a serialization of the solver's proof object, not the
    Alethe interchange format; its role is to give the certificate
    a stable artifact to pin by hash."""
    if depth > 200:
        return "<proof too deep>"
    parts = [f"({proof.getRule()} {proof.getResult()}"]
    for arg in proof.getArguments():
        parts.append(f" {arg}")
    for child in proof.getChildren():
        parts.append(" " + _serialize_proof(child, depth + 1))
    parts.append(")")
    return "".join(parts)
