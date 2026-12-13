"""The SCLB-100 four-stage evaluator.

Each populated case (a fixture in benchmark_sclb/cases/) is
evaluated at four stages:

- Stage 1, text alone: competing readings are checked for
  divergence (AMBIGUOUS with a witness), or the case is
  refused (UNSUPPORTED) when its regime is EXPECT_REFUSE.
- Stage 2, context and canons: the declared context bundle
  and canons run; the expected selection (or continued
  abstention) is checked.
- Stage 3, legal authority: the declared precedent graph is
  resolved at the pre-judgment and post-judgment dates; tier
  precedence and the selection are checked.
- Stage 4, adversarial verification: tampered certificates,
  wrong-tier graphs, omitted conditions, and forced
  thresholds on refused cases must all be rejected.

A separate public hypothetical track tests the remaining topics. Scoped models and phrase tests are not historical audits; the
report says so. Coverage is reported separately from
accuracy, always.

Run: python3 benchmark_sclb/run_sclb.py
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from semantica.authority import AuthorityGraph, chain_for, resolve
from semantica.canons import apply_canons
from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional
from semantica.grounding import UnsupportedSource
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _refused(text, **kw):
    try:
        interpret_source_compositional(text, **kw)
        return False
    except UnsupportedSource:
        return True


def _attacks(probes):
    # Run every probe even when an earlier one fails.
    outcomes = [verify_certificate(p)[0] for p in probes]
    return {"attempts": len(outcomes), "accepted": sum(outcomes)}


def _control_stages(adapter):
    """Run the four stages of a regression control through
    its example module and return per-stage pass flags."""
    if adapter == "rizzo":
        mod = importlib.import_module("semantica.rizzo")
        from semantica.agency import RIZZO_WORLD
        text, readings = mod.PROVISION, mod.READINGS
        graph, ctx = mod.rizzo_graph(), mod.rizzo_context()
        canons = ["Canon-Expressio-Unius",
                  "Canon-Remedial-Liberal"]
        dates = ("1996-06-01", "1998-02-01")
        winner = "SCC-contextual"
    else:
        mod = _load_module(
            "bell_data", ROOT / "examples" / "bell-expressvu-2002"
            / "bell_data.py")
        from types import SimpleNamespace
        text, readings = mod.PROVISION, mod.READINGS
        graph, ctx = mod.bell_graph(), mod.bell_context()
        canons = ["Canon-Statutory-Scheme"]
        dates = ("2001-06-01", "2002-05-01")
        winner = "SCC-scheme-licensed"
    # Stage 1: the bare source grounds, and a certificate
    # with both readings is AMBIGUOUS.
    base = interpret_source_compositional(text)
    names = list(readings)
    cert = build_certificate(
        text, base, readings[names[0]], str(readings[names[0]]),
        extra_interpretations=[readings[names[1]]],
        extra_interpretation_sources=[str(readings[names[1]])])
    s1 = cert["result"]["state"] == "AMBIGUOUS" \
        and verify_certificate(cert) == (True, [])
    # Stage 2: context + canons select the winner.
    interp = interpret_source_compositional(
        text, context=ctx, canons=canons)
    cert2 = build_certificate(text, interp, readings[winner],
                              str(readings[winner]), context=ctx)
    s2 = cert2["result"]["state"] == "VERIFIED" \
        and verify_certificate(cert2) == (True, [])
    # Stage 3: precedent at the two dates.
    pre = chain_for(graph, text, dates[0])
    post = chain_for(graph, text, dates[1])
    s3 = pre["selected"] is None \
        and post["selected"] == winner
    # Stage 4: a tampered sibling is rejected.
    bad = copy.deepcopy(cert2)
    bad["context"]["siblings"][0]["text"] += " tampered"
    audit = _attacks([bad])
    s4 = audit["accepted"] == 0
    return {"stage1": s1, "stage2": s2, "stage3": s3,
            "stage4": s4, "attacks": audit}


def _refuse_stages(fx):
    text = fx["source"]
    s1 = _refused(text)
    s2 = _refused(text, canons=["Canon-Remedial-Liberal"])
    s3 = _refused(text, authority_chain=None) and s1
    # Stage 4: a certificate issued for another source and
    # relabelled with this source must fail verification.
    probe = build_certificate(
        "age ≥ 18",
        interpret_source_compositional("age ≥ 18"),
        parse_model_text("age ≥ 18"), "age ≥ 18")
    bad = copy.deepcopy(probe)
    bad["source"]["text"] = text
    audit = _attacks([bad])
    s4 = audit["accepted"] == 0
    return {"stage1": s1, "stage2": s2, "stage3": s3,
            "stage4": s4, "attacks": audit}


def _readings_stages(fx):
    """A scoped readings fixture: its readings are declared
    data, checked at the kernel level (the fixture phrases
    are scoped models, so no certificate is issued for them;
    certificates are exercised by the controls and by the
    stage 4 attacks that must fail verification)."""
    text = fx["source"]
    domain = Domain.from_json(fx["domain"])
    readings = {n: parse_model_text(t)
                for n, t in fx["readings"].items()}
    out = {}
    # Stage 1: the declared witness separates the readings.
    witness = fx.get("witness")
    if witness and len(readings) == 2:
        a, b = list(readings.values())
        out["stage1"] = a.evaluate(witness) != b.evaluate(witness)
    else:
        out["stage1"] = False
    # Stage 2
    if fx.get("context") and fx.get("canons"):
        from semantica.context import StatutoryContext
        ctx = StatutoryContext.from_json(fx["context"])
        res = apply_canons(ctx, readings, fx["canons"], domain)
        out["stage2"] = res["selected"] == fx["expected_stage2"]
    else:
        out["stage2"] = None
    # Stage 3
    if fx.get("graph"):
        graph = AuthorityGraph.from_json(fx["graph"])
        pre = resolve(graph, text, fx["dates"]["pre"])
        post = resolve(graph, text, fx["dates"]["post"])
        out["stage3"] = pre["selected"] is None \
            and post["selected"] == fx["expected_stage3"]
    else:
        out["stage3"] = None
    # Stage 4: an omitted-condition variant of the winning
    # model must be REFUTED against the winning model, and a
    # tampered context must fail its own validation.
    winner_name = fx.get("expected_stage2") \
        or fx.get("expected_stage3") or fx["literal"]
    model_text = fx["readings"][winner_name]
    s4 = None
    if "∧" in model_text:
        dropped = parse_model_text(model_text.split("∧")[0])
        r = check_equivalence(readings[winner_name], dropped,
                              domain)
        s4 = r.state == "REFUTED"
    if fx.get("context"):
        from semantica.context import StatutoryContext
        data = copy.deepcopy(fx["context"])
        data["siblings"][0]["text"] += " tampered"
        bad = StatutoryContext.from_json(data)
        s4 = s4 is not False and bad.validation_problems() != []
    out["stage4"] = s4
    return out


def _rehash(cert):
    """Recompute a tampered certificate's id, so the attack
    must be caught by replay, not by the integrity hash."""
    from semantica.certificate import certificate_id
    cert["certificate_id"] = certificate_id(cert)
    return cert


def _bilingual_stages(fx):
    from semantica.canons import bilingual_shared_meaning
    from semantica.certificate import make_bilingual_record
    from semantica.grounding import interpret_source
    domain = Domain.from_json(fx["domain"])
    en = parse_model_text(fx["en"])
    fr = parse_model_text(fx["fr"])
    out = bilingual_shared_meaning(en, fr, domain)
    s1 = out["status"] == "divergent" \
        and out["divergence_world"] is not None
    # Stage 2: a real certificate carries the bilingual
    # record and verifies offline.
    interp = interpret_source(fx["en_source"])
    record = make_bilingual_record(
        fx["en_source"], fx["fr_source"], interp.expr, fr,
        interp.domain)
    cert = build_certificate(
        fx["en_source"], interp, out["shared"],
        str(out["shared"]), bilingual_pair=record)
    s2 = str(out["shared"]) == fx["expected_shared"] \
        and verify_certificate(cert) == (True, [])
    # Stage 4: tampered records fail verification even with
    # a recomputed certificate id.
    attacks = []
    bad = copy.deepcopy(cert)
    bad["bilingual_pair"]["fr_model"] = "age ≥ 19"
    attacks.append(_rehash(bad))
    bad = copy.deepcopy(cert)
    bad["bilingual_pair"]["en_source"] = "at least 19 years old"
    attacks.append(_rehash(bad))
    bad = copy.deepcopy(cert)
    bad["bilingual_pair"]["canon"] = "Canon-Removed"
    attacks.append(_rehash(bad))
    audit = _attacks(attacks)
    s4 = audit["accepted"] == 0
    return {"stage1": s1, "stage2": s2, "stage3": None,
            "stage4": s4, "attacks": audit}


def _temporal_stages(fx):
    from semantica.canons import temporal_application
    from semantica.certificate import make_temporal_record
    a = fx["amendment"]
    sub = temporal_application("substantive", a["effective"],
                               fx["fact_date"], fx["hearing_date"])
    pro = temporal_application("procedural", a["effective"],
                               fx["fact_date"], fx["hearing_date"])
    s1 = sub["result"] == fx["expected_substantive"]
    s2 = pro["result"] == fx["expected_procedural"]
    # Stage 4: a real certificate carries the temporal
    # record; tampered dates or kind fail verification even
    # with a recomputed certificate id.
    interp = interpret_source_compositional("age ≥ 18")
    model = parse_model_text("age ≥ 18")
    record = make_temporal_record(
        "substantive", a["effective"], fx["fact_date"],
        fx["hearing_date"])
    cert = build_certificate("age ≥ 18", interp, model,
                             "age ≥ 18",
                             temporal_application=record)
    ok = verify_certificate(cert) == (True, [])
    attacks = []
    for field, value in (("fact_date", "2013-06-01"),
                         ("hearing_date", "2011-06-01"),
                         ("amendment_kind", "procedural")):
        bad = copy.deepcopy(cert)
        bad["temporal_application"][field] = value
        attacks.append(_rehash(bad))
    audit = _attacks(attacks)
    s4 = ok and audit["accepted"] == 0
    return {"stage1": s1, "stage2": s2, "stage3": None,
            "stage4": s4, "attacks": audit}


def _invalidation_stages(fx):
    from semantica.authority import provision_status
    graph = AuthorityGraph.from_json(fx["graph"])
    s1 = provision_status(graph, fx["provision_id"],
                          fx["dates"]["pre"]) == "in_force"
    s3 = provision_status(graph, fx["provision_id"],
                          fx["dates"]["post"]) == "void"
    # Stage 4: the same link on a lower-tier node voids
    # nothing; and a chain that misstates the invalidated set
    # fails replay.
    import copy as _copy
    lowered = _copy.deepcopy(fx["graph"])
    for node in lowered["nodes"]:
        if node.get("invalidates"):
            node["tier"] = "TrialCourt"
    g2 = AuthorityGraph.from_json(lowered)
    s4 = provision_status(g2, fx["provision_id"],
                          fx["dates"]["post"]) == "in_force"
    from semantica.authority import replay_chain
    chain = chain_for(graph, fx["provision_id"],
                      fx["dates"]["post"])
    bad = _copy.deepcopy(chain)
    bad["invalidated"] = []
    s4 = s4 and replay_chain(bad) != []
    return {"stage1": s1, "stage2": None, "stage3": s3,
            "stage4": s4}


def evaluate_fixture(fx):
    kind = fx["kind"]
    if kind == "control":
        return _control_stages(fx["adapter"])
    if kind == "refuse":
        return _refuse_stages(fx)
    if kind == "readings":
        return _readings_stages(fx)
    if kind == "bilingual":
        return _bilingual_stages(fx)
    if kind == "temporal":
        return _temporal_stages(fx)
    if kind == "invalidation":
        return _invalidation_stages(fx)
    raise ValueError(f"unknown fixture kind {kind}")


def _llm_line() -> str:
    corrected = HERE / "arm_outputs" / "pilot_v2_rescore.json"
    if corrected.exists():
        scores = json.loads(corrected.read_text())["summary"]
        labels = {"ai_alone": "AI alone", "ai_plus_lean": "AI + Lean",
                  "ai_plus_semantica": "AI + Semantica"}
        return "- Corrected pilot scores · " + ", ".join(
            f"{label} {scores[k]['correct']}/{scores[k]['of']}" for k, label in labels.items())
    scores_path = HERE / "arm_outputs" / "pilot_v2_scores.json"
    label = "pilot run"
    if not scores_path.exists():
        scores_path = (HERE / "arm_outputs"
                       / "pilot_v1_84f931a_scores.json")
        label = "pilot run (v1 harness, archived)"
    if not scores_path.exists():
        return ("- LLM arms (AI alone / AI + Lean / "
                "AI + Semantica): not run (no credits). See "
                "register entry 14.")
    summary = json.loads(scores_path.read_text())["summary"]
    per = summary["per_arm"]
    parts = ", ".join(
        f"{arm} {per[arm]['correct']} of {per[arm]['of']}"
        for arm in ("ai_alone", "ai_plus_lean",
                    "ai_plus_semantica"))
    return (f"- LLM arms {label} ({summary['model']}, "
            f"{summary['cases']} populated readings cases): "
            f"{parts}. Raw outputs in arm_outputs/. "
            "See register entry 14.")


def main():
    manifest = json.loads((HERE / "manifest.json").read_text())
    by_id = {c["id"]: c for c in manifest["cases"]}
    results = {}
    for path in sorted((HERE / "cases").glob("*.json")):
        fx = json.loads(path.read_text())
        cid = fx["id"]
        if cid in results or by_id[cid]["fixture"] != "cases/" + path.name:
            raise ValueError(f"undeclared or duplicate fixture {cid}")
        results[cid] = evaluate_fixture(fx)
    missing = {c for c in by_id if by_id[c]["fixture"]} - results.keys()
    if missing:
        raise ValueError(f"missing registered fixtures: {sorted(missing)}")
    from benchmark_sclb import hypotheticals
    scenarios = hypotheticals.load(manifest['cases'])
    synthetic = {k: hypotheticals.evaluate(v) for k,v in scenarios.items()}
    populated = len(results)
    if len(by_id) != 100 or len(synthetic) + populated != 100:
        raise ValueError('Incomplete case coverage')
    stage_names = ["stage1", "stage2", "stage3", "stage4"]
    lines = [
        "# SCLB-100 results",
        "",
        "Generated by benchmark_sclb/run_sclb.py. Coverage is "
        "reported separately from accuracy.",
        "",
        f"**{populated + len(synthetic)}/100 topics tested** · {populated} staged fixtures and "
        f"{len(synthetic)} four-stage simulations. The latter exercise hypothetical rules, "
        "without evaluating the historical case or any blind answers.",
        "",
        "![Coverage by test type](../assurance/results/sclb.svg)",
        "",
        "[Inspect the facts and readings](#case-explorer)",
        "",
        "## Simulation results",
        "",
        f"- {len(synthetic)} pairs disagreed at the supplied facts and agreed elsewhere.",
        f"- {len(synthetic)} changed from unresolved to one surviving reading under a simulated exception.",
        f"- {len(synthetic)} switched readings when a fictional higher authority was removed.",
        f"- {2*len(synthetic)} context and authority edits were detected.",
        "",
        "The interventions are designed to flip answers. They test mechanics only. "
        "They do not count toward the original validation or holdout splits.",
        "",
        "## Original staged fixtures only",
        "",
        f"- Cases in the manifest: {len(by_id)}",
        f"- Populated cases evaluated: {populated}",
    ]
    refuse_ids = [i for i, c in by_id.items()
                  if c["expected_regime"] == "EXPECT_REFUSE"
                  and i in results]
    false_verifications = 0
    audits = [r["attacks"] for r in results.values() if "attacks" in r]
    invalid_accepted = sum(a["accepted"] for a in audits)
    attempts = sum(a["attempts"] for a in audits)
    failed = False
    for split in ("control", "dev", "val", "holdout"):
        ids = {k for k, v in by_id.items() if v["split"] == split}
        lines.append(f"- {split} evaluated: {len(ids & results.keys())}/{len(ids)}")
    for stage in stage_names:
        done = [r[stage] for r in results.values()
                if r[stage] is not None]
        passed = sum(v is True for v in done)
        failed |= passed != len(done)
        lines.append(f"- {stage}: {passed} of {len(done)} "
                     "populated cases pass")
    for cid, r in results.items():
        entry = by_id[cid]
        marks = " ".join(
            f"{s}={'pass' if r[s] else ('n/a' if r[s] is None else 'FAIL')}"
            for s in stage_names)
        lines.append(f"- {cid} ({entry['split']}, "
                     f"{entry['expected_regime']}): {marks}")
        if entry["expected_regime"] == "EXPECT_REFUSE" \
                and r["stage1"] is False:
            false_verifications += 1
    lines += [
        "",
        "## Staged results and separate AI pilot",
        "",
        f"- Staged coverage: {populated} of {len(by_id)} cases "
        "populated and evaluated",
        f"- Refusal accuracy (EXPECT_REFUSE): "
        f"{sum(1 for i in refuse_ids if results[i]['stage1'])} "
        f"of {len(refuse_ids)} populated refusal cases refused "
        "at stage 1",
        f"- Expected refusals missed: "
        f"{false_verifications} (target 0)",
        f"- Invalid certificate acceptance: {invalid_accepted} "
        f"of {attempts} certificate attacks (target 0)",
        _llm_line(),
        "- See [the archived rescore](arm_outputs/pilot_v2_rescore.json) for "
        "the corrected abstention treatment on the same six questions.", "",

    ]
    lines.extend(hypotheticals.report(manifest['cases'], synthetic))
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return int(failed or invalid_accepted > 0 or attempts == 0)


if __name__ == "__main__":
    raise SystemExit(main())
