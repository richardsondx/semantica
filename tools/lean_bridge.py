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

Two paths live here. check_lean_model is the original textual
path: it slices the body of the named definition out of the file
and parses it, so bodies outside the expression fragment
(arithmetic, quantifiers, if/then/else) are reported as outside
the fragment, never silently approximated.
check_lean_model_elaborated is the Milestone 2 path: the file is
built by the real Lean toolchain in a throwaway Lake project and
the elaborated definition is lowered by lean/export, a Lean
program that walks the term Lean itself produced. Helper
definitions, let bindings, conditionals, linear arithmetic,
structures, and bounded quantifiers lower there; the rest is
reported UNSUPPORTED with the construct named.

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


ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def _scan_forbidden_constructs(text: str) -> str | None:
    """A `sorry`, an `admit`, or a custom `axiom` declaration in a
    statute file is a hard reject, whatever the file's stated
    meaning is: the proof would rest on an unproved assumption."""
    if re.search(r"\bsorry\b|\badmit\b", text):
        return "the file contains sorry or admit"
    if re.search(r"^\s*axiom\s", text, flags=re.MULTILINE):
        return "the file declares a custom axiom"
    return None


def check_lean_model(source_text: str, lean_path: Path, symbol: str) -> dict:
    binary = lean_binary()
    if not binary:
        return {"lean": "unavailable", "verdict": "UNSUPPORTED",
                "reason": "no lean binary found"}
    result = {"lean_version": lean_version(binary)}
    forbidden = _scan_forbidden_constructs(
        lean_path.read_text(encoding="utf-8"))
    if forbidden:
        return {**result, "lean_compiles": None,
                "verdict": "UNSUPPORTED", "reason": forbidden}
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


# --- Elaboration bridge (Milestone 2) --------------------------------
#
# The textual path above slices a definition body out of the file.
# This path never reads the file's text: the file is built by the
# real Lean toolchain inside a throwaway Lake project, and the
# elaborated definition is lowered to SIR by lean/export, a Lean
# program that walks the elaborated term in the environment Lean
# itself produced. Helper definitions are unfolded there, let
# bindings substituted, conditionals case-split, linear arithmetic
# normalized, and bounded quantifiers expanded. The Lean version
# that elaborated the file is recorded in the result.

_EXPORT_DIR = Path(__file__).resolve().parents[1] / "lean" / "export"
_EXPORT_BIN = _EXPORT_DIR / ".lake" / "build" / "bin" / "semantica_export"
_EXPORT_TOOLCHAIN = "leanprover/lean4:v4.36.0"


def _export_env() -> dict:
    import os
    env = dict(os.environ)
    toolchain_dir = Path.home() / ".elan" / "toolchains" / \
        "leanprover--lean4---v4.36.0"
    env["LEAN_SYSROOT"] = str(toolchain_dir)
    env["PATH"] = str(Path.home() / ".elan" / "bin") + ":" + env.get("PATH", "")
    return env


def _ensure_exporter() -> str | None:
    if _EXPORT_BIN.exists():
        return str(_EXPORT_BIN)
    lake = shutil.which("lake") or str(Path.home() / ".elan" / "bin" / "lake")
    if not Path(lake).exists():
        return None
    r = subprocess.run([lake, "build", "semantica_export"],
                       cwd=_EXPORT_DIR, capture_output=True, text=True,
                       timeout=900, env=_export_env())
    return str(_EXPORT_BIN) if r.returncode == 0 and _EXPORT_BIN.exists() else None


