"""Cross-provision priority and definition scope: general
machinery tested on invented paraphrase provisions that
appear in no benchmark."""
import copy

import pytest

from semantica.certificate import (build_certificate,
                                   verify_certificate)
from semantica.priority import make_priority_record
from semantica.context import ContextSection, StatutoryContext
from semantica.definitions import (DefinitionBinding,
                                   apply_definitions,
                                   bindings_in_scope)
from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.priority import (PriorityLink,
                                parse_priority_header,
                                resolve_priority)  # noqa: F401
from semantica.sir import Domain

DOMAIN = Domain.from_json({"variables": {
    n: {"type": "bool", "values": [False, True]}
    for n in ("licensed", "inspected", "fee_paid",
              "hazard_present")}})


def test_header_recognition_is_pure_syntax():
    assert parse_priority_header(
        "Subject to section 9, a clerk may issue a permit "
        "when the fee is paid.") == (
            "subject_to", "section 9",
            "a clerk may issue a permit when the fee is paid.")
    rel, target, _ = parse_priority_header(
        "Notwithstanding any other provision of this Part, "
        "the ban applies.")
    assert rel == "notwithstanding"
    assert target == "any other provision of this Part"
    rel, _, _ = parse_priority_header(
        "Despite section 4, the ban applies.")
    assert rel == "notwithstanding"
    assert parse_priority_header(
        "A clerk may issue a permit.") is None


def test_subject_to_target_governs_where_its_guard_holds():
    self_e = parse_model_text("fee_paid")
    target_e = parse_model_text("inspected ∧ licensed")
    resolved = resolve_priority(
        "subject_to", self_e, parse_model_text("fee_paid"),
        target_e, parse_model_text("hazard_present"))
    from semantica.sir import Expr
    expected = Expr.decide(
        [(parse_model_text("hazard_present"),
          parse_model_text("inspected ∧ licensed"))],
        parse_model_text("fee_paid"))
    r = check_equivalence(resolved, expected, DOMAIN)
    assert r.state == "VERIFIED"


def test_notwithstanding_self_governs_where_its_guard_holds():
    resolved = resolve_priority(
        "notwithstanding", parse_model_text("licensed"),
        parse_model_text("licensed"),
        parse_model_text("fee_paid"),
        parse_model_text("fee_paid"))
    from semantica.sir import Expr
    expected = Expr.decide(
        [(parse_model_text("licensed"),
          parse_model_text("licensed"))],
        parse_model_text("fee_paid"))
    r = check_equivalence(resolved, expected, DOMAIN)
    assert r.state == "VERIFIED"


def test_priority_record_replays_in_a_certificate():
    src = "A person must be at least 18 years old."
    interp = interpret_source(src)
    domain = interp.domain
    link = PriorityLink(provision="permit-rule",
                        relation="subject_to",
                        target="section 9")
    rec = make_priority_record(
        link, parse_model_text("fee_paid"),
        parse_model_text("fee_paid"),
        parse_model_text("inspected"),
        parse_model_text("hazard_present"))
    cert = build_certificate(
        src, interp, interp.expr, str(interp.expr),
        created_by="test", priority_resolution=rec)
    ok, problems = verify_certificate(cert)
    assert ok, problems
    bad = copy.deepcopy(cert)
    bad["priority_resolution"]["relation"] = "notwithstanding"
    from semantica.certificate import certificate_id
    bad["certificate_id"] = certificate_id(bad)
    ok, problems = verify_certificate(bad)
    assert not ok and any("priority" in p for p in problems)


def _ctx_with_definitions():
    return StatutoryContext(
        primary=ContextSection(
            id="harbour-act-s1",
            text="In this Act, vessel includes a raft.",
            uri="", role="primary"),
        definitions=[
            DefinitionBinding(term="vessel",
                              definition="motorized",
                              scope="act"),
            DefinitionBinding(term="harbour",
                              definition="fee_paid",
                              scope="part", scope_id="part-2"),
            DefinitionBinding(term="berth",
                              definition="inspected",
                              scope="section", scope_id="s-7"),
        ])


def test_definition_scope_boundaries():
    bindings = _ctx_with_definitions().definitions
    in_p2 = bindings_in_scope(bindings, part_id="part-2",
                              section_id="s-9")
    assert [b.term for b in in_p2] == ["vessel", "harbour"]
    in_s7 = bindings_in_scope(bindings, part_id="part-3",
                              section_id="s-7")
    assert [b.term for b in in_s7] == ["vessel", "berth"]
    out = bindings_in_scope(bindings, part_id="part-3",
                            section_id="s-8")
    assert [b.term for b in out] == ["vessel"]


def test_definition_substitution_only_where_in_scope():
    domain = Domain.from_json({"variables": {
        n: {"type": "bool", "values": [False, True]}
        for n in ("vessel", "motorized", "fee_paid")}})
    bindings = _ctx_with_definitions().definitions
    expr = parse_model_text("vessel ∧ fee_paid")
    in_scope = apply_definitions(
        expr, bindings_in_scope(bindings, part_id="part-2"))
    r = check_equivalence(
        in_scope, parse_model_text("motorized ∧ fee_paid"),
        domain)
    assert r.state == "VERIFIED"


def test_tampered_definition_fails_context_validation():
    ctx = _ctx_with_definitions()
    assert ctx.validation_problems() == []
    data = ctx.to_json()
    data["definitions"][0]["definition"] = "inspected"
    bad = StatutoryContext.from_json(data)
    assert bad.validation_problems() != []
    # Round trip keeps the bindings themselves.
    again = StatutoryContext.from_json(ctx.to_json())
    assert [b.term for b in again.definitions] == [
        "vessel", "harbour", "berth"]
