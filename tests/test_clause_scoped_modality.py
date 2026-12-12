"""Clause-scoped modality and leading scope headers, tested
on paraphrases that appear in no benchmark: the mechanisms
are general, so unseen wording in the same shapes must
behave the same way.
"""
import pytest

from semantica.compositional import interpret_source_compositional
from semantica.grounding import UnsupportedSource


def test_leading_unless_otherwise_provided_is_a_header():
    text = ("Unless otherwise provided by law, a person who "
            "is convicted is liable to a fine of not more "
            "than $2,000.")
    interp = interpret_source_compositional(text)
    assert "fine ≤ 200000" in str(interp.expr)
    assert any("Scope header" in n for n in interp.notes)


def test_unless_mid_text_still_splits_an_exception():
    text = ("The licence is valid for 5 years unless the "
            "holder is convicted of an offence.")
    interp = interpret_source_compositional(text)
    assert interp.expr is not None


def test_subordinate_permission_does_not_conflict_with_root_obligation():
    text = ("Every worker shall be granted a rest period of "
            "up to 30 minutes, which period may begin not "
            "earlier than one hour after the shift starts, "
            "if the worker asks for it.")
    interp = interpret_source_compositional(text)
    assert any("Clause-scoped modality" in n
               for n in interp.notes)


def test_two_root_forces_still_refuse():
    text = ("The employer shall provide the form and the "
            "employee may destroy it.")
    with pytest.raises(UnsupportedSource):
        interpret_source_compositional(text)
