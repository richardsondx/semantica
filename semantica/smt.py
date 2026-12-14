"""Optional SMT backend (Z3), integrated with the kernel protocol.

The exhaustive kernel stays the authority: it is dependency-free
and decides by enumeration. This backend decides the same question
with a Z3 encoding, for domains too large to enumerate. Two guards
keep it honest:

- Every SAT witness is replayed through Expr.evaluate before it is
  believed. A witness that does not satisfy the assumptions or does
  not distinguish the two expressions is a backend failure, reported
  as UNSUPPORTED, never as a verdict.
- Certificates issued through this backend record the method, and
  verification re-runs the exhaustive kernel and requires the same
  state. A disagreement between the two backends is a soundness
  alarm, surfaced as UNSUPPORTED, never silently resolved.

Requires z3-solver (pip install semantica[smt]). Without it, every
function here raises SMTUnavailable.
"""
from __future__ import annotations

from .kernel import KernelResult, _modal_subterms, _split_modal
from .sir import Domain, Expr


class SMTUnavailable(RuntimeError):
    pass


def _z3():
    try:
        import z3
    except ImportError as e:
        raise SMTUnavailable(
            "z3-solver is not installed; the SMT backend is optional "
            "(pip install semantica[smt]). The exhaustive kernel "
            "needs no dependency.") from e
    return z3


_OPS = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b,
        "<=": lambda a, b: a <= b, "<": lambda a, b: a < b,
        "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def _term_to_z3(z3, term, ints, reals=None):
    """Encode an arithmetic term over the real sort: integer
    variables coerce, rational constants are exact, products
    of variables are nonlinear (Z3 may answer unknown, which
    the caller reports as UNSUPPORTED, never as a verdict)."""
    from fractions import Fraction
    if term.kind == "var":
        if reals and term.var in reals:
            return reals[term.var]
        return z3.ToReal(ints[term.var])
    if term.kind == "num":
        v = term.value
        if isinstance(v, Fraction):
            return z3.Q(v.numerator, v.denominator)
        return z3.RealVal(v)
    if term.kind == "arith":
        vals = [_term_to_z3(z3, a, ints, reals) for a in term.args]
        if term.value == "add":
            out = vals[0]
            for v in vals[1:]:
                out = out + v
            return out
        if term.value == "sub":
            return vals[0] - vals[1]
        if term.value == "mul":
            out = vals[0]
            for v in vals[1:]:
                out = out * v
            return out
        if term.value == "min":
            return z3.If(vals[0] <= vals[1], vals[0], vals[1])
        if term.value == "max":
            return z3.If(vals[0] >= vals[1], vals[0], vals[1])
    raise SMTUnavailable(f"term kind {term.kind} has no SMT encoding")


def _to_z3(z3, expr, ints, bools, dates, reals=None, enums=None):
    if expr.kind == "compare":
        from fractions import Fraction
        if expr.args:  # generalized term comparison
            return _OPS[expr.op](
                _term_to_z3(z3, expr.args[0], ints, reals),
                _term_to_z3(z3, expr.args[1], ints, reals))
        if enums and expr.var in enums and isinstance(expr.value, str):
            # An enum label encodes as its declared index.
            return _OPS[expr.op](ints[expr.var],
                                 enums[expr.var].index(expr.value))
        if expr.var in dates and isinstance(expr.value, str):
            import datetime as _dt
            v = _dt.date.fromisoformat(expr.value).toordinal()
            return _OPS[expr.op](ints[expr.var], v)
        if reals and expr.var in reals:
            # A plain comparison on a rational variable: the
            # variable is a Z3 Real, not an Int. (This branch
            # previously read ints[var] and raised KeyError.)
            if isinstance(expr.value, Fraction):
                rhs = z3.Q(expr.value.numerator, expr.value.denominator)
            else:
                rhs = z3.RealVal(expr.value)
            return _OPS[expr.op](reals[expr.var], rhs)
        if expr.var in bools:
            # A comparison on a boolean variable: equality only.
            if expr.op not in ("==", "!="):
                raise SMTUnavailable(
                    f"ordered comparison {expr.op} on boolean "
                    f"variable {expr.var} has no SMT encoding")
            return _OPS[expr.op](bools[expr.var],
                                 z3.BoolVal(bool(expr.value)))
        if isinstance(expr.value, Fraction):
            return _OPS[expr.op](z3.ToReal(ints[expr.var]),
                                 z3.Q(expr.value.numerator,
                                      expr.value.denominator))
        return _OPS[expr.op](ints[expr.var], expr.value)
    if expr.kind == "var":
        return bools[expr.var]
    if expr.kind == "const":
        return z3.BoolVal(bool(expr.value))
    if expr.kind == "and":
        return z3.And(*[_to_z3(z3, a, ints, bools, dates, reals, enums) for a in expr.args])
    if expr.kind == "or":
        return z3.Or(*[_to_z3(z3, a, ints, bools, dates, reals, enums) for a in expr.args])
    if expr.kind == "not":
        return z3.Not(_to_z3(z3, expr.args[0], ints, bools, dates, reals, enums))
    if expr.kind == "unless":
        base, exception = expr.args
        return z3.Or(_to_z3(z3, exception, ints, bools, dates, reals, enums),
                     _to_z3(z3, base, ints, bools, dates, reals, enums))
    if expr.kind == "modal":
        return _to_z3(z3, expr.args[0], ints, bools, dates, reals, enums)
    if expr.kind == "decide":
        args = expr.args
        out = _to_z3(z3, args[-1], ints, bools, dates, reals, enums)
        for i in range(len(args) - 3, -1, -2):
            out = z3.If(_to_z3(z3, args[i], ints, bools, dates, reals, enums),
                        _to_z3(z3, args[i + 1], ints, bools, dates, reals, enums), out)
        return out
    raise SMTUnavailable(f"expression kind {expr.kind} has no SMT encoding")


