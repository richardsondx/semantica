"""Regression tests for the December 2026 external audit.

The audit reproduced live semantic inversions and silent drops in
G2, G3 and G4, a Level 5 vacuity, and a test that built a certificate
verify_certificate rejects. Every probe from the audit is a test
here. The audit's probes must never ground again.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.parser import parse_model_text

AGE = "A person must be at least 18 years old."


def check(source, model, **kw):
    interp = interpret_source(source)
    if interp.modality and not model.strip().startswith(("must(", "may(", "must_not(")):
        word = {"obligation": "must", "permission": "may",
                "prohibition": "must_not"}[interp.modality]
        model = f"{word}({model})"
    return build_certificate(source, interp, parse_model_text(model), model, **kw)


# --- G3 / G4 polarity: negation and disqualification must refuse -----

@pytest.mark.parametrize("text", [
    "Nobody who is 18 years of age or older may apply.",
    "A person who is 18 years of age or older is disqualified from voting.",
    "A person who has attained the age of 65 years is ineligible.",
    "A person who is 18 years of age or older is prohibited from voting.",
    "No one who is 18 years of age or older is eligible.",
    "A person who is 18 years of age or older may apply.",
])
def test_partial_age_polarity_attacks_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


def test_spelled_out_second_number_blocks_partial_grounding():
    with pytest.raises(UnsupportedSource):
        interpret_source(
            "A person who is 18 years of age or older must also have "
            "twenty-one years of residency.")


def test_unaccounted_fragment_blocks_partial_grounding():
    # "lives in district 4" is a digit case; this is the word case: a
    # condition the opaque dictionary does not declare.
    with pytest.raises(UnsupportedSource):
        interpret_source(
            "Every person who is a Canadian citizen and who on polling "
            "day is 18 years of age or older and who owns land in the "
            "district is qualified as an elector.")


# --- G2: pre-exception conditions and trailing clauses ----------------

@pytest.mark.parametrize("text", [
    "A person under 18 shall not enter without a ticket unless accompanied by a parent.",
    "A person under 18 shall not enter if intoxicated unless accompanied by a parent.",
    "A person under 18 shall not enter unless accompanied by a parent or guardian, except on Tuesdays.",
    "A person under 18 shall not enter unless accompanied by a parent or an adult who is not convicted.",
])
def test_g2_dropped_conditions_and_trailing_clauses_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


def test_unit_binding_probe_is_unsupported():
    with pytest.raises(UnsupportedSource):
        interpret_source("An employee of age must earn at least 18 dollars.")


# --- Level 5: pure rewrites mint nothing -------------------------------

@pytest.mark.parametrize("rewrite", [
    "¬(age < 18)", "¬¬(age ≥ 18)", "¬(age < 18 ∧ true)",
    "age > 17", "age ≥ 18 ∧ age ≥ 0",
])
def test_bare_formula_never_mints_level_5(rewrite):
    # The second audit's Catch-22: every bare formula is a rewrite of
    # one reading, including integer reformulations (age > 17) and
    # domain-vacuous conjuncts (age ≥ 0). None carries independent
    # provenance, so none mints Level 5.
    cert = check(AGE, "age ≥ 18",
                 extra_interpretations=[parse_model_text(rewrite)],
                 extra_interpretation_sources=[rewrite])
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["certification_level"] == 4
    assert verify_certificate(cert) == (True, [])


def test_independent_provenance_mints_level_5():
    # The canonical Level 5 case: the same provision in its other
    # official language, grounded independently, agreeing everywhere.
    en_text = ("Every person who is a Canadian citizen and who on polling "
               "day is 18 years of age or older is qualified as an elector.")
    fr_text = ("Tout citoyen canadien qui, le jour du scrutin, a 18 ans "
               "ou plus a qualité d'électeur.")
    en = interpret_source(en_text)
    fr = interpret_source(fr_text)
    model = "age ≥ 18 ∧ citizen ∧ on_polling_day"
    cert = build_certificate(en_text, en, parse_model_text(model), model,
                             extra_interpretations=[fr.expr],
                             extra_interpretation_sources=[model],
                             extra_interpretation_provenance=[fr_text])
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["certification_level"] == 5
    assert verify_certificate(cert) == (True, [])


# --- Parser: flipped comparators are the same meaning ------------------

def test_flipped_comparator_parses_to_same_expression():
    lean = parse_model_text("def eligible (age : Nat) : Prop := 18 ≤ age")
    plain = parse_model_text("age ≥ 18")
    assert lean.to_json() == plain.to_json()


def test_french_disqualification_is_unsupported():
    # Accented words survive the remainder audit as themselves, so an
    # unaccounted French condition refuses rather than colliding with
    # an ASCII inert word.
    with pytest.raises(UnsupportedSource):
        interpret_source(
            "Tout citoyen canadien qui, le jour du scrutin, a 18 ans ou "
            "plus est inéligible.")


# --- Bilingual triangulation seed --------------------------------------

def test_en_fr_references_agree():
    en = interpret_source(
        "Every person who is a Canadian citizen and who on polling day "
        "is 18 years of age or older is qualified as an elector.")
    fr = interpret_source(
        "Tout citoyen canadien qui, le jour du scrutin, a 18 ans ou "
        "plus a qualité d'électeur.")
    assert fr.expr.to_json() == en.expr.to_json()
    assert fr.rules_used == ["G3FR-ans-ou-plus"]
