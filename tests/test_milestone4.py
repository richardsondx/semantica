"""Milestone 4: compositional grounding, span-pinned, with
first-class Opaque clauses and EN/FR triangulation."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional as comp
from semantica.grounding import UnsupportedSource
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text as P
from semantica.sir import Expr

PARAPHRASE = ("The treatment shall not be administered within 5 days of "
              "slaughter and shall not be administered within 24 hours "
              "of slaughter.")
EN = ("Every person who is a Canadian citizen and who on polling day "
      "is 18 years of age or older is qualified as an elector.")
FR = ("Tout électeur est une personne qui est un citoyen canadien et "
      "qui, le jour du scrutin, a 18 ans ou plus.")


def test_hardest_case_grounds_end_to_end():
    i = comp(PARAPHRASE)
    assert i.modality == "prohibition"
    assert check_equivalence(P("days ≥ 5 ∧ hours ≥ 24"), i.expr,
                             i.domain, []).state == "VERIFIED"


def test_bilingual_triangulation_agrees():
    en, fr = comp(EN), comp(FR)
    from semantica.sir import merge_domains
    domain = merge_domains(en.domain, fr.domain)
    assert check_equivalence(en.expr, fr.expr, domain, []).state == \
        "VERIFIED"


def test_open_texture_term_refuses_compositional():
    # "reasonable" is on the printed blocker list: a provision
    # turning on it must stay UNSUPPORTED, never carried.
    import pytest
    from semantica.grounding import UnsupportedSource
    with pytest.raises(UnsupportedSource):
        comp("A person must act in a reasonable manner.")


def test_opaque_clause_is_carried_not_invented():
    text = ("A person must be at least 18 years old and must file the "
            "form in duplicate.")
    i = comp(text)
    assert any("Opaque clause" in n for n in i.notes)
    # A model that drops the opaque clause is refuted. (The
    # compositional modality rides on the interpretation, as with
    # G1, so the reference is wrapped the way certificates wrap it.)
    reference = Expr.modal("obligation", i.expr)
    r = check_equivalence(reference, P("must(age ≥ 18)"), i.domain, [])
    assert r.state == "REFUTED"


def test_compositional_certificate_verifies():
    i = comp(EN)
    cert = build_certificate(EN, i, i.expr, str(i.expr))
    ok, problems = verify_certificate(cert)
    assert ok, problems
    assert cert["grounding_rules"][0]["id"] == "C1-compositional"


def test_unless_becomes_defeasible_node():
    text = ("An employee shall work at most 48 hours per week unless "
            "a collective agreement applies.")
    i = comp(text)
    assert i.expr.kind == "unless"


def test_scaffolding_only_refuses():
    with pytest.raises(UnsupportedSource):
        comp("Every person who is qualified as an elector.")
