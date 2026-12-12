"""The Rizzo demonstration as regression tests, plus the
tamper battery: a changed sibling word, a changed precedent
date, and a removed canon each break the stage that depends
on them.
"""
import copy

from semantica.agency import RIZZO_WORLD
from semantica.authority import chain_for
from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional
from semantica.rizzo import PROVISION, READINGS, rizzo_context, rizzo_graph
from semantica.sir import Expr

TEXT = PROVISION
ONCA = READINGS["ONCA-narrow"]
SCC = READINGS["SCC-contextual"]
CANONS = ["Canon-Expressio-Unius", "Canon-Remedial-Liberal"]
SCENARIO = [Expr.compare("termination_cause", "==",
                         "bankruptcy_order"),
            Expr.compare("direct_agent", "==",
                         "trustee_or_court")]


def stage1_cert():
    base = interpret_source_compositional(TEXT)
    return build_certificate(
        TEXT, base, ONCA, str(ONCA),
        extra_interpretations=[SCC],
        extra_interpretation_sources=[str(SCC)])


def stage3_cert():
    ctx = rizzo_context()
    interp = interpret_source_compositional(
        TEXT, context=ctx, canons=CANONS)
    return build_certificate(TEXT, interp, SCC, str(SCC),
                             context=ctx), ctx


def stage4_certs():
    chain = chain_for(rizzo_graph(), TEXT, "1998-02-01")
    interp = interpret_source_compositional(
        TEXT, authority_chain=chain)
    good = build_certificate(TEXT, interp, SCC, str(SCC),
                             authority_chain=chain)
    bad = build_certificate(TEXT, interp, ONCA, str(ONCA),
                            assumptions=SCENARIO,
                            authority_chain=chain)
    return good, bad, chain


def test_stage1_bare_text_is_ambiguous_and_verifies():
    cert = stage1_cert()
    assert cert["result"]["state"] == "AMBIGUOUS"
    assert verify_certificate(cert) == (True, [])


def test_stage2_1996_selects_nothing_and_is_ambiguous():
    chain = chain_for(rizzo_graph(), TEXT, "1996-06-01")
    assert chain["selected"] is None
    interp = interpret_source_compositional(
        TEXT, authority_chain=chain)
    cert = build_certificate(
        TEXT, interp, ONCA, str(ONCA),
        extra_interpretations=[SCC],
        extra_interpretation_sources=[str(SCC)],
        authority_chain=chain)
    assert cert["result"]["state"] == "AMBIGUOUS"
    assert verify_certificate(cert) == (True, [])


def test_stage3_context_and_canons_verify_the_contextual():
    cert, _ctx = stage3_cert()
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["canons_applied"] == CANONS
    assert verify_certificate(cert) == (True, [])


def test_stage3_without_canons_stays_undecided():
    ctx = rizzo_context()
    interp = interpret_source_compositional(TEXT, context=ctx)
    assert interp.expr == ONCA
    assert interp.canons_applied == []


def test_stage4_precedent_verifies_scc_and_refutes_onca():
    good, bad, _chain = stage4_certs()
    assert good["result"]["state"] == "VERIFIED"
    assert verify_certificate(good) == (True, [])
    assert bad["result"]["state"] == "REFUTED"
    assert bad["result"]["counterexample"] == RIZZO_WORLD
    assert verify_certificate(bad) == (True, [])


def test_tampered_sibling_text_breaks_stage3():
    cert, _ctx = stage3_cert()
    bad = copy.deepcopy(cert)
    bad["context"]["siblings"][0]["text"] = \
        bad["context"]["siblings"][0]["text"].replace(
            "quits", "is dismissed")
    ok, problems = verify_certificate(bad)
    assert not ok
    assert any("pinned hash" in p or "certificate_id" in p
               for p in problems)


def test_tampered_precedent_date_breaks_stage4():
    good, _bad, _chain = stage4_certs()
    bad = copy.deepcopy(good)
    for node in bad["authority_chain"]["graph"]["nodes"]:
        if node["id"] == "rizzo-scc-1998":
            node["effective_from"] = "1999-01-22"
    ok, problems = verify_certificate(bad)
    assert not ok
    assert any("authority chain" in p or "certificate_id" in p
               for p in problems)


def test_removed_canon_breaks_stage3():
    cert, _ctx = stage3_cert()
    bad = copy.deepcopy(cert)
    bad["canons_applied"] = ["Canon-Expressio-Unius"]
    ok, problems = verify_certificate(bad)
    assert not ok


def test_demo_script_runs_clean():
    import subprocess
    import sys
    from pathlib import Path
    demo = Path(__file__).resolve().parents[1] / "examples" \
        / "rizzo-1998" / "run_rizzo.py"
    r = subprocess.run([sys.executable, str(demo)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "All four stages" in r.stdout
