"""Adversarial corpus: logical structure.

Expected outcomes come from truth tables worked by hand. The
fragment has no implication arrow and no quantifiers: text that
uses them must fail to parse, and implication is expressed as
(not a) or b, where direction is testable.
"""
import pytest

from semantica.kernel import check_equivalence
from semantica.parser import parse_expression
from semantica.sir import Domain, Expr, SIRerror

BOOLS = Domain(variables={
    "a": {"type": "bool", "values": [False, True]},
    "b": {"type": "bool", "values": [False, True]},
    "c": {"type": "bool", "values": [False, True]},
})


def verdict(ref, cand, domain=BOOLS, assumptions=None):
    return check_equivalence(ref, cand, domain,
                             assumptions=assumptions).state


def P(text):
    return parse_expression(text)


def test_negation_scope():
    # Oracle (De Morgan): not (a and b) is (not a) or (not b),
    # and differs from (not a) and (not b) at a true, b false.
    assert verdict(P("not (a and b)"), P("(not a) or (not b)")) == "VERIFIED"
    ref, cand = P("not (a and b)"), P("(not a) and (not b)")
    r = check_equivalence(ref, cand, BOOLS)
    assert r.state == "REFUTED"
    # Either distinguishing world is a valid witness: exactly one
    # of a, b true. Check the witness really distinguishes.
    ce = r.counterexample
    assert ce["a"] != ce["b"]
    assert ref.evaluate(ce) != cand.evaluate(ce)


def test_double_negation():
    assert verdict(P("not not a"), P("a")) == "VERIFIED"


def test_implication_direction():
    # Oracle: a -> b is (not a) or b. The converse differs at
    # a false, b true.
    assert verdict(P("(not a) or b"), P("(not a) or b")) == "VERIFIED"
    r = check_equivalence(P("(not a) or b"), P("(not b) or a"), BOOLS)
    assert r.state == "REFUTED"
    assert r.counterexample["a"] is False and r.counterexample["b"] is True


def test_implication_arrow_refused():
    # No implication token exists in the fragment.
    with pytest.raises(SIRerror):
        parse_expression("a -> b")
    with pytest.raises(SIRerror):
        parse_expression("a implies b")


def test_quantifier_text_refused():
    with pytest.raises(SIRerror):
        parse_expression("for all persons, age >= 18")


def test_vacuous_truth_blocked_by_inconsistent_assumptions():
    # Oracle: from contradictory assumptions anything follows,
    # so the kernel must refuse to certify: INCONSISTENT.
    assumptions = [P("a"), P("not a")]
    assert verdict(P("b"), P("not b"), assumptions=assumptions) \
        == "INCONSISTENT"


def test_operator_precedence():
    # Oracle: and binds tighter than or. a or (b and c) differs
    # from (a or b) and c at a true, c false.
    assert verdict(P("a or b and c"), P("a or (b and c)")) == "VERIFIED"
    r = check_equivalence(P("a or b and c"), P("(a or b) and c"), BOOLS)
    assert r.state == "REFUTED"
    assert r.counterexample["a"] is True and r.counterexample["c"] is False


def test_unless_is_suspension_not_override():
    # Oracle: (p unless e) is true whenever e holds, else p.
    # That is exactly p or e.
    assert verdict(P("(a unless b)"), P("a or b")) == "VERIFIED"


def test_decide_is_override_not_suspension():
    # Oracle: a decision list with guard b, outcome false, and
    # default a gives false when b holds. (a unless b) gives
    # true there. The two differ at b true.
    ref = Expr.unless_(Expr.var("a"), Expr.var("b"))
    cand = Expr.decide([(Expr.var("b"), Expr.const(False))], Expr.var("a"))
    r = check_equivalence(ref, cand, BOOLS)
    assert r.state == "REFUTED"
    assert r.counterexample["b"] is True


def test_conditional_branch_swap_detected():
    # Oracle: decide [(a, b), (true, c)] vs the swapped list
    # differ where both guards hold and b and c differ.
    first = Expr.decide([(Expr.var("a"), Expr.var("b")),
                         (Expr.const(True), Expr.var("c"))], Expr.const(False))
    swapped = Expr.decide([(Expr.const(True), Expr.var("c")),
                           (Expr.var("a"), Expr.var("b"))], Expr.const(False))
    r = check_equivalence(first, swapped, BOOLS)
    assert r.state == "REFUTED"
