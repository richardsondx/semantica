"""Check a trusted local Lean module against a strict source condition.

Both entry points require elaboration and a separate Lean equivalence proof.
The proof is stated against the typed SIR in lean/SemanticaKernel.lean
whenever the translation transcribes into that language
(lean-condition/2, with a proof-carrying Lean certificate); the
older textual rendering (lean-condition/1) is the fallback.
Lean compilation executes code. Only compile trusted, caller-supplied files.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import interpret_source
from semantica.lean_certificate import (
    build_lean_certificate, check_lean_certificate_consistency)
from semantica.sir import Expr, SIRerror
from semantica.sir_lean import proof_text_typed

_EXPORT_DIR = Path(__file__).resolve().parents[1] / "lean" / "export"
_EXPORT_BIN = _EXPORT_DIR / ".lake/build/bin/semantica_export"
_TOOLCHAIN = (_EXPORT_DIR / "lean-toolchain").read_text().strip()
_KERNEL_FILE = Path(__file__).resolve().parents[1] / "lean" / "SemanticaKernel.lean"

# The only axioms a checked declaration or a generated proof may
# rest on. `sorryAx` (from a `sorry` anywhere in the dependency
# chain) and any custom axiom are a hard reject: a proof that
# rests on an unlisted axiom is not a proof this repository
# accepts.
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def _declared_custom_axiom(text: str) -> str | None:
    """A custom `axiom` declaration anywhere in the file is a hard
    reject on the textual entry point, even when the checked
    definition does not use it: the file's stated meaning could
    rest on an unproved assumption. Axioms a definition actually
    uses are caught separately by the transitive axiom gate in
    `_check`, on both entry points."""
    if re.search(r"^\s*axiom\s", text, flags=re.MULTILINE):
        return "the file declares a custom axiom"
    return None


def lean_binary():
    return shutil.which("lean")


def typecheck(binary, lean_path):
    """Compilation-only baseline for the comparison harness."""
    run = subprocess.run([binary, str(lean_path)], capture_output=True,
                         text=True, timeout=300)
    return run.returncode == 0, (run.stdout + run.stderr).strip()


def _name(s):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", s):
        raise ValueError("simple Lean identifiers required")
    return s


def _render(e, types):
    """Independent SIR -> Lean interpretation. SIR arithmetic is signed."""
    kind = e["kind"]
    args = [_render(a, types) for a in e.get("args", [])]
    if kind == "var":
        v = e["var"]
        if types[v] == "bool":
            return f"({v} = true)"
        return f"({v} : Int)"
    if kind == "num" and type(e["value"]) is int:
        return f"({e['value']} : Int)"
    if kind == "const" and type(e["value"]) is bool:
        return str(e["value"])
    if kind == "not":
        return f"(¬ {args[0]})"
    if kind == "compare":
        op = {"==": "=", "!=": "≠", ">=": "≥", "<=": "≤", ">": ">", "<": "<"}[e["op"]]
        if not args:
            args = [_render({"kind": "var", "var": e["var"]}, types),
                    _render({"kind": "num", "value": e["value"]}, types)]
    elif kind == "arith":
        if e["value"] in ("min", "max"):
            return f"({e['value']} {args[0]} {args[1]})"
        op = {"sub": "-", "add": "+", "mul": "*"}[e["value"]]
    else:
        op = {"or": "∨", "and": "∧"}[kind]
    return "(" + f" {op} ".join(args) + ")"


def proof_text(symbol, params, candidate, reference=None, helpers=()):
    """Prove translation on all inputs. For VERIFIED prove the source condition too."""
    types = {_name(p["name"]): p["kind"] for p in params}
    if len(types) != len(params):
        raise ValueError("duplicate parameter")
    names = {"nat": "Nat", "int": "Int", "bool": "Bool"}
    binders = " ".join(f"({v} : {names[t]})" for v, t in types.items())
    app = f"_root_.{_name(symbol)} " + " ".join(f"({v} := {v})" for v in types)
    cases = "".join(f"  all_goals cases {v}\n" for v, t in types.items() if t == "bool")
    unfold = ", ".join("_root_." + _name(n) for n in helpers)
    signature = " → ".join([names[t] for t in types.values()] + ["Prop"])
    script = f"import Subject\nexample : {signature} := @_root_.{symbol}\n"
    for theorem, expr in [("translationChecked", candidate), ("conditionChecked", reference)]:
        if expr is None:
            continue
        rhs = _render(expr.to_json(), types)
        script += (f"theorem {theorem} {binders} : ({app}) ↔ {rhs} := by\n"
                   f"  unfold _root_.{symbol}\n{cases}"
                   f"  all_goals first | rfl | omega | (simp [{unfold}] <;> omega)\n"
                   f"#print axioms {theorem}\n")
    return script


def _run(args, cwd, env):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                          text=True, timeout=300)


_kernel_dir_cache = {}


def _kernel_olean_dir():
    """Compile lean/SemanticaKernel.lean (the kernel model and the
    typed SIR) once per process and return the directory holding
    the olean. The typed proof path imports it; the textual path
    never did."""
    data = _KERNEL_FILE.read_bytes()
    key = hashlib.sha256(data).hexdigest()
    if key not in _kernel_dir_cache:
        d = Path(tempfile.mkdtemp(prefix="semantica-kernel-"))
        (d / "SemanticaKernel.lean").write_bytes(data)
        env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN)
        run = _run(["lean", "-o", "SemanticaKernel.olean",
                    "SemanticaKernel.lean"], d, env)
        if run.returncode:
            raise ValueError("cannot build the typed SIR kernel model: "
                             + (run.stdout + run.stderr)[:300])
        _kernel_dir_cache[key] = d
    return _kernel_dir_cache[key]


def _axiom_report(stdout, name):
    """The axiom list Lean reports for one generated theorem.
    Raises when the report is missing or names an axiom outside
    the allowed set."""
    m = re.search(rf"'{name}' depends on axioms: \[([^\]]*)\]", stdout)
    if m:
        used = [a for a in m[1].split(", ") if a]
        if set(used) - ALLOWED_AXIOMS:
            raise ValueError("unexpected axiom")
        return sorted(used)
    if f"'{name}' does not depend on any axioms" in stdout:
        return []
    raise ValueError("missing Lean axiom report")


def _prove(td, env, symbol, params, candidate, interp, state, data):
    proof = proof_text(symbol, params, candidate,
                       interp.expr if state == "VERIFIED" else None,
                       re.findall(r"^def ([A-Za-z][A-Za-z0-9_]*)\s", data.decode(), re.M))
    (td / "Check.lean").write_text(proof)
    checked = _run(["lean", "Check.lean"], td, env)
    if checked.returncode:
        raise ValueError("Lean equivalence proof unavailable: " + checked.stdout[:400])
    for name in ["translationChecked"] + (["conditionChecked"] if state == "VERIFIED" else []):
        _axiom_report(checked.stdout, name)
    return proof


def _prove_typed(td, env, symbol, params, candidate, interp, state, data):
    """The typed proof path (lean-condition/2). The generated
    script states the equivalence against evalP of the transcribed
    typed SIR in lean/SemanticaKernel.lean, for every parameter
    assignment. Returns (script, axiom report by theorem)."""
    proof = proof_text_typed(
        symbol, params, candidate,
        interp.expr if state == "VERIFIED" else None,
        re.findall(r"^def ([A-Za-z][A-Za-z0-9_]*)\s", data.decode(), re.M))
    env = dict(env, LEAN_PATH=env["LEAN_PATH"] + os.pathsep
               + str(_kernel_olean_dir()))
    (td / "Check.lean").write_text(proof)
    checked = _run(["lean", "Check.lean"], td, env)
    if checked.returncode:
        raise ValueError("typed Lean equivalence proof unavailable: "
                         + checked.stdout[:400])
    report = {}
    for name in ["translationChecked"] + (["conditionChecked"] if state == "VERIFIED" else []):
        report[name] = _axiom_report(checked.stdout, name)
    return proof, report


def _check(source, data, symbol, result, td):
    _name(symbol)
    env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN)
    build = _run(["lake", "build", "semantica_export"], _EXPORT_DIR, env)
    if build.returncode:
        raise ValueError("cannot build Lean exporter: " + build.stdout[-300:])
    env["LEAN_PATH"] = str(td)
    # A file may import LawLib, the shared primitives package at
    # lean/LawLib in this repository. Build the package once and
    # put its compiled modules on the path, so `import LawLib` and
    # `import LawLib.Time` resolve for the subject file, the
    # exporter, and the generated proof alike.
    if re.search(r"^\s*import\s+LawLib\b", data.decode(), flags=re.MULTILINE):
        lawlib_dir = Path(__file__).resolve().parents[1] / "lean" / "LawLib"
        lawlib_build = _run(["lake", "build"], lawlib_dir, env)
        if lawlib_build.returncode:
            raise ValueError("cannot build LawLib: "
                             + (lawlib_build.stdout + lawlib_build.stderr)[-300:])
        env["LEAN_PATH"] = str(td) + os.pathsep + str(
            lawlib_dir / ".lake" / "build" / "lib" / "lean")
    (td / "Subject.lean").write_bytes(data)
    compiled = _run(["lean", "-o", "Subject.olean", "Subject.lean"], td, env)
    result["lean_compiles"] = compiled.returncode == 0
    if compiled.returncode:
        result.update(verdict="LEAN-REJECTS", reason=(compiled.stdout + compiled.stderr)[:500])
        return
    if re.search(r"uses [`']sorry[`']", compiled.stdout + compiled.stderr):
        # Lean's warning means a `sorry` sits in the dependency
        # chain, so the declaration transitively rests on sorryAx.
        # (v4.36.0 prints the warning with backticks, older
        # toolchains with single quotes; match both.)
        result["axioms"] = ["sorryAx"]
        result.update(verdict="UNSUPPORTED", reason=(
            "the definition uses unapproved axioms: sorryAx "
            "(allowed: propext, Classical.choice, Quot.sound; "
            "sorryAx means a sorry is in the dependency chain)"))
        return
    run = _run([str(_EXPORT_BIN), "--module", "Subject", symbol], td, env)
    if run.returncode:
        raise ValueError(run.stderr[:400])
    payload = json.loads(run.stdout)
    # Axiom gate: the exporter reports every axiom the target
    # definition transitively uses, on both the ok and the
    # unsupported path. Anything outside the allowed three is a
    # hard reject, whatever the lowering outcome was. The gate
    # runs before the lean_version read because the unsupported
    # payload carries no lean_version field.
    axioms = payload.get("axioms", [])
    result["axioms"] = axioms
    bad = [a for a in axioms if a not in ALLOWED_AXIOMS]
    if bad:
        result.update(verdict="UNSUPPORTED", reason=(
            "the definition uses unapproved axioms: "
            + ", ".join(bad)
            + " (allowed: propext, Classical.choice, Quot.sound; "
              "sorryAx means a sorry is in the dependency chain)"))
        return
    result["lean_version"] = payload.get("lean_version")
    if payload["status"] != "ok":
        raise ValueError(payload["reason"])
    interp = interpret_source(source)
    candidate = Expr.from_json(payload["sir"])
    for p in payload["params"]:
        spec = interp.domain.variables.get(p["name"])
        if spec is None or spec["type"] != {"nat": "int", "int": "int", "bool": "bool"}[p["kind"]]:
            raise ValueError("parameter outside the source domain")
    # A Lean Prop denotes a condition. Any outer modality is supplied by the source.
    model = Expr.modal(interp.modality, candidate) if interp.modality else candidate
    cert = build_certificate(source, interp, model, json.dumps(model.to_json()))
    ok, errors = verify_certificate(cert, source)
    if not ok:
        raise ValueError(str(errors))
    state = cert["result"]["state"]
    if state not in ("VERIFIED", "REFUTED"):
        raise ValueError(str(cert["result"]))
    # The typed proof path is tried first: it proves the
    # equivalence against the formal evaluator of the typed SIR,
    # so the claim rests on a stated semantics. The textual path
    # (lean-condition/1) remains as the fallback for translations
    # the typed language cannot state or whose typed proof the
    # automation cannot close. A failure on both paths leaves the
    # verdict UNSUPPORTED, as before.
    proof = None
    proof_axioms = None
    version = "lean-condition/1"
    try:
        proof, proof_axioms = _prove_typed(td, env, symbol, payload["params"],
                                           candidate, interp, state, data)
        version = "lean-condition/2"
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        proof = None
    if proof is None:
        proof = _prove(td, env, symbol, payload["params"], candidate,
                       interp, state, data)
    evidence = dict(version=version, symbol=symbol, toolchain=_TOOLCHAIN,
                    module_sha256=hashlib.sha256(data).hexdigest(), params=payload["params"],
                    proof=proof, source_modality=interp.modality,
                    sir_certificate_id=cert["certificate_id"])
    lean_cert = None
    if version == "lean-condition/2":
        lean_cert = build_lean_certificate(
            state=state, source_text=source, module_bytes=data,
            symbol=symbol, payload=payload, toolchain=_TOOLCHAIN,
            interp=interp, candidate=candidate, kernel_cert=cert,
            proof_script=proof, proof_axioms=proof_axioms)
        evidence["lean_certificate_id"] = lean_cert["certificate_id"]
    result.update(verdict=state, counterexample=cert["result"]["counterexample"],
                  certificate=cert, lean_evidence=evidence,
                  verification_scope="universal-lean-checked",
                  lean_certificate=lean_cert)


def check_lean_model_elaborated(source_text, lean_path, symbol):
    result = dict(symbol=symbol, method="lean-elaboration", lean_compiles=None,
                  verdict="UNSUPPORTED", reason="")
    try:
        with tempfile.TemporaryDirectory() as td:
            _check(source_text, Path(lean_path).read_bytes(), symbol, result, Path(td))
    except (SIRerror, ValueError, TypeError, KeyError, IndexError, OSError,
            subprocess.SubprocessError) as exc:
        result["reason"] = str(exc)
    return result


def check_lean_model(source_text, lean_path, symbol):
    """Textual entry point. A custom `axiom` declaration anywhere
    in the file is rejected before anything is compiled; every
    other check is the elaboration path above, whose transitive
    axiom gate also catches `sorry` and `admit` (both elaborate
    to sorryAx) and any axiom the definition actually uses."""
    result = dict(symbol=symbol, method="lean-elaboration", lean_compiles=None,
                  verdict="UNSUPPORTED", reason="")
    try:
        data = Path(lean_path).read_bytes()
    except OSError as exc:
        result["reason"] = str(exc)
        return result
    forbidden = _declared_custom_axiom(data.decode())
    if forbidden:
        result["reason"] = forbidden
        return result
    return check_lean_model_elaborated(source_text, lean_path, symbol)


def _verify_typed(result, cert, record, source, data, symbol, params,
                  candidate, interp, state, helpers):
    """Replay for lean-condition/2 evidence. Regenerates the typed
    proof from the SIR, compares the whole evidence record and the
    Lean certificate's recorded proof and axiom report, and
    re-runs the proof. The full independent check of the Lean
    certificate lives in tools/verify_lean_certificate.py."""
    lean_cert = result.get("lean_certificate")
    if lean_cert is None or result.get("verification_scope") \
            != "universal-lean-checked":
        return False
    ok, _errors = check_lean_certificate_consistency(
        lean_cert, source_text=source, module_bytes=data, kernel_cert=cert)
    if not ok:
        return False
    proof = proof_text_typed(symbol, params, candidate,
                             interp.expr if state == "VERIFIED" else None,
                             helpers)
    expected = dict(version="lean-condition/2", symbol=symbol,
                    toolchain=_TOOLCHAIN,
                    module_sha256=hashlib.sha256(data).hexdigest(),
                    params=params, proof=proof,
                    source_modality=interp.modality,
                    sir_certificate_id=cert["certificate_id"],
                    lean_certificate_id=lean_cert["certificate_id"])
    if expected != record:
        return False
    if lean_cert["proof_script"] != proof or lean_cert["symbol"] != symbol \
            or lean_cert["params"] != params:
        return False
    with tempfile.TemporaryDirectory() as directory:
        td = Path(directory)
        env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN, LEAN_PATH=str(td))
        (td / "Subject.lean").write_bytes(data)
        run = _run(["lean", "-o", "Subject.olean", "Subject.lean"], td, env)
        if run.returncode or re.search(r"uses [`']sorry[`']",
                                       run.stdout + run.stderr):
            return False
        replayed, report = _prove_typed(td, env, symbol, params, candidate,
                                        interp, state, data)
        return replayed == proof and report == lean_cert["proof_axioms"]


def verify_lean_result(result, source, trusted_path, symbol):
    """Replay using independently supplied local inputs. Never execute bundle text."""
    try:
        cert = result["certificate"]
        record = result["lean_evidence"]
        state = cert["result"]["state"]
        if (state not in ("VERIFIED", "REFUTED") or state != result["verdict"]
                or result["counterexample"] != cert["result"]["counterexample"]
                or result["symbol"] != symbol or result["lean_compiles"] is not True
                or result["lean_version"] != _TOOLCHAIN.split(":v")[1]
                or result["method"] != "lean-elaboration"
                or cert["assumptions"] or cert.get("extra_interpretations")
                or not verify_certificate(cert, source)[0]):
            return False
        data = Path(trusted_path).read_bytes()
        interp = interpret_source(source)
        candidate = Expr.from_json(cert["candidate"])
        if interp.modality:
            if candidate.kind != "modal" or candidate.value != interp.modality:
                return False
            candidate = candidate.args[0]
        params = record["params"]
        helpers = re.findall(r"^def ([A-Za-z][A-Za-z0-9_]*)\s",
                             data.decode(), re.M)
        if record.get("version") == "lean-condition/2":
            return _verify_typed(result, cert, record, source, data, symbol,
                                 params, candidate, interp, state, helpers)
        proof = proof_text(symbol, params, candidate,
                           interp.expr if state == "VERIFIED" else None,
                           helpers)
        expected = dict(version="lean-condition/1", symbol=symbol, toolchain=_TOOLCHAIN,
                        module_sha256=hashlib.sha256(data).hexdigest(), params=params,
                        proof=proof, source_modality=interp.modality,
                        sir_certificate_id=cert["certificate_id"])
        if expected != record:
            return False
        # No exporter here. Rebuild the theorem independently from SIR.
        with tempfile.TemporaryDirectory() as directory:
            td = Path(directory)
            env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN, LEAN_PATH=str(td))
            (td / "Subject.lean").write_bytes(data)
            run = _run(["lean", "-o", "Subject.olean", "Subject.lean"], td, env)
            if run.returncode or re.search(r"uses [`']sorry[`']",
                                           run.stdout + run.stderr):
                return False
            return _prove(td, env, symbol, params, candidate, interp, state, data) == proof
    except (SIRerror, ValueError, TypeError, KeyError, IndexError, OSError,
            AttributeError, subprocess.SubprocessError):
        return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("module", type=Path)
    parser.add_argument("symbol")
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    source = args.source.read_text()
    if args.replay:
        ok = verify_lean_result(json.loads(args.replay.read_text()), source,
                                args.module, args.symbol)
        print("Replay passed" if ok else "Replay failed")
        raise SystemExit(0 if ok else 1)
    result = check_lean_model(source, args.module, args.symbol)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["verdict"] == "VERIFIED" else 1)
