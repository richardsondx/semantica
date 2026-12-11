#!/usr/bin/env python3
"""Lean 4 bridge: type-check a real .lean file with the real Lean
kernel, extract one named definition, and check its meaning with
Semantica.

The division of labour is the point of the project. Lean answers:
does this file elaborate and type-check? Semantica answers: does the
extracted expression say what the source text says? A file can pass
the first and fail the second (age > 18 compiles perfectly), and
this bridge exists to show both answers side by side, with the Lean
toolchain version recorded.

Extraction is textual: the body of the named definition, up to the
next top-level declaration. Bodies outside Semantica's expression
fragment (arithmetic, quantifiers, if/then/else) are reported as
outside the fragment, never silently approximated.

Usage:
    python tools/lean_bridge.py SOURCE.txt FILE.lean SYMBOL
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.grounding import UnsupportedSource, interpret_source  # noqa: E402
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_expression  # noqa: E402
from semantica.sir import SIRerror  # noqa: E402


def lean_binary() -> str | None:
    return shutil.which("lean") or str(Path.home() / ".elan" / "bin" / "lean") \
        if (Path.home() / ".elan" / "bin" / "lean").exists() else None


def lean_version(binary: str) -> str:
    out = subprocess.run([binary, "--version"], capture_output=True,
                         text=True, timeout=60)
    return out.stdout.strip()


def typecheck(binary: str, lean_path: Path) -> tuple[bool, str]:
    out = subprocess.run([binary, str(lean_path)], capture_output=True,
                         text=True, timeout=300)
    return out.returncode == 0, (out.stdout + out.stderr).strip()


def extract_definition(text: str, symbol: str) -> str | None:
    m = re.search(rf"^def\s+{re.escape(symbol)}\b", text, flags=re.MULTILINE)
    if not m:
        return None
    rest = text[m.start():]
    nxt = re.search(r"\n(?:def|theorem|abbrev|instance|structure)\s",
                    rest[len("def "):])
    chunk = rest if not nxt else rest[:len("def ") + nxt.start()]
    if ":=" not in chunk:
        return None
    return chunk.split(":=", 1)[1].strip()


def check_lean_model(source_text: str, lean_path: Path, symbol: str) -> dict:
    binary = lean_binary()
    if not binary:
        return {"lean": "unavailable", "verdict": "UNSUPPORTED",
                "reason": "no lean binary found"}
    result = {"lean_version": lean_version(binary)}
    ok, output = typecheck(binary, lean_path)
    result["lean_compiles"] = ok
    if not ok:
        result["verdict"] = "LEAN-REJECTS"
        result["lean_output"] = output[:500]
        return result
    body = extract_definition(lean_path.read_text(encoding="utf-8"), symbol)
    if body is None:
        return {**result, "verdict": "UNSUPPORTED",
                "reason": f"no definition named {symbol} with a := body"}
    body = "\n".join(line.split("--")[0] for line in body.splitlines()).strip()
    try:
        candidate = parse_expression(body)
    except SIRerror as e:
        return {**result, "verdict": "UNSUPPORTED",
                "reason": f"definition body is outside the supported "
                          f"expression fragment: {e}", "body": body}
    try:
        interp = interpret_source(source_text)
    except UnsupportedSource as e:
        return {**result, "verdict": "UNSUPPORTED", "reason": str(e)}
    r = check_equivalence(interp.expr, candidate, interp.domain, [])
    result["verdict"] = r.state
    result["body"] = body
    if r.counterexample is not None:
        result["counterexample"] = r.counterexample
    return result


if __name__ == "__main__":
    src = Path(sys.argv[1]).read_text(encoding="utf-8")
    print(check_lean_model(src, Path(sys.argv[2]), sys.argv[3]))
