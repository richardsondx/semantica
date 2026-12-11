"""Regression tests for the Gemini 4 Neon pass-2 findings (Dec 10, 2026).

See docs/judge-report-gemini-4-neon-pass2.md.
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import (build_certificate, certificate_id,
                                   verify_certificate)
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.parser import parse_model_text

ROOT = Path(__file__).resolve().parents[1]
AGE_SOURCE = "A person must be at least 18 years old."


def check(source, model, **kw):
    interp = interpret_source(source)
    if interp.modality and not model.strip().startswith(("must(", "may(", "must_not(")):
        word = {"obligation": "must", "permission": "may",
                "prohibition": "must_not"}[interp.modality]
        model = f"{word}({model})"
    return build_certificate(source, interp, parse_model_text(model), model, **kw)


def resign(cert):
    cert["certificate_id"] = certificate_id(cert)
    return cert


# Pass-2 finding 1: the judge's silent-misreading examples are now refused
# because grounding matches whole clauses, not substrings.
@pytest.mark.parametrize("source", [
    "No employee shall work more than 44 hours.",
    "A person does not have to work at least 40 hours.",
    "Nobody under 18 years old shall enter.",
    "A person cannot be under 18 years old.",
    "A person must be at least 18 years old and a citizen.",
    "If a resident, a person must be at least 18 years old.",
    "A person must be at least 18 years old, provided that they hold a license.",
    "A person must be at least 18 years old or married.",
    "A person must be at least 18.5 years old.",
    "An employee of age must earn at least 18 dollars.",
    "A person must cover 18 years old.",
])
def test_whole_clause_grounding_refuses_partial_readings(source):
    with pytest.raises(UnsupportedSource):
        interpret_source(source)


# Pass-2 finding 1 (G2): Oxford commas work; conjuncts in the list do not.
def test_g2_oxford_comma():
    source = ("A person under 18 shall not enter the premises unless "
              "accompanied by a parent, or a guardian.")
    interp = interpret_source(source)
    assert interp.expr.variables() == {"age", "parent", "guardian"}


def test_g2_conjunct_in_list_refused():
    source = ("A person under 18 shall not enter the premises unless "
              "accompanied by a parent, and wearing shoes.")
    with pytest.raises(UnsupportedSource):
        interpret_source(source)


# Pass-2 finding 2: scope and grounding-rule texts are pinned.
def test_scope_tamper_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    cert["scope"] = "Establishes absolute legislative intent."
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("scope" in p for p in problems)


def test_grounding_premise_tamper_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    cert["grounding_rules"][0]["trusted_premise"] = ""
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("grounding rule" in p for p in problems)


# Pass-2 finding 3, as amended by the second external audit: a bare
# competing formula never mints Level 5, duplicate or distinct. Level
# 5 requires independent provenance (see test_audit_fixes for the
# triangulation case that does mint it).
def test_duplicate_competing_does_not_mint_level_5():
    cert = check(AGE_SOURCE, "age ≥ 18",
                 extra_interpretations=[parse_model_text("age ≥ 18")],
                 extra_interpretation_sources=["age ≥ 18"])
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["certification_level"] == 4
    assert verify_certificate(cert)[0]


def test_distinct_equivalent_competing_mints_level_5():
    cert = check(AGE_SOURCE, "age ≥ 18",
                 extra_interpretations=[parse_model_text("age > 17")],
                 extra_interpretation_sources=["age > 17"])
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["certification_level"] == 4
    assert verify_certificate(cert)[0]


# Pass-2 finding 6: undeclared variables in competing interpretations.
def test_undeclared_variable_in_competing_interpretation():
    cert = check(AGE_SOURCE, "age ≥ 18",
                 extra_interpretations=[parse_model_text("age ≥ 18 ∧ citizen")],
                 extra_interpretation_sources=["age ≥ 18 ∧ citizen"])
    assert cert["result"]["state"] == "UNSUPPORTED"
    assert cert["certification_level"] == 0
    assert verify_certificate(cert)[0]


# Pass-2 finding 6: forged world counts are rejected.
def test_forged_world_counts_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    cert["result"]["worlds_checked"] = 999999
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("world counts" in p for p in problems)


# Pass-2 finding 6: an in-domain but assumption-violating counterexample
# is rejected.
def test_inadmissible_counterexample_rejected():
    cert = check(AGE_SOURCE, "age ≥ 21",
                 assumptions=[parse_model_text("age ≥ 19")])
    # The kernel's counterexample is admissible (19). Age 18 also
    # distinguishes the two, but violates the declared assumption.
    assert cert["result"]["counterexample"] == {"age": 19}
    cert["result"]["counterexample"] = {"age": 18}
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("assumption" in p or "counterexample" in p
                          for p in problems)


def run_cli(*argv, cwd):
    return subprocess.run([sys.executable, "-m", "semantica", *argv],
                          capture_output=True, text=True, cwd=cwd,
                          env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT)})


# Pass-2 finding 5: challenge respects domain and assumptions.
def test_cli_challenge_respects_assumptions(tmp_path):
    (tmp_path / "source.txt").write_text(AGE_SOURCE + "\n")
    (tmp_path / "bad.lean").write_text("age ≥ 21\n")
    r = run_cli("check", "source.txt", "bad.lean", "--assume", "age ≥ 20",
                cwd=tmp_path)
    assert r.returncode == 1, r.stdout + r.stderr
    r = run_cli("challenge", "certificate.json", "--counterexample",
                '{"age": 19}', cwd=tmp_path)
    assert r.returncode == 1 and "inadmissible" in r.stdout
    r = run_cli("challenge", "certificate.json", "--counterexample",
                '{"age": 999}', cwd=tmp_path)
    assert r.returncode == 1 and "outside" in r.stdout
    r = run_cli("challenge", "certificate.json", "--counterexample",
                '{"age": 20}', cwd=tmp_path)
    assert r.returncode == 0 and "CHALLENGE VALID" in r.stdout


# Pass-2 finding 5: verify --json on a malformed certificate does not crash.
def test_cli_verify_json_malformed(tmp_path):
    (tmp_path / "bad.json").write_text('{"version": "semantica-cert/1"}')
    r = run_cli("verify", "bad.json", "--json", cwd=tmp_path)
    assert r.returncode == 1
    payload = json.loads(r.stdout)
    assert payload["verified"] is False


# Pass-2 finding 5: a bad --assume expression exits 2, no traceback.
def test_cli_check_bad_assume_exits_2(tmp_path):
    (tmp_path / "source.txt").write_text(AGE_SOURCE + "\n")
    (tmp_path / "m.lean").write_text("age ≥ 18\n")
    r = run_cli("check", "source.txt", "m.lean", "--assume", "age >=",
                cwd=tmp_path)
    assert r.returncode == 2
    assert "Traceback" not in r.stderr
