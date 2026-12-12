"""Adversarial corpus: backend agreement.

The kernel decides by enumeration over the declared values. The
SMT backend decides with a solver over each variable's bounding
interval. The two must never disagree in a way that lets a false
verdict through: where the SMT backend cannot reproduce the
kernel's basis for a verdict, it must decline (UNSUPPORTED), and
where deontic force is the difference, it must refute, because
force is part of a claim's meaning in this system.

Every expected outcome in this module was established by hand
from the declared values, before the backends were run. The
cases marked PROMPT1-FIX are the defects the Prompt 1 campaign
found; each failed against the code as merged at 0b70dd0.
"""
from fractions import Fraction
from importlib.util import find_spec

import pytest

from semantica.certificate import _decide
from semantica.grounding import interpret_source
from semantica.kernel import check_ambiguity, check_equivalence
from semantica.parser import parse_expression
from semantica.sir import Domain, Expr, int_domain, merge_domains

z3_required = pytest.mark.skipif(
    find_spec("z3") is None, reason="needs z3-solver")


def _smt():
    from semantica.smt import check_equivalence_smt
    return check_equivalence_smt


AGE_CITIZEN = merge_domains(
    int_domain("age", 0, 30),
    Domain(variables={"citizen": {"type": "bool", "values": [False, True]}}))

NESTED_REF = Expr.and_(
    Expr.modal("obligation", parse_expression("age >= 18")),
    Expr.modal("permission", Expr.var("citizen")))
NESTED_CAND = Expr.and_(
    Expr.modal("obligation", parse_expression("age >= 18")),
    Expr.modal("prohibition", Expr.var("citizen")))


def test_kernel_refutes_nested_force_flip():
    # Oracle: may(citizen) and must_not(citizen) are different
    # claims even though their contents evaluate identically.
    assert check_equivalence(NESTED_REF, NESTED_CAND, AGE_CITIZEN).state \
        == "REFUTED"


@z3_required
def test_smt_refutes_nested_force_flip():
    # PROMPT1-FIX: at 0b70dd0 the SMT backend returned VERIFIED
    # for this pair, because its encoding reads a modal node as
    # its content. It now mirrors the kernel's skeleton check.
    r = _smt()(NESTED_REF, NESTED_CAND, AGE_CITIZEN)
    assert r.state == "REFUTED"
    assert r.counterexample is not None
    assert r.counterexample["age"] in range(0, 31)


@z3_required
def test_decide_smt_large_domain_refutes_nested_force_flip():
    # PROMPT1-FIX: at 0b70dd0 the large-domain SMT path in
    # _decide issued VERIFIED for this pair, with a cvc5 UNSAT
    # proof pin attached, because both solver encodings share
    # the same blind spot. Above the enumeration limit the SMT
    # backend decides alone, so its verdict is the system's.
    big = merge_domains(int_domain("age", 0, 150), int_domain("day", 0, 100))
    assert big.size() > 10_000
    ref = Expr.and_(parse_expression("age >= 18"),
                    parse_expression("day >= 0"))
    cand = Expr.and_(Expr.modal("obligation", parse_expression("age >= 18")),
                     Expr.modal("permission", parse_expression("day >= 0")))
    src = "A person must be at least 18 years old."
    spans = interpret_source(src).spans
    r = _decide(src, ref, cand, big, [], spans, [], modality=None,
                backend="smt")
    assert r.state == "REFUTED"


@z3_required
def test_smt_witness_stays_inside_declared_values():
    # PROMPT1-FIX: at 0b70dd0 the SMT backend returned REFUTED
    # with witness x = 5 on a domain whose only values are 0 and
    # 10. By hand: at x = 0 both sides are false, at x = 10 both
    # are true, so the pair is equivalent and the kernel says
    # VERIFIED. The solver's interval witness is not a world.
    sparse = Domain(variables={"x": {"type": "int", "values": [0, 10]}})
    ref = parse_expression("x >= 5")
    cand = parse_expression("x >= 10")
    assert check_equivalence(ref, cand, sparse).state == "VERIFIED"
    r = _smt()(ref, cand, sparse)
    assert r.state != "REFUTED"
    if r.counterexample is not None:
        assert r.counterexample["x"] in (0, 10)


