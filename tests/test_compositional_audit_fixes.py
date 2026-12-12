"""Regression tests for the four compositional bugs found in the
Dec 11 audit of fbc718c: overlapping patterns double-grounding a
phrase, scope headers turned into conjuncts, flat splitting inside
numbers and idioms, and silent first-match modality choice."""
import pytest

from semantica.compositional import interpret_source_compositional
from semantica.grounding import UnsupportedSource


def test_age_phrase_grounds_once_not_as_age_and_duration():
    interp = interpret_source_compositional(
        "An election officer must be at least 16 years of age.")
    s = str(interp.expr)
    assert "age ≥ 16" in s
    assert "years ≥ 16" not in s


def test_despite_header_is_not_a_conjunct():
    interp = interpret_source_compositional(
        "Despite subsection (4), an officer shall be at least "
        "16 years of age.")
    s = str(interp.expr)
    assert "despite" not in s
    assert "age ≥ 16" in s
    assert any("Scope header" in n for n in interp.notes)


def test_comma_grouped_number_grounds_whole():
    interp = interpret_source_compositional(
        "The person has been present for at least 1,095 days "
        "during the period.")
    assert "days ≥ 1095" in str(interp.expr)


def test_equal_to_or_exceeds_is_one_threshold():
    interp = interpret_source_compositional(
        "The person has, within two hours, a blood alcohol "
        "concentration that is equal to or exceeds 80 mg of "
        "alcohol in 100 mL of blood.")
    s = str(interp.expr)
    assert "blood_alcohol_concentration ≥ 80" in s
    assert "hours ≤ 2" in s
    assert "∨" not in s


def test_conflicting_modalities_refuse_without_but():
    # Two forces with no clause separation still refuse.
    with pytest.raises(UnsupportedSource):
        interpret_source_compositional(
            "An officer may be under 18 years of age and must be "
            "at least 16 years of age.")


def test_but_segments_bind_modality_per_clause():
    # With a "but" separation, each clause keeps its own force
    # as a modal subterm: may(age < 18) and must(age >= 16).
    # The sentence is the cea-s22 statutory shape.
    interp = interpret_source_compositional(
        "An election officer appointed under section 86 may be "
        "under 18 years of age but must be at least 16 years "
        "of age.")
    s = str(interp.expr)
    assert "may(age < 18)" in s
    assert "must(age ≥ 16)" in s


def test_cit_s5_window_is_carried_not_dropped():
    interp = interpret_source_compositional(
        "been physically present in Canada for at least 1,095 "
        "days during the five years immediately before the date "
        "of his or her application")
    s = str(interp.expr)
    assert "days ≥ 1095" in s
    # The window is present under its canonical predicate name,
    # declared in phrase_maps; it is not dropped and not guessed.
    assert "within_five_year_window" in s
    assert any("Canonical predicate" in n for n in interp.notes)


def test_mixed_provision_with_satisfied_that_refuses():
    with pytest.raises(UnsupportedSource):
        interpret_source_compositional(
            "Where the Minister is satisfied that the contributor "
            "was married for at least one year, the pension is "
            "payable.")


def test_born_after_date_grounds_to_date_threshold():
    interp = interpret_source_compositional(
        "the person was born in Canada after February 14, 1977;")
    assert "birth_date > 1977-02-14" in str(interp.expr)


def test_shall_not_is_prohibition_not_conflict():
    interp = interpret_source_compositional(
        "The treatment shall not be administered within 5 days "
        "of slaughter.")
    assert interp.modality == "prohibition"
    assert "days ≥ 5" in str(interp.expr)
