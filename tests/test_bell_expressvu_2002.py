"""Bell ExpressVu v. Rex, 2002 SCC 42: the generalization
litmus test. The case runs on declared data only, and the
final test in this file enforces the hard constraint: no
Bell ExpressVu name or condition in the general machinery.
"""
import copy
import importlib.util
from pathlib import Path

from semantica.authority import chain_for
from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional
from semantica.sir import Expr

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "bell_data", ROOT / "examples" / "bell-expressvu-2002"
    / "bell_data.py")
bell = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bell)

TEXT = bell.PROVISION
BROAD = bell.READINGS["BCCA-broad-lawful"]
SCHEME = bell.READINGS["SCC-scheme-licensed"]
CANONS = ["Canon-Statutory-Scheme"]
SCENARIO = [Expr.compare("distributor_license", "==",
                         "foreign_us_licensed"),
            Expr.compare("signal_origin", "==",
                         "foreign_dth_signal")]


def stage1_cert():
    base = interpret_source_compositional(TEXT)
    return build_certificate(
        TEXT, base, BROAD, str(BROAD),
        extra_interpretations=[SCHEME],
        extra_interpretation_sources=[str(SCHEME)])


def stage3_cert():
    ctx = bell.bell_context()
    interp = interpret_source_compositional(
        TEXT, context=ctx, canons=CANONS)
    return build_certificate(TEXT, interp, SCHEME, str(SCHEME),
                             context=ctx)


def stage4_certs():
    chain = chain_for(bell.bell_graph(), TEXT, "2002-05-01")
    interp = interpret_source_compositional(
        TEXT, authority_chain=chain)
    good = build_certificate(TEXT, interp, SCHEME, str(SCHEME),
                             authority_chain=chain)
    bad = build_certificate(TEXT, interp, BROAD, str(BROAD),
                            assumptions=SCENARIO,
                            authority_chain=chain)
    return good, bad


def test_stage1_bare_text_is_ambiguous_and_verifies():
    cert = stage1_cert()
    assert cert["result"]["state"] == "AMBIGUOUS"
    assert verify_certificate(cert) == (True, [])
    assert BROAD.evaluate(bell.GREY_MARKET_WORLD) is True
    assert SCHEME.evaluate(bell.GREY_MARKET_WORLD) is False


def test_stage2_2001_selects_nothing_and_is_ambiguous():
    chain = chain_for(bell.bell_graph(), TEXT, "2001-06-01")
    assert chain["selected"] is None
    interp = interpret_source_compositional(
        TEXT, authority_chain=chain)
    cert = build_certificate(
        TEXT, interp, BROAD, str(BROAD),
        extra_interpretations=[SCHEME],
        extra_interpretation_sources=[str(SCHEME)],
        authority_chain=chain)
    assert cert["result"]["state"] == "AMBIGUOUS"
    assert verify_certificate(cert) == (True, [])


def test_stage3_scheme_canon_verifies_the_scheme_reading():
    cert = stage3_cert()
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["canons_applied"] == CANONS
    assert verify_certificate(cert) == (True, [])


def test_stage4_precedent_verifies_scc_and_refutes_bcca():
    good, bad = stage4_certs()
    assert good["result"]["state"] == "VERIFIED"
    assert verify_certificate(good) == (True, [])
    assert bad["result"]["state"] == "REFUTED"
    assert bad["result"]["counterexample"] == \
        bell.GREY_MARKET_WORLD
    assert verify_certificate(bad) == (True, [])


def test_tampered_scheme_sibling_breaks_stage3():
    cert = stage3_cert()
    bad = copy.deepcopy(cert)
    bad["context"]["siblings"][0]["text"] = \
        bad["context"]["siblings"][0]["text"].replace(
            "in Canada", "anywhere")
    ok, problems = verify_certificate(bad)
    assert not ok


def test_tampered_scheme_scope_breaks_stage3():
    cert = stage3_cert()
    bad = copy.deepcopy(cert)
    bad["context"]["scopes"]["scheme"] = {
        "kind": "compare", "var": "distributor_license",
        "op": "==", "value": "foreign_us_licensed"}
    ok, problems = verify_certificate(bad)
    assert not ok


def test_tampered_precedent_date_breaks_stage4():
    good, _bad = stage4_certs()
    bad = copy.deepcopy(good)
    for node in bad["authority_chain"]["graph"]["nodes"]:
        if node["id"] == "scc-2002":
            node["effective_from"] = "2003-04-26"
    ok, problems = verify_certificate(bad)
    assert not ok


def test_no_bell_specific_code_in_the_general_machinery():
    for name in ("kernel.py", "context.py", "authority.py",
                 "canons.py"):
        source = (ROOT / "semantica" / name).read_text(
            encoding="utf-8").lower()
        assert "bell" not in source, name
        assert "expressvu" not in source, name
        assert "distributor_license" not in source, name
        assert "grey" not in source.replace("grey_market", ""), name


def test_demo_script_runs_clean():
    import subprocess
    import sys
    demo = ROOT / "examples" / "bell-expressvu-2002" / "run_bell.py"
    r = subprocess.run([sys.executable, str(demo)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "All four stages" in r.stdout