def check_equivalence_smt(reference: Expr, candidate: Expr, domain: Domain,
                          assumptions: list | None = None) -> KernelResult:
    """Decide equivalence with Z3, under the same contract as the
    exhaustive kernel (no spans or source audit: that stays with
    check_equivalence, which callers run for those guards)."""
    from .kernel import validate_operands
    assumptions = assumptions or []
    issue = validate_operands(domain, [("reference", reference), ("candidate", candidate)] +
                              [("assumption", a) for a in assumptions])
    if issue:
        return issue
    z3 = _z3()
    if any(len(spec["values"]) == 0
           for spec in domain.variables.values()):
        # No world exists, as in the exhaustive kernel. (The
        # bounds below would otherwise raise on min() of an
        # empty list. Prompt 1 campaign.)
        return KernelResult(
            "INCONSISTENT",
            ["a declared variable has no values; no world exists "
             "in the domain"])
    declared = set(domain.variables.keys())
    for e in (reference, candidate, *assumptions):
        extra = e.variables() - declared
        if extra:
            return KernelResult(
                "UNSUPPORTED",
                [f"expression uses undeclared variable(s): {sorted(extra)}"])
    ref_mode, ref_inner = _split_modal(reference)
    cand_mode, cand_inner = _split_modal(candidate)

    ints, bools, reals = {}, {}, {}
    dates = set()
    enums = {}
    for name, spec in domain.variables.items():
        if spec["type"] == "bool":
            bools[name] = z3.Bool(name)
        elif spec["type"] == "rational":
            reals[name] = z3.Real(name)
        else:
            ints[name] = z3.Int(name)
            if spec["type"] == "date":
                dates.add(name)
            if spec["type"] == "enum":
                enums[name] = list(spec["values"])
    bounds = []
    for name, var in ints.items():
        if name in enums:
            bounds += [var >= 0, var <= len(enums[name]) - 1]
            continue
        if name in dates:
            import datetime as _dt
            vals = domain.variables[name]["values"]
            lo = _dt.date.fromisoformat(min(vals)).toordinal()
            hi = _dt.date.fromisoformat(max(vals)).toordinal()
            bounds.append(z3.And(var >= lo, var <= hi))
            continue
        vals = domain.variables[name]["values"]
        bounds += [var >= min(vals), var <= max(vals)]
    for name, var in reals.items():
        from fractions import Fraction
        vals = domain.variables[name]["values"]
        lo, hi = min(vals), max(vals)
        bounds += [var >= z3.Q(lo.numerator, lo.denominator),
                   var <= z3.Q(hi.numerator, hi.denominator)]
    asm = [_to_z3(z3, a, ints, bools, dates, reals, enums) for a in assumptions]

    def _witness(m):
        witness = {}
        for name, var in reals.items():
            from fractions import Fraction
            v = m[var]
            if v is None:
                witness[name] = min(domain.variables[name]["values"])
            else:
                witness[name] = Fraction(v.numerator_as_long(),
                                         v.denominator_as_long())
        for name, var in ints.items():
            if name in enums:
                code = m[var].as_long() if m[var] is not None else 0
                witness[name] = enums[name][code]
            elif name in dates:
                import datetime as _dt
                ordinal = m[var].as_long() if m[var] is not None else \
                    _dt.date.fromisoformat(min(domain.variables[name]["values"])).toordinal()
                witness[name] = _dt.date.fromordinal(ordinal).isoformat()
            else:
                witness[name] = m[var].as_long() if m[var] is not None else min(domain.variables[name]["values"])
        for name, var in bools.items():
            witness[name] = bool(z3.is_true(m[var])) if m[var] is not None else False
        return witness

    def _in_declared_values(witness):
        return all(witness.get(name) in spec["values"]
                   for name, spec in domain.variables.items())

    s = z3.Solver()
    s.add(bounds + asm)
    if s.check() == z3.unsat:
        return KernelResult(
            "INCONSISTENT",
            ["declared assumptions admit no world in the domain; "
             "certifying from contradictory premises would be vacuous"])
    if ref_mode != cand_mode:
        # Root force mismatch. The exhaustive kernel refutes this
        # with the first admissible world as witness, and checks
        # assumption consistency first (above). Mirror both: a
        # REFUTED from this backend always carries an admissible
        # witness inside the declared values. (Prompt 1 campaign:
        # this path previously returned REFUTED with no witness,
        # and outranked the INCONSISTENT check.)
        witness = _witness(s.model())
        if _in_declared_values(witness) and \
                all(a.evaluate(witness) for a in assumptions):
            return KernelResult(
                "REFUTED",
                [f"deontic force differs: the reference is "
                 f"{ref_mode or 'unmodalized (a bare condition)'} and the "
                 f"candidate is "
                 f"{cand_mode or 'unmodalized (a bare condition)'}"],
                counterexample=witness)
        return KernelResult(
            "UNSUPPORTED",
            ["deontic force differs, and no admissible witness "
             "inside the declared values could be produced; "
             "no verdict is issued"])
    # Deontic force inside a compound claim is part of its meaning,
    # and the encoding below cannot see force: a modal node encodes
    # as its propositional content. The exhaustive kernel compares
    # the modal skeleton structurally and refutes a force mismatch.
    # Mirror that check here, before any encoding is trusted: a
    # pair whose contents agree and whose force differs must not
    # receive VERIFIED from this backend. (Prompt 1 campaign: this
    # check was absent, and the backend returned VERIFIED for
    # must(age >= 18) and may(citizen) against must(age >= 18) and
    # must_not(citizen), where the kernel returns REFUTED.)
    if _modal_subterms(ref_inner) != _modal_subterms(cand_inner):
        witness = _witness(s.model())
        if _in_declared_values(witness) and \
                all(a.evaluate(witness) for a in assumptions):
            return KernelResult(
                "REFUTED",
                ["deontic force differs inside the claim: the modal "
                 "subterms of the reference and the candidate do not "
                 "match in force and content"],
                counterexample=witness)
        return KernelResult(
            "UNSUPPORTED",
            ["deontic force differs inside the claim, and no "
             "admissible witness inside the declared values could "
             "be produced; no verdict is issued"])
    s.add(_to_z3(z3, ref_inner, ints, bools, dates, reals, enums)
          != _to_z3(z3, cand_inner, ints, bools, dates, reals, enums))
    if s.check() == z3.unsat:
        return KernelResult(
            "VERIFIED",
            ["SMT: no distinguishing world exists in the declared domain"])
    if s.check() != z3.sat:
        return KernelResult(
            "UNSUPPORTED",
            ["SMT backend could not decide the arithmetic "
             "comparison (nonlinear or otherwise undecided); "
             "no verdict is issued"])
    witness = _witness(s.model())
    # The solver reasons over the bounding interval of each
    # variable's declared values. On a domain whose values are not
    # contiguous, a model can name a value the domain does not
    # contain. Such a witness is not a world, and a REFUTED that
    # rests on it is false: the exhaustive kernel decides the same
    # pair from the declared values alone. (Prompt 1 campaign: on
    # values [0, 10], x >= 5 against x >= 10 drew REFUTED with
    # witness x = 5, where the kernel returns VERIFIED.)
    if not _in_declared_values(witness):
        return KernelResult(
            "UNSUPPORTED",
            ["SMT backend produced a witness outside the declared "
             "values; the backend's answer is not believed"])
    # Witness replay: the only reason to believe an SMT model is that
    # the expressions themselves, evaluated directly, agree it
    # distinguishes them under the assumptions.
    if not all(a.evaluate(witness) for a in assumptions) or \
            ref_inner.evaluate(witness) == cand_inner.evaluate(witness):
        return KernelResult(
            "UNSUPPORTED",
            ["SMT backend produced a witness that failed replay through "
             "Expr.evaluate; the backend's answer is not believed"])
    return KernelResult(
        "REFUTED",
        [f"SMT counterexample (replayed and confirmed): {witness}"],
        counterexample=witness)