def check_lean_model_elaborated(source_text: str, lean_path: Path,
                                symbol: str) -> dict:
    """Elaborate a real .lean file with Lean's own toolchain and
    check the named definition's meaning against the source.

    Returns a dict with lean_compiles, verdict, and, when the
    verdict comes from a certificate, the certificate itself.
    Verdicts: VERIFIED / REFUTED / AMBIGUOUS / INCONSISTENT /
    INSUFFICIENT as usual; LEAN-REJECTS when the file does not
    build; UNSUPPORTED when the elaborated body is outside the
    fragment, with the construct named.
    """
    import json
    import tempfile
    result = {"symbol": symbol, "method": "lean-elaboration",
              "lean_compiles": None, "verdict": None, "reason": ""}
    exporter = _ensure_exporter()
    if exporter is None:
        result["verdict"] = "UNSUPPORTED"
        result["reason"] = "the elaboration exporter is unavailable"
        return result
    lean_path = Path(lean_path)
    module = re.sub(r"[^A-Za-z0-9_]", "_", lean_path.stem)
    if module and module[0].isdigit():
        module = "M" + module
    module = module[0].upper() + module[1:] if module else "Main"
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # Copy the target file and any sibling .lean files (its
        # local imports) into a throwaway Lake project.
        for f in lean_path.parent.glob("*.lean"):
            (td / f.name).write_bytes(f.read_bytes())
        if not (td / lean_path.name).exists():
            (td / lean_path.name).write_bytes(lean_path.read_bytes())
        # A file may import LawLib, the shared primitives package
        # at lean/LawLib in this repository. Copy the package's
        # root module and module folder in, so `import LawLib` and
        # `import LawLib.Time` resolve in the throwaway project.
        lawlib_src = Path(__file__).resolve().parents[1] / "lean" / "LawLib"
        libs_extra = ""
        if lawlib_src.exists() and \
                "LawLib" in lean_path.read_text(encoding="utf-8"):
            (td / "LawLib.lean").write_bytes(
                (lawlib_src / "LawLib.lean").read_bytes())
            (td / "LawLib").mkdir(exist_ok=True)
            for f in (lawlib_src / "LawLib").glob("*.lean"):
                (td / "LawLib" / f.name).write_bytes(f.read_bytes())
            libs_extra = "\nlean_lib LawLib where"
        libs = "\n".join(
            f"lean_lib {re.sub(r'[^A-Za-z0-9_]', '_', f.stem)} where"
            for f in sorted(td.glob("*.lean"))
            if f.name != "LawLib.lean")
        (td / "lakefile.lean").write_text(
            "import Lake\nopen Lake DSL\npackage bridge where\n"
            "@[default_target]\n" + libs + libs_extra + "\n", encoding="utf-8")
        (td / "lean-toolchain").write_text(_EXPORT_TOOLCHAIN + "\n",
                                           encoding="utf-8")
        lake = shutil.which("lake") or str(Path.home() / ".elan" / "bin" / "lake")
        build = subprocess.run([lake, "build"], cwd=td, capture_output=True,
                               text=True, timeout=900, env=_export_env())
        if build.returncode != 0:
            result["lean_compiles"] = False
            result["verdict"] = "LEAN-REJECTS"
            result["reason"] = (build.stderr or build.stdout).strip()[:400]
            return result
        result["lean_compiles"] = True
        env = _export_env()
        env["LEAN_PATH"] = str(td / ".lake" / "build" / "lib" / "lean")
        run = subprocess.run([exporter, "--module", module, symbol],
                             capture_output=True, text=True, timeout=300,
                             env=env)
        if run.returncode != 0:
            result["verdict"] = "UNSUPPORTED"
            result["reason"] = (run.stderr or "exporter failed").strip()[:400]
            return result
        try:
            payload = json.loads(run.stdout.strip().splitlines()[-1])
        except Exception:
            result["verdict"] = "UNSUPPORTED"
            result["reason"] = "exporter output was not JSON"
            return result
        result["lean_version"] = payload.get("lean_version")
        # Axiom gate first: the exporter reports every axiom the
        # target definition transitively uses, on both the ok and
        # the unsupported path. `sorryAx` (from a `sorry` anywhere
        # in the chain) and any custom axiom are a hard reject.
        # Only the three standard axioms are allowed.
        axioms = payload.get("axioms", [])
        result["axioms"] = axioms
        bad = [a for a in axioms if a not in ALLOWED_AXIOMS]
        if bad:
            result["verdict"] = "UNSUPPORTED"
            result["reason"] = (
                "the definition uses unapproved axioms: "
                + ", ".join(bad)
                + " (allowed: propext, Classical.choice, Quot.sound; "
                  "sorryAx means a sorry is in the dependency chain)")
            return result
        if payload.get("status") != "ok":
            result["verdict"] = "UNSUPPORTED"
            result["reason"] = payload.get("reason", "outside the fragment")
            return result
        from semantica.certificate import build_certificate, verify_certificate
        from semantica.sir import Expr
        try:
            interp = interpret_source(source_text)
        except UnsupportedSource as e:
            result["verdict"] = "UNSUPPORTED"
            result["reason"] = f"source not grounded: {e}"
            return result
        candidate = Expr.from_json(payload["sir"])
        cert = build_certificate(
            source_text, interp, candidate, str(candidate))
        cert_note = (f"elaborated by Lean {payload.get('lean_version')} "
                     f"from {lean_path.name}:{symbol}")
        result["elaboration"] = cert_note
        ok, problems = verify_certificate(cert)
        if not ok:
            result["verdict"] = "UNSUPPORTED"
            result["reason"] = f"certificate failed verification: {problems}"
            return result
        result["verdict"] = cert["result"]["state"]
        result["counterexample"] = cert["result"]["counterexample"]
        result["certificate"] = cert
        return result
