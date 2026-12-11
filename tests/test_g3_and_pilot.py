"""G3 grounding rule and the Canadian law pilot expectations."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "use-cases" / "lean-canadian-law" / "pilot"))

from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.parser import parse_model_text

CEA = ("Every person who is a Canadian citizen and who on polling day is "
       "18 years of age or older is qualified as an elector.")
FAITHFUL = "age ≥ 18 ∧ citizen ∧ on_polling_day"


def test_g3_grounds_real_provision_with_opaque_conditions_carried():
    interp = interpret_source(CEA)
    # Citizenship and polling day are conditions of the statute. They
    # are carried as declared opaque predicates, never dropped: a
    # model that omits them is REFUTED, not VERIFIED with a note.
    assert str(interp.expr) == "(age ≥ 18 ∧ citizen ∧ on_polling_day)"
    assert interp.rules_used == ["G3-age-or-older"]
    assert any("Opaque condition" in n for n in interp.notes)
    cert = build_certificate(CEA, interp, parse_model_text("age > 18"), "age > 18")
    assert cert["result"]["state"] == "REFUTED"
    assert cert["result"]["counterexample"] == {
        "age": 18, "citizen": True, "on_polling_day": True}
    assert verify_certificate(cert)[0]
    dropped = build_certificate(CEA, interp, parse_model_text("age ≥ 18"),
                                "age ≥ 18")
    assert dropped["result"]["state"] == "REFUTED"
    assert dropped["result"]["counterexample"]["citizen"] is False
    assert verify_certificate(dropped)[0]
    faithful = build_certificate(CEA, interp, parse_model_text(FAITHFUL),
                                 FAITHFUL)
    assert faithful["result"]["state"] == "VERIFIED"
    assert verify_certificate(faithful)[0]


@pytest.mark.parametrize("text", [
    # A second number anywhere in the sentence blocks G3.
    "Every person who is 18 years of age or older and lives in district 4 is qualified.",
    # Negation blocks G3.
    "A person who is not 18 years of age or older is not qualified.",
    # An exception blocks G3.
    "Every person who is 18 years of age or older, unless disqualified, is qualified.",
    # A second threshold blocks G3.
    "Every person who is 18 years of age or older but under 65 is qualified.",
])
def test_g3_guards_refuse(text):
    with pytest.raises(UnsupportedSource):
        interpret_source(text)


def test_pilot_expectations_all_met():
    import run_pilot
    rows = run_pilot.run()
    assert len(rows) == 5
    assert all(r["ok"] for r in rows)
    verdicts = {r["id"]: r["verdict"] for r in rows}
    assert verdicts == {
        "cea-s3-en": "GROUNDED",
        "cea-s3-fr": "GROUNDED",
        "cc-320-14-1-b": "UNSUPPORTED",
        "esa-s22-1": "UNSUPPORTED",
        "clc-s171-1": "UNSUPPORTED",
    }
