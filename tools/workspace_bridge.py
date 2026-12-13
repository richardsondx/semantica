#!/usr/bin/env python3
"""CLI for the workspace-aware Lean bridge (semantica.workspace).

Resolves a declaration inside the consumer project's own Lake
workspace and prints the WorkspaceResult as JSON. With --source it
also checks the exported declaration through the public SDK: the
source text gives the grounded reference interpretation. With
--reference it compares the exported declaration against that
explicit SIR expression instead (used to demonstrate a wrong
interpretation); --reference still needs --source for the domain.

Usage:
    python tools/workspace_bridge.py --project . \
        --module Consumer.Rules \
        --symbol Consumer.Rules.eligible \
        --source "A person must be at least 18 years old."
    python tools/workspace_bridge.py --project . \
        --module Consumer.Rules \
        --symbol Consumer.Rules.eligible \
        --source "A person must be at least 18 years old." \
        --reference "age > 18"

Exit codes: 0 resolution ok (any verdict), 2 unsupported,
3 operational error. A missing declaration is exit 3, never a
REFUTED verdict.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.workspace import resolve_declaration  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--module", required=True)
    parser.add_argument("--symbol", required=True,
                        help="fully qualified declaration name")
    parser.add_argument("--source", default=None,
                        help="source text: grounds the reference and "
                             "supplies the domain")
    parser.add_argument("--reference", default=None,
                        help="explicit SIR expression to compare "
                             "instead of the grounded reference")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args(argv)

    result = resolve_declaration(args.project, args.module, args.symbol,
                                 build=not args.no_build)
    out = result.to_json()
    if result.status == "unsupported":
        print(json.dumps(out, indent=2))
        return 2
    if result.status != "ok":
        print(json.dumps(out, indent=2))
        return 3
    if args.source:
        from semantica.api import SemanticProject
        from semantica.parser import parse_expression
        from semantica.sir import Expr
        project = SemanticProject.open(args.project)
        interpretation = project.interpret(args.source)
        reference = parse_expression(args.reference) \
            if args.reference else interpretation.expr
        candidate = Expr.from_json(result.sir)
        verdict = project.verify_expressions(
            reference, candidate, interpretation.domain)
        out["verdict"] = verdict.state
        out["counterexample"] = verdict.counterexample
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
