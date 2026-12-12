"""Finite enum variables: labels, domains, backends.

An enum variable takes string labels from a declared finite
list. Labels compare by equality only. The kernel enumerates
labels directly; the SMT backend encodes a label by its
declared index and translates witnesses back.
"""
import pytest

from semantica.agency import (agency_domain, direct_employer_act,
                              employer_linked_involuntary_loss,
                              RIZZO_WORLD)
from semantica.kernel import check_ambiguity, check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Expr, SIRerror, enum_domain, merge_domains
from semantica.smt import check_equivalence_smt


def test_label_parses_and_round_trips():
    e = parse_model_text("direct_agent = #employer")
    assert e == Expr.compare("direct_agent", "==", "employer")
    assert parse_model_text(str(e)) == e
    assert Expr.from_json(e.to_json()) == e


def test_label_ordering_is_refused():
    with pytest.raises(SIRerror):
        parse_model_text("direct_agent > #employer")
    bad = Expr.compare("direct_agent", ">", "employer")
    with pytest.raises(SIRerror):
        bad.evaluate({"direct_agent": "employer"})


def test_rizzo_world_distinguishes_the_readings():
    onca = direct_employer_act()
    scc = employer_linked_involuntary_loss()
    assert onca.evaluate(RIZZO_WORLD) is False
    assert scc.evaluate(RIZZO_WORLD) is True


def test_bare_readings_are_ambiguous():
    dom = agency_domain()
    amb = check_ambiguity([direct_employer_act(),
                           employer_linked_involuntary_loss()],
                          dom, [])
    assert amb is not None and amb.state == "AMBIGUOUS"
    w = amb.counterexample
    assert direct_employer_act().evaluate(w) != \
        employer_linked_involuntary_loss().evaluate(w)


def test_rizzo_scenario_refutes_equivalence_with_exact_witness():
    dom = agency_domain()
    scenario = [Expr.compare("termination_cause", "==",
                             "bankruptcy_order"),
                Expr.compare("direct_agent", "==",
                             "trustee_or_court")]
    r = check_equivalence(direct_employer_act(),
                          employer_linked_involuntary_loss(),
                          dom, scenario)
    assert r.state == "REFUTED"
    assert r.counterexample == RIZZO_WORLD


def test_smt_agrees_on_enums():
    dom = agency_domain()
    a = employer_linked_involuntary_loss()
    assert check_equivalence_smt(a, a, dom).state == "VERIFIED"
    r = check_equivalence_smt(direct_employer_act(), a, dom)
    assert r.state == "REFUTED"
    assert set(r.counterexample) == {"termination_cause",
                                     "direct_agent"}
    assert isinstance(r.counterexample["termination_cause"], str)


def test_enum_domain_json_round_trip():
    dom = merge_domains(enum_domain("c", ["a", "b"]),
                        enum_domain("d", ["x"]))
    from semantica.sir import Domain
    assert Domain.from_json(dom.to_json()).variables == \
        dom.variables
