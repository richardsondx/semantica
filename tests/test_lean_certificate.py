"""Tamper battery for the independent Lean certificate verifier.

Each test issues a real Lean certificate through the bridge, then
changes one thing and runs tools/verify_lean_certificate.py as a
subprocess. The untampered certificates must be accepted; every
tampered one must be rejected. After a tamper, the certificate_id
is recomputed, so the rejection comes from the specific check the
tamper targets, not from the integrity hash.
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import lean_bridge  # noqa: E402
from semantica.lean_certificate import certificate_id  # noqa: E402

pytestmark = pytest.mark.skipif(
    lean_bridge.lean_binary() is None, reason="no lean binary available")

VERIFIER = ROOT / "tools" / "verify_lean_certificate.py"
SOURCE = "A person must be at least 18 years old."
MODULE = """
def adult (age : Nat) : Prop := age ≥ 18

def viaHelper (age : Nat) : Prop := adult age

def faulty (age : Nat) : Prop := age - 18 ≥ 0
"""


@pytest.fixture(scope="module")
def issued(tmp_path_factory):
    d = tmp_path_factory.mktemp("leancert")
    f = d / "UserMod.lean"
    f.write_text(MODULE, encoding="utf-8")
    src = d / "source.txt"
    src.write_text(SOURCE, encoding="utf-8")
    out = {"dir": d, "module": f, "source": src}
    for symbol, key in (("viaHelper", "verified"), ("faulty", "refuted")):
        r = lean_bridge.check_lean_model_elaborated(SOURCE, f, symbol)
        assert r["lean_evidence"]["version"] == "lean-condition/2", r
        out[key] = r["lean_certificate"]
    return out


def run_verifier(issued, cert, symbol="viaHelper", module_text=None):
    d = issued["dir"]
    cert_file = d / "cert.json"
    cert_file.write_text(json.dumps(cert), encoding="utf-8")
    module = issued["module"]
    if module_text is not None:
        module = d / "Tampered.lean"
        module.write_text(module_text, encoding="utf-8")
    r = subprocess.run(
        [sys.executable, str(VERIFIER), str(cert_file),
         str(issued["source"]), str(module), symbol],
        capture_output=True, text=True, timeout=900)
    return r


def retamper(cert, **changes):
    cert = copy.deepcopy(cert)
    cert.update(changes)
    cert["certificate_id"] = certificate_id(cert)
    return cert


def test_verifier_accepts_verified_certificate(issued):
    r = run_verifier(issued, issued["verified"])
    assert r.returncode == 0, r.stdout + r.stderr
    assert "accepted" in r.stdout


def test_verifier_accepts_refuted_certificate(issued):
    r = run_verifier(issued, issued["refuted"], symbol="faulty")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "state: REFUTED" in r.stdout


def test_verifier_rejects_sorryax_in_proof_axioms(issued):
    cert = copy.deepcopy(issued["verified"])
    cert["proof_axioms"]["translationChecked"] = \
        cert["proof_axioms"]["translationChecked"] + ["sorryAx"]
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "axiom" in r.stdout


def test_verifier_rejects_unapproved_axiom(issued):
    cert = copy.deepcopy(issued["verified"])
    cert["proof_axioms"]["conditionChecked"] = ["Foo.customAxiom"]
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout


def test_verifier_rejects_changed_proof_statement(issued):
    cert = copy.deepcopy(issued["verified"])
    cert["proof_script"] = cert["proof_script"].replace(
        "(.constN 18)", "(.constN 19)")
    assert "(.constN 19)" in cert["proof_script"]
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "proof" in r.stdout


def test_verifier_rejects_changed_declaration_fingerprint(issued):
    cert = retamper(issued["verified"], decl_fingerprint="0" * 64)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "fingerprint" in r.stdout


def test_verifier_rejects_dropped_dependency(issued):
    cert = copy.deepcopy(issued["verified"])
    assert [d["name"] for d in cert["dependencies"]] == ["adult"]
    cert["dependencies"] = []
    from semantica.lean_certificate import _canonical, _sha
    cert["dependencies_sha256"] = _sha(_canonical([]))
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "dependency" in r.stdout or "dependencies" in r.stdout


def test_verifier_rejects_altered_binder(issued):
    cert = copy.deepcopy(issued["verified"])
    cert["params"] = [{"name": "age2", "kind": "nat"}]
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout


def test_verifier_rejects_changed_domain(issued):
    cert = copy.deepcopy(issued["verified"])
    values = cert["domain"]["variables"]["age"]["values"]
    cert["domain"]["variables"]["age"]["values"] = values[:-1]
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "domain" in r.stdout


def test_verifier_rejects_missing_condition_proof(issued):
    cert = copy.deepcopy(issued["verified"])
    del cert["proof_axioms"]["conditionChecked"]
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "conditionChecked" in r.stdout


def test_verifier_rejects_changed_module(issued):
    changed = MODULE.replace("age ≥ 18", "age ≥ 21", 1)
    r = run_verifier(issued, issued["verified"], module_text=changed)
    assert r.returncode == 1, r.stdout


def test_verifier_rejects_flipped_state(issued):
    cert = retamper(issued["verified"], state="REFUTED")
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout


def test_verifier_rejects_downgraded_scope(issued):
    cert = retamper(issued["verified"],
                    verification_scope="finite-domain-checked")
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
    assert "scope" in r.stdout


def test_verifier_rejects_changed_candidate_constant(issued):
    cert = copy.deepcopy(issued["verified"])

    def bump(node):
        if isinstance(node, dict):
            if node.get("kind") == "compare" and node.get("value") == 18:
                node["value"] = 19
            for v in node.values():
                bump(v)
        elif isinstance(node, list):
            for v in node:
                bump(v)

    bump(cert["candidate_sir"])
    cert = retamper(cert)
    r = run_verifier(issued, cert)
    assert r.returncode == 1, r.stdout
