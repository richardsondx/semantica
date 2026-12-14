"""Semantica command line interface.

Designed for AI agents first: every command is non-interactive, supports
--json where it produces a result, and uses stable exit codes:

  0  VERIFIED / success
  1  REFUTED, or certificate verification failed
  2  usage error, UNSUPPORTED, or INSUFFICIENT
  3  AMBIGUOUS or INCONSISTENT

Project workflow commands (Phase 4) operate on a Semantica project
(a directory with semantica.toml and semantic/bindings.json; see
semantica.project):

  semantica init [DIR]        write semantica.toml + semantic/ skeleton
  semantica doctor [DIR]      toolchain, Lake config, protocol versions;
                              exit 0 healthy, 2 when a mismatch is found
  semantica discover [DIR]    bindings and workspace declarations
  semantica check --changed [--project DIR]
                              compare inputs and recheck all Lean proofs
                              exit 0 all verified, 1 any REFUTED,
                              2 any INSUFFICIENT/UNSUPPORTED/operational
  semantica report [DIR]      JSON report: state and the 13 dimensions
                              per binding; exit 0 unless a binding is
                              REFUTED (1)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .certificate import build_certificate, dumps, verify_certificate
from .grounding import UnsupportedSource, interpret_source
from .kernel import STATES
from .parser import parse_model_text
from .sir import Expr

EXIT = {"VERIFIED": 0, "REFUTED": 1, "UNSUPPORTED": 2, "INSUFFICIENT": 2,
        "AMBIGUOUS": 3, "INCONSISTENT": 3}


def _load_candidate(path: str) -> tuple:
    text = Path(path).read_text(encoding="utf-8")
    if path.endswith(".json"):
        return Expr.from_json(json.loads(text)), text.strip()
    return parse_model_text(text), text.strip()


def _report(cert: dict, as_json: bool) -> int:
    state = cert["result"]["state"]
    if as_json:
        print(json.dumps(cert, indent=2, ensure_ascii=False))
        return EXIT[state]
    ref = Expr.from_json(cert["reference"])
    cand = Expr.from_json(cert["candidate"])
    print(f"SEMANTIC VERIFICATION {'PASSED' if state == 'VERIFIED' else state}")
    print(f"Source:    {cert['source']['text']}")
    print(f"Reference: {ref}")
    print(f"Model:     {cand}")
    for r in cert["result"]["reasons"]:
        print(f"Reason: {r}")
    ce = cert["result"].get("counterexample")
    if ce:
        print("Counterexample:")
        for k, v in ce.items():
            print(f"  {k}: {v}")
        print(f"  Expected (reference): {ref.evaluate(ce)}")
        print(f"  Actual (model):       {cand.evaluate(ce)}")
    if state == "VERIFIED":
        print("✓ Source reference validated")
        print("✓ Formal equivalence verified over the declared domain")
        print("✓ Certificate generated")
        print(f"Scope: {cert['scope']}")
    return EXIT[state]


def _project_exit(outcomes) -> int:
    states = [o.get("state") for o in outcomes]
    if any(s == "REFUTED" for s in states):
        return 1
    if any(s in ("INSUFFICIENT", "UNSUPPORTED", None) for s in states):
        return 2
    return 0


def cmd_check_changed(args) -> int:
    from .project import check_changed
    payload = check_changed(Path(getattr(args, "project", None) or "."))
    if getattr(args, "json", False):
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for o in payload["bindings"]:
            print(f"{o['semantic_id']}: {o['state']} ({o['action']})")
            for r in o.get("reasons", []):
                print(f"  - {r}")
    return _project_exit(payload["bindings"])


def cmd_doctor(args) -> int:
    from .project import doctor
    payload = doctor(Path(args.directory))
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Project: {payload['project_root']}")
        print(f"Toolchain: {payload['toolchain']} "
              f"(tested: {payload['toolchain_tested']})")
        print(f"Lake config: {payload['lakefile']}")
        print(f"SDK protocol: {payload['sdk_protocol_version']}")
        print(f"Bindings found: {payload['bindings_found']}")
        for p in payload["problems"]:
            print(f"Problem: {p}")
        print("Healthy" if payload["healthy"] else "Not healthy")
    return 0 if payload["healthy"] else 2


def cmd_discover(args) -> int:
    from .project import discover
    payload = discover(Path(args.directory))
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print("Bindings:")
        for b in payload["bindings"]:
            print(f"  {b['semantic_id']}: {b['declaration']} "
                  f"(route {b['route']})")
        print("Declarations:")
        for d in payload["declarations"]:
            print(f"  {d['name']} ({d['file']})")
    return 0


def cmd_report(args) -> int:
    from .project import report
    payload = report(Path(args.directory))
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return _project_exit(payload["bindings"]) if payload["bindings"] else 0


def cmd_check(args) -> int:
    if getattr(args, "changed", False):
        return cmd_check_changed(args)
    if not args.source or not args.model:
        print("check needs SOURCE and MODEL, or --changed for the "
              "project workflow")
        return 2
    source_text = Path(args.source).read_text(encoding="utf-8")
    try:
        interpretation = interpret_source(source_text)
    except UnsupportedSource as e:
        msg = {"state": "UNSUPPORTED", "reason": str(e)}
        print(json.dumps(msg) if args.json else f"SEMANTIC VERIFICATION UNSUPPORTED\nReason: {e}")
        return 2
    try:
        candidate, candidate_source = _load_candidate(args.model)
    except Exception as e:  # parse errors are UNSUPPORTED, not crashes
        msg = {"state": "UNSUPPORTED", "reason": f"cannot parse model: {e}"}
        print(json.dumps(msg) if args.json else f"SEMANTIC VERIFICATION UNSUPPORTED\nReason: cannot parse model: {e}")
        return 2
    try:
        assumptions = []
        if args.assume:
            for a in args.assume:
                assumptions.append(parse_model_text(a))
        extras, extra_sources = [], []
        for comp in (args.competing or []):
            expr, src_text = _load_candidate(comp)
            extras.append(expr)
            extra_sources.append(src_text)
        provenance = []
        for origin in (getattr(args, "competing_origin", None) or []):
            provenance.append(Path(origin).read_text(encoding="utf-8"))
        while len(provenance) < len(extras):
            provenance.append("")
    except Exception as e:
        msg = {"state": "UNSUPPORTED", "reason": f"cannot parse assumption or competing model: {e}"}
        print(json.dumps(msg) if args.json else f"SEMANTIC VERIFICATION UNSUPPORTED\nReason: cannot parse assumption or competing model: {e}")
        return 2
    try:
        cert = build_certificate(source_text, interpretation, candidate,
                                 candidate_source, assumptions=assumptions,
                                 extra_interpretations=extras,
                                 extra_interpretation_sources=extra_sources,
                                 extra_interpretation_provenance=provenance,
                                 created_by=args.created_by,
                                 backend=getattr(args, "backend", "exhaustive"))
    except Exception as e:  # e.g. SMT backend requested but z3 missing
        msg = {"state": "UNSUPPORTED", "reason": str(e)}
        print(json.dumps(msg) if args.json else f"SEMANTIC VERIFICATION UNSUPPORTED\nReason: {e}")
        return 2
    out = args.output or "certificate.json"
    Path(out).write_text(dumps(cert), encoding="utf-8")
    code = _report(cert, args.json)
    if not args.json:
        print(f"Certificate: {out} (id {cert['certificate_id'][:16]}...)")
    return code


def cmd_interpret(args) -> int:
    source_text = Path(args.source).read_text(encoding="utf-8")
    try:
        interpretation = interpret_source(source_text)
    except UnsupportedSource as e:
        msg = {"state": "UNSUPPORTED", "reason": str(e)}
        print(json.dumps(msg) if args.json else f"UNSUPPORTED: {e}")
        return 2
    payload = {
        "source": source_text,
        "reference": interpretation.expr.to_json(),
        "reference_text": str(interpretation.expr),
        "domain": interpretation.domain.to_json(),
        "grounding_rules": interpretation.rules_used,
        "evidence_spans": interpretation.spans,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        out = args.output or (args.source + ".sir.json")
        Path(out).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        print(f"Reference interpretation: {interpretation.expr}")
        print(f"Grounding rules (trusted premises): {', '.join(interpretation.rules_used)}")
        print(f"Written: {out}")
    return 0


def cmd_verify(args) -> int:
    cert = json.loads(Path(args.certificate).read_text(encoding="utf-8"))
    if getattr(args, "project", None) is not None:
        from .project import replay_binding
        if args.source:
            print("Project replay reads sources from the trusted workspace.", file=sys.stderr)
            return 2
        ok, issues = replay_binding(args.project, cert)
        if args.json:
            print(json.dumps({"verified": ok, "problems": issues,
                              "statement": cert["scope"] if ok else None}))
        else:
            print("Proof checked: " + cert["scope"] if ok else "Replay failed: " + "; ".join(issues))
        return 0 if ok else 1
    source_text = None
    if args.source:
        source_text = Path(args.source).read_text(encoding="utf-8")
    ok, problems = verify_certificate(cert, source_text=source_text)
    if args.json:
        state = None
        try:
            state = cert["result"]["state"]
        except Exception:
            pass
        print(json.dumps({"verified": ok, "problems": problems,
                          "state": state}, indent=2))
    elif ok:
        print(f"CERTIFICATE VALID — stated result {cert['result']['state']} "
              "follows from the declared evidence, domain and assumptions.")
        print("Verified offline. No LLM or API was used.")
    else:
        print("CERTIFICATE INVALID")
        for p in problems:
            print(f"  - {p}")
    return 0 if ok else 1


def cmd_explain(args) -> int:
    cert = json.loads(Path(args.certificate).read_text(encoding="utf-8"))
    print(f"Certificate: {cert['certificate_id']}")
    print(f"Version: {cert['version']}   Level: {cert['certification_level']}")
    print(f"Scope: {cert['scope']}")
    print(f"Source (sha256 {cert['source']['sha256'][:16]}...): {cert['source']['text']}")
    print("Grounding rules (trusted premises):")
    for g in cert["grounding_rules"]:
        print(f"  - {g['id']}: {g['description']}")
        print(f"    Premise: {g['trusted_premise']}")
    print("Evidence spans:")
    for s in cert["evidence_spans"]:
        print(f"  - [{s['start']}:{s['end']}] {s['text']!r} via {s.get('rule', '?')}")
    for note in cert.get("interpretation_notes", []):
        print(f"Interpretation note: {note}")
    print(f"Assumptions declared: {len(cert.get('assumptions', []))}")
    for a in cert.get("assumptions", []):
        print(f"  - {Expr.from_json(a)}")
    print(f"Method: {cert['method']}")
    print(f"Worlds checked: {cert['result']['worlds_checked']} "
          f"(admissible: {cert['result']['admissible_worlds']})")
    print(f"Result: {cert['result']['state']}")
    for r in cert["result"]["reasons"]:
        print(f"  - {r}")
    if cert["result"].get("counterexample"):
        print(f"Counterexample: {json.dumps(cert['result']['counterexample'], sort_keys=True)}")
    return 0


def cmd_challenge(args) -> int:
    cert = json.loads(Path(args.certificate).read_text(encoding="utf-8"))
    reference = Expr.from_json(cert["reference"])
    candidate = Expr.from_json(cert["candidate"])
    if args.counterexample:
        world = json.loads(args.counterexample)
        from .certificate import _in_domain
        from .sir import Domain
        domain = Domain.from_json(cert["domain"])
        assumptions = [Expr.from_json(a) for a in cert.get("assumptions", [])]
        if not _in_domain(world, domain):
            print("CHALLENGE INVALID — the world lies outside the "
                  "certificate's declared domain.")
            return 1
        if not all(a.evaluate(world) for a in assumptions):
            print("CHALLENGE INVALID — the world does not satisfy the "
                  "certificate's declared assumptions (inadmissible).")
            return 1
        r, c = reference.evaluate(world), candidate.evaluate(world)
        if r != c:
            print(f"CHALLENGE VALID — world {json.dumps(world, sort_keys=True)} "
                  f"distinguishes reference ({r}) from candidate ({c}).")
            return 0
        print("CHALLENGE INVALID — the two representations agree at that world.")
        return 1
    if args.model:
        challenger, _ = _load_candidate(args.model)
        from .kernel import check_equivalence
        from .sir import Domain
        result = check_equivalence(
            reference, challenger, Domain.from_json(cert["domain"]),
            assumptions=[Expr.from_json(a) for a in cert.get("assumptions", [])],
            source_text=cert["source"]["text"],
            spans=cert["evidence_spans"])
        print(f"Competing interpretation check: {result.state}")
        for r in result.reasons:
            print(f"  - {r}")
        return EXIT[result.state]
    print("challenge needs --counterexample WORLD_JSON or --model FILE")
    return 2


def _load_bundle(path: str):
    """Load a bundle file. Returns (bundle, problems); the
    bundle is None when the file cannot be read or parsed."""
    from .bundle import (InterpretationBundle,
                         validate_bundle_data)
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as e:
        return None, [f"cannot read bundle: {e}"]
    problems = validate_bundle_data(data)
    if problems:
        return None, problems
    try:
        return InterpretationBundle.from_json(data), []
    except Exception as e:
        return None, [f"cannot build bundle: {e}"]


def _bundle_scope_exit(assessment) -> int:
    return 0 if assessment["scope_result"] == "SUPPORTED" else 2


def cmd_bundle_validate(args) -> int:
    from .bundle import validate_bundle
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 1
    problems = validate_bundle(bundle)
    if args.json:
        print(json.dumps({"valid": not problems,
                          "problems": problems}, indent=2))
    elif problems:
        print("BUNDLE INVALID")
        for p in problems:
            print(f"  - {p}")
    else:
        print(f"BUNDLE VALID — {bundle.interpretation_id} "
              f"({bundle.schema_version})")
    return 0 if not problems else 1


def cmd_bundle_explain(args) -> int:
    from .completeness import assess_bundle
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    a = assess_bundle(bundle)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False,
                         default=str))
        return _bundle_scope_exit(a)
    print(f"Interpretation: {bundle.interpretation_id}")
    print(f"Source: {bundle.source_document} "
          f"({bundle.source_version})")
    print(f"Jurisdiction: {bundle.jurisdiction}   "
          f"Date: {bundle.effective_date or 'not stated'}")
    print(f"Claim: the expression {bundle.semantic_expression} "
          f"over the declared domain")
    if bundle.modality:
        print(f"Modality: {bundle.modality}")
    print(f"Claimed scope: {a['claimed_scope']}   "
          f"Supported scope: {a['supported_scope']}   "
          f"Result for the claimed scope: {a['scope_result']}")
    print("Premises:")
    for p in bundle.premises:
        print(f"  - [{p.kind}] {p.id}: {p.statement}")
    print("Dependencies:")
    for dep_id, s in a["dependencies"]["statuses"].items():
        print(f"  - {dep_id}: {s['kind']} on {s['target']} "
              f"via {s['reference_form']} — "
              f"{s['effective_status']}")
    for f in a["dependencies"]["findings"]:
        print(f"  - finding: {f['kind']} over "
              f"{', '.join(f['items'])}: {f['consequence']}")
    print("Competing readings:")
    for r in bundle.competing_interpretations:
        print(f"  - {r.name} [{r.origin_kind}] {r.expression}")
    c = a["conclusion"]
    print(f"Governing reading at the bundle date: "
          f"{c['governing_reading']}")
    print(f"The bundle expression is the reading: "
          f"{c['expression_reading']}")
    for d in c["disagreements"]:
        print(f"  - disagrees with {d['reading']} "
              f"(counterexample: {d['counterexample']})")
    print("What would cause this interpretation to fail:")
    blockers = a["depends_on"]["unresolved_dependencies"]
    if blockers:
        for dep_id in blockers:
            print(f"  - dependency {dep_id} stays unresolved")
    for f in a["completeness"]["findings"]:
        print(f"  - {f['check']}: {f['consequence']}")
    if not blockers and not a["completeness"]["findings"]:
        print("  - nothing in the declared evidence; the "
              "claim rests on the premises above")
    print(f"Result depends on premises: "
          f"{', '.join(a['depends_on']['premises']) or 'none'}")
    return _bundle_scope_exit(a)


def cmd_bundle_evidence(args) -> int:
    from .provenance import evidence_report
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    report = evidence_report(bundle)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if not report["problems"] else 2
    print(f"Evidence for {bundle.interpretation_id}")
    print("Provenance:")
    for link in report["provenance"]["links"]:
        origins = (link["spans"] + link["rules"]
                   + link["premises"])
        print(f"  - {link['node']} ({link['expression']}): "
              f"{', '.join(origins)}")
    print("Clause coverage:")
    for c in report["coverage"]["clauses"]:
        print(f"  - {c['clause_id']}: "
              f"{c['disposition'] or 'NO DISPOSITION'} — "
              f"{c['text']!r}")
    for p in report["problems"]:
        print(f"  - problem: {p}")
    print(f"Coverage complete: "
          f"{report['coverage']['complete']}")
    return 0 if not report["problems"] else 2


def cmd_bundle_dependencies(args) -> int:
    from .dependencies import analyze_dependencies
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    report = analyze_dependencies(bundle)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print(f"Dependencies of {bundle.interpretation_id}")
    for dep_id, s in report["statuses"].items():
        print(f"  - {dep_id}: {s['kind']} on {s['target']} "
              f"via {s['reference_form']} — declared "
              f"{s['declared_status']}, effective "
              f"{s['effective_status']}")
    for g in report["graph"]["governs"]:
        print(f"  - governs: {g['governor']} governs "
              f"{g['governed']} (via {g['via']})")
    for f in report["findings"]:
        print(f"  - finding: {f['kind']} over "
              f"{', '.join(f['items'])}: {f['consequence']}")
    if report["whole_provision_blockers"]:
        print("Whole-provision scope blocked by: "
              + ", ".join(report["whole_provision_blockers"]))
    else:
        print("No dependency blocks the whole-provision "
              "scope.")
    return 0


def cmd_bundle_completeness(args) -> int:
    from .completeness import assess_bundle
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    a = assess_bundle(bundle)
    if args.json:
        print(json.dumps(a["completeness"], indent=2,
                         ensure_ascii=False))
        return _bundle_scope_exit(a)
    print(f"Completeness of {bundle.interpretation_id}")
    if not a["completeness"]["findings"]:
        print("  - no findings")
    for f in a["completeness"]["findings"]:
        print(f"  - {f['check']} [{f['item']}]: "
              f"{f['consequence']} (blocks {f['blocks']})")
    print(f"Claimed scope: {a['claimed_scope']}   "
          f"Supported scope: {a['supported_scope']}   "
          f"Result: {a['scope_result']}")
    return _bundle_scope_exit(a)


def _challenge_summary(result) -> None:
    for label in ("before", "after"):
        a = result[label]
        c = a["conclusion"]
        premises = ", ".join(a["depends_on"]["premises"]) \
            or "none"
        blockers = ", ".join(
            a["depends_on"]["unresolved_dependencies"]) \
            or "none"
        print(f"{label}: governing reading "
              f"{c['governing_reading']}, expression reading "
              f"{c['expression_reading']}, supported scope "
              f"{a['supported_scope']}, result for the "
              f"claimed scope {a['scope_result']}")
        print(f"{label} depends on premises: {premises}; "
              f"unresolved dependencies: {blockers}")


def cmd_bundle_challenge(args) -> int:
    from .challenge import remove_premise, replace_reading
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    try:
        if args.remove_premise:
            result = remove_premise(bundle, args.remove_premise)
        elif args.replace_reading:
            other, problems = _load_bundle(args.replace_reading)
            if other is None:
                for p in problems:
                    print(f"INVALID: {p}")
                return 2
            result = replace_reading(bundle, other)
        else:
            print("bundle challenge needs --remove-premise ID "
                  "or --replace-reading BUNDLE")
            return 2
    except (KeyError, ValueError) as e:
        print(f"CHALLENGE INVALID — {e}")
        return 2
    payload = {k: v for k, v in result.items() if k != "bundle"}
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False,
                         default=str))
    else:
        print(f"Challenge: {result['operation']} on "
              f"{bundle.interpretation_id}")
        if result["operation"] == "remove-premise":
            removed = ", ".join(result["removed_items"]) \
                or "none"
            print(f"Removed premise: {result['premise']}")
            print(f"Items that left with it: {removed}")
        else:
            print(f"Reading adopted: {result['reading']}")
        _challenge_summary(result)
        print("The original bundle is unchanged.")
    return _bundle_scope_exit(result["after"])


def cmd_bundle_compare(args) -> int:
    from .challenge import compare_bundles
    a, problems = _load_bundle(args.bundle_a)
    if a is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    b, problems = _load_bundle(args.bundle_b)
    if b is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    report = compare_bundles(a, b)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for side in ("a", "b"):
            c = report[side]
            print(f"{c['interpretation_id']}: "
                  f"{c['expression']} — claimed "
                  f"{c['claimed_scope']}, supported "
                  f"{c['supported_scope']}, governing "
                  f"{c['governing_reading']}")
        print("Agreements:")
        for item in report["agreements"]:
            print(f"  - {item}")
        print("Disagreements:")
        for item in report["disagreements"]:
            print(f"  - {item}")
    return 0 if not report["disagreements"] else 1


def cmd_bundle_sensitivity(args) -> int:
    from .sensitivity import (analyze_bundle,
                              load_declared_variants)
    bundle, problems = _load_bundle(args.bundle)
    if bundle is None:
        for p in problems:
            print(f"INVALID: {p}")
        return 2
    try:
        declared = load_declared_variants()
    except Exception:
        declared = []
    cert = analyze_bundle(bundle, declared)
    if args.json:
        print(json.dumps(cert, indent=2, ensure_ascii=False,
                         default=str))
        return 0
    print(f"Sensitivity of {cert['interpretation_id']}")
    print(f"Stability classification: "
          f"{cert['stability_classification']}")
    controlling = [r for r in cert["premise_ranking"]
                   if r["removal_effect_level"] > 0]
    if controlling:
        for row in controlling:
            print(f"Controlling premise: {row['premise']} — "
                  f"removing it: {row['removal_effect']}")
    else:
        print("Controlling premises: none; removing any "
              "single premise leaves the conclusion "
              "unchanged.")
    for w in cert["witnesses"]:
        if w["separated"]:
            print(f"Witness {w['a']} against {w['b']}: "
                  f"separated ({w['kind']}); smallest "
                  f"separating world "
                  f"{json.dumps(w['smallest_world'], sort_keys=True, default=str)}")
        else:
            print(f"Witness {w['a']} against {w['b']}: "
                  "no separating world in the declared "
                  "domain")
    for conflict in cert["conflicts"]:
        print(f"Conflict ({conflict['kind']}): "
              f"{conflict['consequence']}")
    print(f"Certificate id: {cert['certificate_id']}")
    return 0


_DEMO_SOURCE = "A person must be at least 18 years old."
_DEMO_FAULTY = "def eligible (age : Nat) : Prop :=\n  must(age > 18)"
_DEMO_CORRECT = "def eligible (age : Nat) : Prop :=\n  must(age ≥ 18)"


def cmd_demo(args) -> int:
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    src = outdir / "source.txt"
    src.write_text(_DEMO_SOURCE + "\n", encoding="utf-8")
    print("Semantica demonstration")
    print(f"Source: {_DEMO_SOURCE}")
    print()
    codes = []
    for label, model_text, fname in (
            ("Faulty formalization", _DEMO_FAULTY, "model-faulty.lean"),
            ("Corrected formalization", _DEMO_CORRECT, "model.lean")):
        mp = outdir / fname
        mp.write_text(model_text + "\n", encoding="utf-8")
        print(f"--- {label}: {model_text.splitlines()[-1].strip()}")
        sub = argparse.Namespace(
            source=str(src), model=str(mp), output=str(outdir / f"certificate-{fname}.json"),
            json=False, assume=None, competing=None, created_by="semantica-demo")
        codes.append(cmd_check(sub))
        print()
    ok, problems = verify_certificate(
        json.loads((outdir / "certificate-model.lean.json").read_text(encoding="utf-8")))
    print(f"Offline verification of the corrected certificate: "
          f"{'VALID' if ok else 'INVALID ' + str(problems)}")
    print(f"Files written under {outdir}/ — try: semantica verify {outdir}/certificate-model.lean.json")
    # Demo succeeds when the faulty model is REFUTED (1) and the corrected
    # model is VERIFIED (0) and its certificate verifies offline.
    return 0 if codes == [1, 0] and ok else 1


def cmd_init(args) -> int:
    d = Path(args.directory)
    d.mkdir(parents=True, exist_ok=True)
    from .project import init_project
    project = init_project(d, project_id=getattr(args, "project_id", None)
                           or d.resolve().name or "my-project")
    if getattr(args, "json", False):
        print(json.dumps(project, indent=2, ensure_ascii=False))
    else:
        for rel in project["created"]:
            print(f"created: {d / rel}")
        for rel in project["skipped"]:
            print(f"exists, skipped: {d / rel}")
    files = {
        "source.txt": _DEMO_SOURCE + "\n",
        "model.lean": _DEMO_CORRECT + "\n",
        "README-semantica.md": (
            "# Semantica project\n\n"
            "Run:\n\n"
            "    semantica check source.txt model.lean\n"
            "    semantica verify certificate.json\n"
            "    semantica explain certificate.json\n"),
    }
    quiet = getattr(args, "json", False)
    for name, content in files.items():
        p = d / name
        if p.exists() and not args.force:
            if not quiet:
                print(f"exists, skipped: {p}")
            continue
        p.write_text(content, encoding="utf-8")
        if not quiet:
            print(f"created: {p}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="semantica",
        description="Verify what you mean. Proof-carrying semantic "
                    "verification for natural language.")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("demo", help="run the built-in demonstration (no API key required)")
    p.add_argument("--output-dir", default="semantica-demo")
    p.set_defaults(fn=cmd_demo)

    p = sub.add_parser("init", help="initialize a Semantica project")
    p.add_argument("directory", nargs="?", default=".")
    p.add_argument("--force", action="store_true")
    p.add_argument("--project-id", help="project id for semantica.toml")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("doctor", help="check a project's toolchain, Lake "
                       "config and protocol versions")
    p.add_argument("directory", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_doctor)

    p = sub.add_parser("discover", help="list a project's bindings and "
                       "workspace declarations")
    p.add_argument("directory", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_discover)

    p = sub.add_parser("report", help="JSON report: state and the 13 "
                       "dimensions per binding")
    p.add_argument("directory", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_report)

    p = sub.add_parser("interpret", help="propose a reference semantic representation for a source")
    p.add_argument("source")
    p.add_argument("--output")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_interpret)

    p = sub.add_parser("check", help="check a formalization against a source")
    p.add_argument("source", nargs="?")
    p.add_argument("model", nargs="?")
    p.add_argument("--changed", action="store_true",
                   help="compare stored inputs and recheck every proof in a trusted workspace")
    p.add_argument("--project", help="project directory for --changed "
                   "(default: current directory)")
    p.add_argument("--output", help="certificate path (default certificate.json)")
    p.add_argument("--assume", action="append",
                   help="declared assumption expression, repeatable")
    p.add_argument("--competing-origin", action="append",
                   help="source text file a competing interpretation was "
                        "grounded from, repeatable, in --competing order; "
                        "required for a Level 5 robustness claim")
    p.add_argument("--competing", action="append",
                   help="competing interpretation model file, repeatable; "
                        "if it disagrees with the reference anywhere in the "
                        "domain, the result is AMBIGUOUS")
    p.add_argument("--created-by", help="provenance label; ignored by verification")
    p.add_argument("--backend", choices=["exhaustive", "smt"], default="exhaustive",
                   help="smt cross-checks the verdict with Z3 (needs z3-solver) "
                        "and records the method in the certificate")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("explain", help="inspect the evidence, assumptions and certificate")
    p.add_argument("certificate", nargs="?", default="certificate.json")
    p.set_defaults(fn=cmd_explain)

    p = sub.add_parser("verify", help="verify a certificate offline (no LLM, no API)")
    p.add_argument("certificate")
    p.add_argument("--source", help="also check the certificate against this source file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--project", help="recheck a Lean proof in this trusted Lake workspace")
    p.set_defaults(fn=cmd_verify)

    p = sub.add_parser("challenge", help="submit a counterexample or competing interpretation")
    p.add_argument("certificate")
    p.add_argument("--counterexample", help='world as JSON, e.g. \'{"age": 18}\'')
    p.add_argument("--model", help="competing formalization file")
    p.set_defaults(fn=cmd_challenge)

    p = sub.add_parser(
        "bundle",
        help="work with an evidence-carrying interpretation "
             "bundle: validate, explain, evidence, "
             "dependencies, completeness, challenge, compare, "
             "sensitivity")
    bsub = p.add_subparsers(dest="bundle_command", required=True)

    bp = bsub.add_parser("validate", help="check a bundle against the schema")
    bp.add_argument("bundle")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_validate)

    bp = bsub.add_parser("explain", help="a human-readable account of the bundle")
    bp.add_argument("bundle")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_explain)

    bp = bsub.add_parser("evidence", help="the provenance graph and clause coverage")
    bp.add_argument("bundle")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_evidence)

    bp = bsub.add_parser("dependencies", help="the dependency graph with resolution status")
    bp.add_argument("bundle")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_dependencies)

    bp = bsub.add_parser("completeness", help="the evidence completeness checks")
    bp.add_argument("bundle")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_completeness)

    bp = bsub.add_parser("challenge", help="reassess a copy of the bundle without a premise or under a competing reading")
    bp.add_argument("bundle")
    bp.add_argument("--remove-premise",
                    help="id of the premise to remove")
    bp.add_argument("--replace-reading",
                    help="bundle file naming a competing "
                         "reading or carrying a replacement "
                         "expression over the same source")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_challenge)

    bp = bsub.add_parser("compare", help="two bundles side by side")
    bp.add_argument("bundle_a")
    bp.add_argument("bundle_b")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_compare)

    bp = bsub.add_parser("sensitivity", help="the sensitivity certificate for a bundle: variants, witnesses, premise ranking, conflicts")
    bp.add_argument("bundle")
    bp.add_argument("--json", action="store_true")
    bp.set_defaults(fn=cmd_bundle_sensitivity)

    args = ap.parse_args(argv)
    from .binding import BindingError
    try:
        return args.fn(args)
    except (BindingError, json.JSONDecodeError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