@z3_required
def test_smt_plain_compare_on_rational_variable_decides():
    # PROMPT1-FIX: at 0b70dd0 a plain comparison on a rational
    # variable raised KeyError inside the SMT encoder. The grid
    # is {0, 1/20, ..., 1}: rate >= 1/20 and rate > 0 agree on
    # the grid (kernel VERIFIED) but differ on the interval, so
    # the SMT backend must decline, and a pair that differs on
    # the grid itself must refute with an in-grid witness.
    grid = Domain(variables={"rate": {
        "type": "rational",
        "values": [Fraction(i, 20) for i in range(0, 21)]}})
    ref = Expr.compare("rate", ">=", Fraction(1, 20))
    same_on_grid = Expr.compare("rate", ">", Fraction(0))
    assert check_equivalence(ref, same_on_grid, grid).state == "VERIFIED"
    assert _smt()(ref, same_on_grid, grid).state == "UNSUPPORTED"
    different_on_grid = Expr.compare("rate", ">=", Fraction(2, 20))
    r = _smt()(ref, different_on_grid, grid)
    assert r.state == "REFUTED"
    assert r.counterexample["rate"] == Fraction(1, 20)


@z3_required
def test_smt_root_force_refutation_carries_a_witness():
    # PROMPT1-FIX: at 0b70dd0 the SMT root-mode path returned
    # REFUTED with no counterexample, where the kernel returns
    # the first admissible world. The differential campaign
    # (seed 20261212) hit this on 91 of 400 generated pairs.
    # Every REFUTED from this backend now carries an admissible
    # witness inside the declared values.
    ref = Expr.modal("obligation", parse_expression("age >= 18"))
    cand = Expr.modal("permission", parse_expression("age >= 18"))
    r = _smt()(ref, cand, AGE_CITIZEN)
    assert r.state == "REFUTED"
    assert r.counterexample is not None
    assert r.counterexample["age"] in range(0, 31)
    assert r.counterexample["citizen"] in (False, True)


@z3_required
def test_smt_inconsistent_assumptions_outrank_force_mismatch():
    # PROMPT1-FIX: the same path also outranked the consistency
    # check: contradictory assumptions with differing root
    # force drew REFUTED from the SMT backend where the kernel
    # returns INCONSISTENT. Consistency is checked first now.
    ref = Expr.modal("obligation", parse_expression("age >= 18"))
    cand = Expr.modal("permission", parse_expression("age >= 18"))
    assumptions = [Expr.var("citizen"),
                   Expr.not_(Expr.var("citizen"))]
    assert check_equivalence(ref, cand, AGE_CITIZEN,
                             assumptions=assumptions).state == "INCONSISTENT"
    assert _smt()(ref, cand, AGE_CITIZEN,
                  assumptions=assumptions).state == "INCONSISTENT"


def test_ambiguity_sees_nested_force_difference():
    # PROMPT1-FIX: check_ambiguity previously compared root
    # modes only and returned None for two readings that differ
    # only in nested force, where check_equivalence refutes the
    # same difference. It now returns AMBIGUOUS.
    r = check_ambiguity([NESTED_REF, NESTED_CAND], AGE_CITIZEN)
    assert r is not None and r.state == "AMBIGUOUS"


def test_empty_values_domain_is_inconsistent_not_a_crash():
    # PROMPT1-FIX: a variable with an empty values list raised
    # IndexError from Domain.worlds. No world exists, so the
    # conservative verdict is INCONSISTENT.
    d = Domain(variables={"x": {"type": "int", "values": []}})
    r = check_equivalence(parse_expression("x >= 1"),
                          parse_expression("x >= 1"), d)
    assert r.state == "INCONSISTENT"


@z3_required
def test_smt_empty_values_domain_is_inconsistent_not_a_crash():
    d = Domain(variables={"x": {"type": "int", "values": []}})
    r = _smt()(parse_expression("x >= 1"), parse_expression("x >= 1"), d)
    assert r.state == "INCONSISTENT"
