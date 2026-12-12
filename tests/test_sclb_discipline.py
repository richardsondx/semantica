"""SCLB-100 discipline: split counts, the holdout lock, the
zero-case-branch rule, the statistics, the arm harness's
honest skip, and the five generalized layers.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

from benchmark_sclb.arm_runner import build_prompt, run_arms
from benchmark_sclb.stats import mcnemar_exact, paired_table, wilson_interval

ROOT = Path(__file__).resolve().parents[1]
SCLB = ROOT / "benchmark_sclb"


def _manifest():
    return json.loads((SCLB / "manifest.json").read_text())


def test_split_counts_and_categories():
    cases = _manifest()["cases"]
    assert len(cases) == 100
    assert Counter(c["split"] for c in cases) == {
        "control": 2, "dev": 18, "val": 20, "holdout": 60}
    cats = Counter(c["category"] for c in cases)
    assert cats == {i: 10 for i in range(1, 11)}
    assert cases[0]["name"].startswith("Rizzo")
    assert cases[1]["name"].startswith("Bell ExpressVu")


def test_holdout_lock_matches_the_manifest():
    lock = json.loads((SCLB / "HOLDOUT_LOCK.json").read_text())
    assert len(lock["entries"]) == 60
    for entry in _manifest()["cases"]:
        if entry["split"] != "holdout":
            continue
        canon = json.dumps(entry, sort_keys=True,
                           ensure_ascii=False)
        digest = hashlib.sha256(canon.encode("utf-8")).hexdigest()
        assert lock["entries"][entry["id"]] == digest, entry["id"]


def test_no_case_names_in_the_general_machinery():
    tokens = ["rizzo", "expressvu", "oakes", "vavilov",
              "sattva", "daoust", "mcintosh", "dineley",
              "piekut", "khill", "spencer", "kanthasamy",
              "heller", "hydro", "carter", "bell"]
    import re
    for name in ("kernel.py", "context.py", "authority.py",
                 "canons.py", "certificate.py"):
        source = (ROOT / "semantica" / name).read_text(
            encoding="utf-8").lower()
        for token in tokens:
            assert not re.search(rf"\b{token}\b", source), \
                (name, token)


def test_wilson_interval_matches_the_published_example():
    lo, hi = wilson_interval(90, 100)
    assert abs(lo - 0.826) < 0.002
    assert abs(hi - 0.945) < 0.002
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_mcnemar_exact_known_values():
    assert mcnemar_exact(0, 0) == 1.0
    # 9 vs 1 discordant: 2 * (C(10,0) + C(10,1)) / 2^10
    assert abs(mcnemar_exact(9, 1) - 22 / 1024) < 1e-12
    table = paired_table([True, True, False], [True, False, False])
    assert table["both_right"] == 1 and table["a_only"] == 1
    assert table["b_only"] == 0 and table["both_wrong"] == 1


def test_arm_runner_skips_honestly_without_a_key():
    out = run_arms([], live=False)
    assert out["status"] == "not run (no credits)"
    prompt = build_prompt(
        {"source": "age ≥ 18", "readings": {"a": "age ≥ 18"}},
        "ai_plus_semantica")
    assert "age ≥ 18" in prompt and "certificate" in prompt


def test_populated_fixtures_all_pass_their_stages():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "run_sclb", SCLB / "run_sclb.py")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    fixtures = [json.loads(p.read_text())
                for p in sorted((SCLB / "cases").glob("*.json"))]
    manifest = json.loads((SCLB / "manifest.json").read_text())
    declared = [c for c in manifest["cases"] if c["fixture"]]
    assert len(fixtures) == len(declared)
    for fx in fixtures:
        stages = runner.evaluate_fixture(fx)
        for stage, value in stages.items():
            assert value is not False, (fx["id"], stage)


def test_bilingual_shared_meaning():
    from semantica.canons import bilingual_shared_meaning
    from semantica.parser import parse_model_text
    from semantica.sir import Domain
    domain = Domain.from_json({"variables": {
        "age": {"type": "int", "values": list(range(31))}}})
    out = bilingual_shared_meaning(parse_model_text("age ≥ 18"),
                                   parse_model_text("age > 18"),
                                   domain)
    assert out["status"] == "divergent"
    assert out["divergence_world"] == {"age": 18}
    assert out["shared"].evaluate({"age": 18}) is False
    assert out["shared"].evaluate({"age": 19}) is True


def test_strict_penal_is_a_fallback_under_the_ordered_pipeline():
    from semantica.canons import apply_canons
    from semantica.context import ContextSection, StatutoryContext
    from semantica.parser import parse_model_text
    from semantica.sir import Domain
    domain = Domain.from_json({"variables": {
        "notice_given": {"type": "bool", "values": [False, True]},
        "notice_in_writing": {"type": "bool",
                              "values": [False, True]}}})
    readings = {"broad": parse_model_text("notice_given"),
                "strict": parse_model_text(
                    "notice_given ∧ notice_in_writing")}
    plain = StatutoryContext(
        primary=ContextSection(id="p", text="x", uri="",
                               role="primary"),
        siblings=[])
    out = apply_canons(plain, readings,
                       ["Canon-Strict-Penal-Construction"],
                       domain, ordered=True)
    assert out["selected"] is None  # no penal marker, no trigger
    penal = StatutoryContext(
        primary=ContextSection(id="p", text="x", uri="",
                               role="primary"),
        siblings=[ContextSection(id="m", text="an offence",
                                 uri="", role="penal")])
    out = apply_canons(penal, readings,
                       ["Canon-Strict-Penal-Construction",
                        "Canon-Statutory-Scheme"],
                       domain, ordered=True)
    assert out["applied"][0] == "Canon-Statutory-Scheme"
    assert out["selected"] == "strict"


def test_temporal_application():
    from semantica.canons import temporal_application
    sub = temporal_application("substantive", "2012-01-01",
                               "2011-06-01", "2012-06-01")
    pro = temporal_application("procedural", "2012-01-01",
                               "2011-06-01", "2012-06-01")
    assert sub["result"] == "does_not_apply"
    assert pro["result"] == "applies"
    unk = temporal_application("unknown", "2012-01-01",
                               "2011-06-01", "2012-06-01")
    assert unk["result"] == "undecided"


def test_constitutional_invalidation_and_replay():
    from semantica.authority import (AuthorityGraph, chain_for,
                                     provision_status, replay_chain)
    graph = AuthorityGraph.from_json({"nodes": [{
        "id": "n1", "citation": "c", "tier": "Constitutional",
        "provision": "p1", "reading": "void",
        "effective_from": "2015-02-06", "superseded_on": None,
        "overrules": [], "invalidates": ["p1"]}]})
    assert provision_status(graph, "p1", "2014-01-01") == "in_force"
    assert provision_status(graph, "p1", "2016-01-01") == "void"
    chain = chain_for(graph, "p1", "2016-01-01")
    assert chain["invalidated"] == ["p1"]
    assert replay_chain(chain) == []
    chain["invalidated"] = []
    assert replay_chain(chain) != []


def test_document_context_round_trip_and_tamper():
    from semantica.context import (ContextSection, DocumentContext)
    from semantica.sir import Expr
    ctx = DocumentContext(
        primary=ContextSection(id="clause", text="the clause",
                               uri="", role="primary"),
        siblings=[ContextSection(id="matrix", text="the matrix",
                                 uri="", role="scheme")],
        scheme_scope=Expr.compare("price_index", "==",
                                  "commodity_index"))
    again = DocumentContext.from_json(ctx.to_json())
    assert again.kind == "contract"
    assert again.validation_problems() == []
    data = ctx.to_json()
    data["siblings"][0]["text"] = "a different matrix"
    bad = DocumentContext.from_json(data)
    assert bad.validation_problems() != []


def test_bilingual_and_temporal_records_replay_and_tamper():
    import copy as _copy
    from semantica.certificate import (build_certificate,
                                       certificate_id,
                                       make_bilingual_record,
                                       make_temporal_record,
                                       verify_certificate)
    from semantica.compositional import interpret_source_compositional
    from semantica.grounding import interpret_source
    from semantica.parser import parse_model_text

    interp = interpret_source("A person must be at least 18 years old.")
    fr = parse_model_text("age > 18")
    from semantica.canons import bilingual_shared_meaning
    shared = bilingual_shared_meaning(interp.expr, fr,
                                      interp.domain)["shared"]
    record = make_bilingual_record(
        "A person must be at least 18 years old.", "plus de 18 ans",
        interp.expr, fr, interp.domain)
    cert = build_certificate(
        "A person must be at least 18 years old.", interp, shared,
        str(shared), bilingual_pair=record)
    assert verify_certificate(cert) == (True, [])
    bad = _copy.deepcopy(cert)
    bad["bilingual_pair"]["fr_model"] = "age ≥ 19"
    bad["certificate_id"] = certificate_id(bad)
    assert verify_certificate(bad)[0] is False

    interp2 = interpret_source_compositional("age ≥ 18")
    model = parse_model_text("age ≥ 18")
    trec = make_temporal_record("substantive", "2012-01-01",
                                "2011-06-01", "2012-06-01")
    cert2 = build_certificate("age ≥ 18", interp2, model,
                              "age ≥ 18", temporal_application=trec)
    assert verify_certificate(cert2) == (True, [])
    for field, value in (("fact_date", "2013-06-01"),
                         ("hearing_date", "2011-06-01"),
                         ("amendment_kind", "procedural")):
        bad = _copy.deepcopy(cert2)
        bad["temporal_application"][field] = value
        bad["certificate_id"] = certificate_id(bad)
        assert verify_certificate(bad)[0] is False, field


def test_contract_kind_is_distinct_and_preserved():
    import json as _json
    fixture = _json.loads(
        (SCLB / "cases" / "sclb-091.json").read_text())
    assert fixture["context"]["kind"] == "contract"
    from semantica.context import DocumentContext
    ctx = DocumentContext.from_json(fixture["context"])
    assert ctx.kind == "contract"
    assert ctx.to_json()["kind"] == "contract"
    assert ctx.validation_problems() == []
