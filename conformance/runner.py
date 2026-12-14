"""Shared conformance runner for the Phase 5 consumer projects.

Consumer-side code only. It uses the PUBLIC Semantica surfaces:
`semantica.api` (the SDK), `semantica.binding` (the binding
protocol), `semantica.workspace` (the workspace bridge),
`semantica.registry` (cross-project URNs), `semantica.parser` /
`semantica.sir` (declared SIR interpretations, the same modules
the SDK's own examples use), and the `semantica` CLI for the
project workflow (routes B and C, doctor, report). No Semantica
internals beyond those surfaces are imported.

Each consumer's `run_conformance.py` supplies a CONFIG dict and
calls `run(CONFIG)`. Every acceptance item is recorded as
pass/fail with evidence in `results.json` next to the consumer,
and the process exits nonzero when any item fails.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from semantica.api import SemanticProject  # noqa: E402
from semantica.envelope import check_integrity
from semantica.binding import load_bindings  # noqa: E402
from semantica.parser import parse_expression  # noqa: E402
from semantica.registry import (  # noqa: E402
    check_dependency_freshness, resolve_dependency)
from semantica.sir import Expr, int_domain  # noqa: E402
from semantica.workspace import resolve_declaration  # noqa: E402


def run(config: dict) -> int:
    here = Path(config["here"]).resolve()
    items: list = []

    def record(name, ok, evidence):
        items.append({"item": name, "pass": bool(ok),
                      "evidence": str(evidence)})
        print(f"{'PASS' if ok else 'FAIL'} {name}: {evidence}")

    project = SemanticProject.open(here)

    # -- binding manifests validate under the public protocol
    try:
        main_bindings = load_bindings(here / "semantic" / "bindings.json")
        route_a_bindings = load_bindings(
            here / "semantic" / "bindings-route-a.json")
        record("binding-manifests-validate", True,
               f"{len(main_bindings)} workflow bindings, "
               f"{len(route_a_bindings)} route A bindings")
    except Exception as exc:  # a broken manifest fails the consumer
        record("binding-manifests-validate", False, exc)
        return _finish(here, items)

    # -- route A, grounded source text (optional per consumer)
    envelope = None
    grounded = config.get("grounded")
    if grounded:
        resolved = resolve_declaration(
            here, grounded["module"], grounded["declaration"])
        record("route-a-workspace-resolution",
               resolved.status == "ok",
               f"status={resolved.status} sir={resolved.sir} "
               f"reason={resolved.reason}")
        if resolved.status == "ok":
            interpretation = project.interpret(grounded["source"])
            candidate = Expr.from_json(resolved.sir)
            result = project.verify_expressions(
                interpretation.expr, candidate, interpretation.domain)
            record("route-a-verified", result.state == "VERIFIED",
                   f"state={result.state}")
            wrong = project.verify(
                grounded["source"], grounded["wrong_model_text"])
            record("route-a-refuted-with-counterexample",
                   wrong.state == "REFUTED" and
                   wrong.counterexample == grounded["counterexample"],
                   f"state={wrong.state} "
                   f"counterexample={wrong.counterexample}")
            cert_result = project.verify(
                grounded["source"], grounded["model_text"])
            envelope = project.export_envelope(
                cert_result, binding_id=grounded["binding_id"],
                declaration=grounded["declaration"],
                module=grounded["module"],
                toolchain=resolved.toolchain,
                scope=grounded["scope"], source_text=grounded["source"],
                interpretation_repr=grounded["model_text"],
                declaration_fingerprint=resolved.declaration_fingerprint)
            _envelope_items(record, project, envelope, grounded)

    # -- route A, declared SIR interpretations
    for check in config.get("sir_checks", []):
        resolved = resolve_declaration(here, check["module"],
                                       check["declaration"])
        if resolved.status != "ok":
            record(f"sir-{check['id']}-resolution", False,
                   f"status={resolved.status} reason={resolved.reason}")
            continue
        candidate = Expr.from_json(resolved.sir)
        domain = int_domain(check["var"], check["lo"], check["hi"])
        result = project.verify_expressions(
            parse_expression(check["reference"]), candidate, domain)
        record(f"sir-{check['id']}-verified",
               result.state == "VERIFIED",
               f"state={result.state} sir={resolved.sir}")
        wrong = project.verify_expressions(
            parse_expression(check["wrong"]), candidate, domain)
        record(f"sir-{check['id']}-refuted",
               wrong.state == "REFUTED" and
               wrong.counterexample == check["counterexample"],
               f"state={wrong.state} counterexample={wrong.counterexample}")
        if envelope is None:
            envelope = project.export_envelope(
                result, binding_id=check["id"],
                declaration=check["declaration"], module=check["module"],
                toolchain=resolved.toolchain, scope=check["scope"],
                interpretation_repr=check["reference"],
                declaration_fingerprint=resolved.declaration_fingerprint)
            _envelope_items(record, project, envelope, check)

    # -- competing interpretations compared
    comp = config["competing"]
    domain = int_domain(comp["var"], comp["lo"], comp["hi"])
    ambiguity = project.check_competing(
        [parse_expression(comp["first"]),
         parse_expression(comp["second"])], domain)
    record("competing-interpretations-compared",
           ambiguity is not None and ambiguity.state == "AMBIGUOUS" and
           ambiguity.counterexample == comp["counterexample"],
           f"state={None if ambiguity is None else ambiguity.state} "
           f"distinguishing_world="
           f"{None if ambiguity is None else ambiguity.counterexample}")

    # -- explicit UNSUPPORTED case
    unsup = config["unsupported"]
    resolved = resolve_declaration(here, unsup["module"],
                                   unsup["declaration"])
    record("unsupported-declaration-refused",
           resolved.status == "unsupported",
           f"status={resolved.status} reason={resolved.reason}")

    # -- routes B / C through the public CLI project workflow
    cli = subprocess.run(
        [sys.executable, "-m", "semantica", "check", "--changed",
         "--project", str(here), "--json"],
        capture_output=True, text=True, cwd=ROOT)
    try:
        payload = json.loads(cli.stdout)
        outcomes = {o["semantic_id"]: o for o in payload["bindings"]}
    except Exception:
        outcomes = {}
        record("cli-check-changed", False,
               f"exit={cli.returncode} stdout={cli.stdout[:200]} "
               f"stderr={cli.stderr[:200]}")
    for binding_id in config.get("workflow_bindings", []):
        outcome = outcomes.get(binding_id, {})
        record(f"workflow-{binding_id}",
               outcome.get("state") == "VERIFIED",
               f"state={outcome.get('state')} "
               f"action={outcome.get('action')} "
               f"envelope={outcome.get('envelope')}")
        if outcome.get("state") == "VERIFIED":
            proof = json.loads((here / outcome["envelope"]).read_text())
            ok, issues = project.replay_binding(proof)
            record(f"proof-replay-{binding_id}", ok, issues)
    doctor = subprocess.run(
        [sys.executable, "-m", "semantica", "doctor", str(here), "--json"],
        capture_output=True, text=True, cwd=ROOT)
    try:
        healthy = json.loads(doctor.stdout)["healthy"]
    except Exception:
        healthy = False
    record("cli-doctor-healthy", healthy,
           f"exit={doctor.returncode} healthy={healthy}")

    # -- cross-project dependency by URN (optional)
    cross = config.get("cross_project")
    if cross:
        snapshot = (here / cross["snapshot"]).resolve()
        resolved_dep = resolve_dependency(cross["urn"], snapshot)
        record("cross-project-urn-resolution",
               resolved_dep["level"] == cross["expected_level"] and
               resolved_dep["verified"] is cross["expected_verified"],
               f"level={resolved_dep['level']} "
               f"verified={resolved_dep['verified']}")
        record("cross-project-retrieval-not-verified",
               True if cross["expected_verified"] else
               resolved_dep["verified"] is False,
               "verified flag follows the resolution level, "
               "never retrieval alone")
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            bumped = Path(tmp) / "snapshot"
            shutil.copytree(snapshot, bumped)
            manifest_path = bumped / "snapshot.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["revision"] = cross["bumped_revision"]
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
            freshness = check_dependency_freshness(cross["urn"], bumped)
            record("cross-project-dependency-stale-on-revision-change",
                   freshness["status"] == "stale" and
                   freshness["changed"] == ["snapshot_revision"],
                   f"freshness={freshness}")

    return _finish(here, items)


def _envelope_items(record, project, envelope, source_cfg):
    ok, problems = check_integrity(envelope)
    record("envelope-integrity", ok and not problems,
           f"ok={ok} problems={problems}")
    tampered = dict(envelope)
    tampered["scope"] = "tampered scope"
    ok2, problems2 = check_integrity(tampered)
    record("envelope-tamper-detected", not ok2 and bool(problems2),
           f"ok={ok2} problems={problems2}")
    current = {"source_sha256": "0" * 64}
    freshness = project.check_envelope_freshness(envelope, current)
    record("envelope-stale-on-input-change",
           freshness["status"] == "stale" and
           freshness["changed"] == ["source_sha256"],
           f"freshness={freshness}")
    fresh = project.check_envelope_freshness(envelope, {})
    record("envelope-fresh-when-unchanged",
           fresh["status"] == "fresh", f"freshness={fresh}")


def _finish(here, items):
    passed = sum(1 for i in items if i["pass"])
    payload = {"consumer": here.name, "passed": passed,
               "total": len(items), "items": items}
    (here / "results.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    print(f"{here.name}: {passed}/{len(items)} items passed")
    return 0 if passed == len(items) else 1
