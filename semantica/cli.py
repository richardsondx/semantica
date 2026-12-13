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
                              verify only bindings whose freshness
                              inputs changed (hash comparison against
                              the stored envelopes, not git diff);
                              exit 0 all verified/fresh, 1 any REFUTED,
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
                   help="project workflow: verify only bindings whose "
                        "freshness inputs changed (hash comparison)")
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
    p.set_defaults(fn=cmd_verify)

    p = sub.add_parser("challenge", help="submit a counterexample or competing interpretation")
    p.add_argument("certificate")
    p.add_argument("--counterexample", help='world as JSON, e.g. \'{"age": 18}\'')
    p.add_argument("--model", help="competing formalization file")
    p.set_defaults(fn=cmd_challenge)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
