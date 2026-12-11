"""The criticism battery.

Each test answers a published criticism of formalizing law in Lean,
collected in docs/criticisms/REGISTER.md. The pattern is the same
throughout: where a criticism says a checker will invent a meaning,
misread a scope, or silently pick a reading, the correct Semantica
behaviour is a refusal (UNSUPPORTED), a preserved ambiguity
(AMBIGUOUS), or a computed verdict with a counterexample. A test that
expects UNSUPPORTED passes only when the system abstains.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.parser import parse_model_text


def check(source, model, **kw):
    interp = interpret_source(source)
    if interp.modality and not model.strip().startswith(("must(", "may(", "must_not(")):
        word = {"obligation": "must", "permission": "may",
                "prohibition": "must_not"}[interp.modality]
        model = f"{word}({model})"
    cert = build_certificate(source, interp, parse_model_text(model), model, **kw)
    return cert["result"]


# --- Open texture: the system must abstain, never invent a meaning ---
# Criticism: "reasonable", "sufficient", "material" are open by design;
# a checker that assigns them a meaning has started legislating.

@pytest.mark.parametrize("text", [
    "The initial margin model shall use risk factors sufficient to measure all material price risks inherent in the transactions.",
    "A person shall take reasonable care to avoid foreseeable harm.",
    "The minister may grant an exemption where it is in the public interest.",
    "Notice must be given as soon as practicable after the event.",
    "A person shall not drive a vehicle at an unreasonable speed.",
    "The applicant must provide sufficient evidence of financial stability.",
    "Compensation shall be a reasonable amount in the circumstances.",
])
def test_open_texture_sentences_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Modality: a permission must not be read as an obligation --------
# Criticism: formalizations conflate shall/may/must, and the modality
# is where much of the legal meaning lives.

@pytest.mark.parametrize("text", [
    "An employee may work at most 44 hours per week.",
    "A person may be at least 18 years old.",
    "An employee can work at most 44 hours per week.",
])
def test_permissions_are_not_grounded_as_obligations(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Negation scope: a negation anywhere near the clause blocks it --

@pytest.mark.parametrize("text", [
    "A person must not be at least 18 years old.",
    "No person under 18 shall not enter the premises unless accompanied by a parent.",
    "An employee must work at most 44 hours per week, not 40.",
    "A person must be at least 18 years old, unless the person is not a resident.",
])
def test_negated_or_qualified_clauses_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Defeasibility: an exception in a second sentence is not dropped -
# The system cannot see the second sentence, so it must refuse the
# first rather than certify a rule whose exception lives elsewhere.

def test_exception_in_second_sentence_blocks_certification():
    with pytest.raises(UnsupportedSource):
        interpret_source(
            "A person must be at least 18 years old. "
            "This does not apply to a person accompanied by a guardian.")


# --- Ambiguity: two readings are preserved, never silently resolved --
# Criticism: formalization quietly picks one reading and calls it the
# law. With two declared readings that disagree, the state is AMBIGUOUS
# and the witness world is printed.

ENTRY = ("A person under 18 shall not enter the premises unless "
         "accompanied by a parent or guardian.")
ENTRY_AND = ("A person under 18 shall not enter the premises unless "
             "accompanied by a parent and guardian.")


def test_competing_readings_produce_ambiguous_with_witness():
    from semantica.grounding import Interpretation
    from semantica.kernel import check_ambiguity
    from semantica.sir import Expr
    interp = interpret_source(ENTRY)
    # The AND reading cannot be grounded by G2, which accepts plain
    # disjunctions only. It is declared here as a competing reading,
    # the way a reader would declare it in a challenge.
    comp = Interpretation(
        expr=Expr.or_(Expr.compare("age", ">=", 18),
                      Expr.and_(Expr.var("parent"), Expr.var("guardian"))),
        domain=interp.domain, rules_used=["declared-competing-reading"],
        spans=interp.spans, quantity="age")
    amb = check_ambiguity([interp.expr, comp.expr], interp.domain)
    assert amb is not None and amb.state == "AMBIGUOUS"
    w = amb.counterexample
    # The witness is a minor with exactly one accompanier: the two
    # readings disagree there, and only there.
    assert w["age"] < 18 and (w["parent"] != w["guardian"])
    cert = build_certificate(ENTRY, interp, parse_model_text("age ≥ 18 ∨ parent ∨ guardian"),
                             "age ≥ 18 ∨ parent ∨ guardian",
                             extra_interpretations=[comp.expr],
                             extra_interpretation_sources=[
                                 "age ≥ 18 ∨ (parent ∧ guardian)"])
    assert cert["result"]["state"] == "AMBIGUOUS"
    # Every certificate the suite builds must verify offline. An
    # earlier version of this test passed the English sentence as
    # the competing source, which verify_certificate rightly
    # rejected; the test never called it, so the defect hid.
    from semantica.certificate import verify_certificate
    assert verify_certificate(cert) == (True, [])


# --- Definitions and cross-references: not silently absorbed ---------

@pytest.mark.parametrize("text", [
    "In this Act, 'employee' means a person employed under a contract of service.",
    "For the purposes of section 12, a person must be at least 18 years old.",
    "Subject to the regulations, a person must be at least 18 years old.",
])
def test_definitions_and_qualifications_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Temporal and indexical language: refused, not guessed ----------

@pytest.mark.parametrize("text", [
    "A person must file the return within 30 days of the end of the taxation year.",
    "A person must be at least 18 years old on the day the application is made.",
    "Notice must be given at least 10 days before the hearing.",
])
def test_temporal_sentences_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Quantifier and scope traps --------------------------------------

@pytest.mark.parametrize("text", [
    "Every employer shall ensure that each employee works at most 44 hours per week.",
    "A person must be at least 18 years old and must work at most 44 hours per week.",
    "A person must be at least 18 or 21 years old.",
])
def test_multi_condition_sentences_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Comparators at the threshold value (register entry 11) -----------
# Bommarito: the same figure with different comparators is wrong at
# exactly one point, the threshold itself. Every threshold phrase is
# tested at its own value, faithful and flipped.

@pytest.mark.parametrize("phrase,faithful,flipped", [
    ("at least 18", "age ≥ 18", "age > 18"),
    ("more than 18", "age > 18", "age ≥ 18"),
    ("at most 18", "age ≤ 18", "age < 18"),
    ("less than 18", "age < 18", "age ≤ 18"),
])
def test_comparator_flip_at_threshold_is_caught(phrase, faithful, flipped):
    src = f"A person must be {phrase} years old."
    assert check(src, faithful)["state"] == "VERIFIED"
    r = check(src, flipped)
    assert r["state"] == "REFUTED" and r["counterexample"] == {"age": 18}


# --- Units: a quantity in the wrong unit is refused (entry 12) --------

@pytest.mark.parametrize("text", [
    "A person must be at least 18 hours old.",
    "An employee must work at most 44 years per week.",
])
def test_mismatched_units_are_unsupported(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


# --- Missing evidence is its own state (entry 15) ---------------------
# Unmodelled provision -> UNSUPPORTED. Missing fact in the evidence
# -> INSUFFICIENT. The two are never collapsed.

def test_missing_evidence_span_is_insufficient_not_refuted():
    interp = interpret_source("A person must be at least 18 years old.")
    interp.spans = []
    cert = build_certificate("A person must be at least 18 years old.",
                             interp, parse_model_text("age ≥ 18"), "age ≥ 18")
    assert cert["result"]["state"] == "INSUFFICIENT"


# --- The meaning is checked, not the string ---------------------------
# Criticism (Maaz): the projects store strings and check structure.
# Here the candidate is a formal expression, and a meaning change of
# one symbol is caught even though every structural property is equal.

def test_one_symbol_meaning_change_is_caught():
    r = check("A person must be at least 18 years old.", "age > 18")
    assert r["state"] == "REFUTED" and r["counterexample"] == {"age": 18}
    r2 = check("A person must be at least 18 years old.", "age ≥ 18")
    assert r2["state"] == "VERIFIED"
