"""Adversarial corpus: semantic structure.

Omitted and added conditions, swapped quantities, units, dates,
thresholds, deontic force, exceptions, and priority. Expected
outcomes are worked out by hand from the declared domains. A
verdict of VERIFIED is only ever expected where the two claims
agree on every admissible world in the stated domain.
"""
from semantica.kernel import check_equivalence, detect_conflicts
from semantica.parser import parse_expression as P
from semantica.sir import (Domain, Expr, date_domain, int_domain,
                           merge_domains)

AGE = int_domain("age", 0, 150)
AGE_CITIZEN = merge_domains(
    AGE, Domain(variables={"citizen": {"type": "bool",
                                        "values": [False, True]}}))
AGE_INCOME = merge_domains(
    AGE, int_domain("income", 0, 5000))


def test_omitted_condition_refuted():
    # Oracle: at age 18, not a citizen, the reference fails and
    # the candidate passes.
    r = check_equivalence(P("age >= 18 and citizen"), P("age >= 18"),
                          AGE_CITIZEN)
    assert r.state == "REFUTED"
    assert r.counterexample["citizen"] is False
    assert r.counterexample["age"] >= 18


def test_added_condition_refuted():
    r = check_equivalence(P("age >= 18"), P("age >= 18 and citizen"),
                          AGE_CITIZEN)
    assert r.state == "REFUTED"
    assert r.counterexample["citizen"] is False


def test_swapped_quantities_refuted():
    # Oracle: at age 18, income 3000, the reference holds and
    # the swapped candidate fails on age >= 3000.
    r = check_equivalence(P("age >= 18 and income >= 3000"),
                          P("age >= 3000 and income >= 18"), AGE_INCOME)
    assert r.state == "REFUTED"


def test_inclusive_vs_exclusive_threshold():
    # Oracle: age >= 18 and age > 17 coincide on integer ages;
    # age > 18 differs at 18.
    assert check_equivalence(P("age >= 18"), P("age > 17"), AGE).state \
        == "VERIFIED"
    r = check_equivalence(P("age >= 18"), P("age > 18"), AGE)
    assert r.state == "REFUTED"
    assert r.counterexample["age"] == 18


def test_money_units_convert_exactly():
    # Oracle: 3000 dollars is 300000 cents. A variable declared
    # in cents compares against both writings identically.
    cents = Domain(variables={"income": {
        "type": "int", "values": list(range(0, 400001, 1000)),
        "unit": "cents"}})
    ref = Expr.compare("income", ">=", 300000, unit="cents")
    cand = P("income >= 3000 dollars")
    assert check_equivalence(ref, cand, cents).state == "VERIFIED"


def test_wrong_unit_is_unsupported_not_compared():
    # Oracle: a comparison written in days against a variable
    # declared in years is a type error in this system, never a
    # silent numeric comparison.
    years = Domain(variables={"age": {
        "type": "int", "values": list(range(0, 151)), "unit": "years"}})
    cand = Expr.compare("age", ">=", 18, unit="days")
    r = check_equivalence(Expr.compare("age", ">=", 18, unit="years"),
                          cand, years)
    assert r.state == "UNSUPPORTED"


def test_dates_compare_by_calendar():
    # Oracle: on 2020 dates, d >= 2020-06-01 and d > 2020-05-31
    # pick out the same days; d >= 2020-06-02 drops June 1.
    dates = date_domain("d", "2020-01-01", "2020-12-31")
    ref = Expr.compare("d", ">=", "2020-06-01", unit="date")
    cand = Expr.compare("d", ">", "2020-05-31", unit="date")
    assert check_equivalence(ref, cand, dates).state == "VERIFIED"
    cand2 = Expr.compare("d", ">=", "2020-06-02", unit="date")
    r = check_equivalence(ref, cand2, dates)
    assert r.state == "REFUTED"
    assert r.counterexample["d"] == "2020-06-01"


def test_permission_is_not_obligation():
    # Oracle: must and may are different claims in this system
    # even with identical content; force is structure.
    ref = Expr.modal("obligation", P("age >= 18"))
    cand = Expr.modal("permission", P("age >= 18"))
    assert check_equivalence(ref, cand, AGE).state == "REFUTED"


def test_prohibition_is_not_absence_of_permission():
    # Oracle: must_not(p) carries prohibition force. not may(p)
    # is an unmodalized negation of a permission claim. The
    # kernel compares force structurally and refutes the pair;
    # the two are never silently equated.
    ref = Expr.modal("prohibition", Expr.var("citizen"))
    cand = Expr.not_(Expr.modal("permission", Expr.var("citizen")))
    assert check_equivalence(ref, cand, AGE_CITIZEN).state == "REFUTED"


def test_bare_candidate_against_modal_reference_refuted():
    # The shape behind the historical elector confusion at the
    # SIR level: dropping the source's force is a change of
    # claim, not a formatting choice.
    ref = Expr.modal("obligation", P("age >= 18"))
    assert check_equivalence(ref, P("age >= 18"), AGE).state == "REFUTED"


def test_conflicting_rules_flagged_without_priority():
    # Oracle: the two rules overlap at age 20, resident true,
    # and demand different outcomes there. With no declared
    # priority the pair is a conflict, full stop.
    rules = [
        ("general", P("age >= 18"), P("age >= 18")),
        ("residents", P("resident"), Expr.const(False)),
    ]
    domain = merge_domains(
        AGE, Domain(variables={"resident": {"type": "bool",
                                             "values": [False, True]}}))
    conflicts = detect_conflicts(rules, domain)
    assert len(conflicts) == 1
    name_a, name_b, witness = conflicts[0]
    assert {name_a, name_b} == {"general", "residents"}
    assert witness["resident"] is True and witness["age"] >= 18
