"""Adversarial corpus: certificate integrity.

The certificate hash is a checksum, not a signature: an
attacker can recompute it after changing any field. The
defence is that verification re-derives everything: it
re-grounds the reference from the source, re-parses the
candidate from its stated source, and re-runs the decision
procedure. Each attack below changes one material field and
recomputes the public hash. The expected outcome, established
from the protocol design, is rejection, except for the fields
the protocol itself declares attested, which are listed with
their reason.

The Lean-side certificate (tools/lean_bridge) binds its module
hash, toolchain string, and proof text, and its tamper cases
live in tests/test_nat_subtraction.py and the Prompt 1 bridge
corpus module.
"""
import copy

import pytest

from semantica.certificate import (build_certificate, certificate_id,
                                   make_temporal_record,
                                   verify_certificate)
from semantica.grounding import interpret_source
from semantica.parser import parse_model_text as P

SRC = "A person must be at least 18 years old."
INTERP = interpret_source(SRC)


def _verified_cert():
    cert = build_certificate(SRC, INTERP, P("must(age >= 18)"),
                             "must(age >= 18)")
    assert cert["result"]["state"] == "VERIFIED"
    assert verify_certificate(cert, SRC) == (True, [])
    return cert


def _attack(mutate):
    cert = _verified_cert()
    mutate(cert)
    cert["certificate_id"] = certificate_id(cert)
    return verify_certificate(cert, SRC)


def test_untampered_certificate_verifies():
    _verified_cert()


def test_changed_candidate_rejected():
    def m(c):
        c["candidate"] = P("must(age >= 21)").to_json()
        c["candidate_source"] = "must(age >= 21)"
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_reference_rejected():
    def m(c):
        c["reference"] = P("age >= 21").to_json()
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_domain_rejected():
    def m(c):
        c["domain"]["variables"]["age"]["values"] = list(range(0, 201))
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_assumptions_rejected():
    def m(c):
        c["assumptions"] = [P("age >= 20").to_json()]
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_evidence_span_rejected():
    def m(c):
        c["evidence_spans"] = [dict(s, start=s["start"] + 1,
                                     end=s["end"] + 1)
                                for s in c["evidence_spans"]]
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_result_state_rejected():
    def m(c):
        c["result"]["state"] = "REFUTED"
        c["result"]["counterexample"] = {"age": 17}
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_grounding_rule_text_rejected():
    def m(c):
        c["grounding_rules"][0]["trusted_premise"] = "Trust me."
    ok, problems = _attack(m)
    assert not ok and problems


def test_changed_scope_text_rejected():
    def m(c):
        c["scope"] = "Establishes absolute legislative intent"
    ok, problems = _attack(m)
    assert not ok and problems


def test_forged_counterexample_rejected():
    # A REFUTED certificate must carry the counterexample the
    # kernel produces. Age 20 distinguishes these two claims,
    # but it is not the kernel's witness: the kernel reports
    # the boundary-adjacent world, age 18. Swapping in a
    # different distinguishing world is a change to the claim
    # the certificate makes, and verification rejects it.
    cert = build_certificate(SRC, INTERP, P("must(age >= 21)"),
                             "must(age >= 21)")
    assert cert["result"]["state"] == "REFUTED"
    assert cert["result"]["counterexample"] == {"age": 18}
    cert["result"]["counterexample"] = {"age": 20}
    cert["certificate_id"] = certificate_id(cert)
    ok, problems = verify_certificate(cert, SRC)
    assert not ok and problems


def test_temporal_record_tamper_rejected():
    # The temporal record recomputes its outcome from the
    # carried dates. Changing the stated result and recomputing
    # the record's own input hash does not help: the outcome is
    # recomputed, not trusted.
    cert = _verified_cert()
    rec = make_temporal_record("prospective", "2020-01-01",
                               "2019-06-01", "2021-01-01")
    cert["temporal_application"] = rec
    cert["certificate_id"] = certificate_id(cert)
    assert verify_certificate(cert, SRC) == (True, [])
    cert["temporal_application"]["result"] = "applies-retroactively"
    cert["certificate_id"] = certificate_id(cert)
    ok, problems = verify_certificate(cert, SRC)
    assert not ok and problems


def test_attested_fields_are_labelled_and_do_not_carry_the_verdict():
    # validity_window and source_uri ride in the certificate as
    # attested metadata: format-checked, labelled attested in
    # the protocol, and never inputs to the verdict. Adding
    # them with a recomputed hash verifies, and the verdict is
    # re-derived from the source either way. This is recorded
    # behaviour, listed here so it is a decision and not a
    # discovery. The verdict fields above are not attested:
    # every one of them is re-derived and pinned.
    cert = _verified_cert()
    cert["validity_window"] = {"effective_from": "1900-01-01",
                                "effective_until": None}
    cert["source_uri"] = "https://example.invalid/statute"
    cert["certificate_id"] = certificate_id(cert)
    ok, problems = verify_certificate(cert, SRC)
    assert ok, problems
    assert cert["result"]["state"] == "VERIFIED"


def test_created_by_is_not_attested():
    # created_by and created_at sit outside the hashed core by
    # design: the protocol attests no authorship. Changing the
    # name changes nothing the certificate claims.
    cert = _verified_cert()
    cert["created_by"] = "Mallory"
    ok, problems = verify_certificate(cert, SRC)
    assert ok, problems
