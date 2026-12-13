"""Independent verifier for Lean certificates (lean-certificate/1).

Usage:
    python tools/verify_lean_certificate.py CERT SOURCE MODULE SYMBOL

CERT is a Lean certificate JSON file as issued in a bridge
result's `lean_certificate` field. SOURCE is the source condition
text file. MODULE is the Lean module file. SYMBOL is the named
declaration. Exit status 0 accepts the certificate; exit status 1
rejects it and prints every reason.

The verifier trusts nothing in the certificate. It recomputes
each recorded field from the source text and the module file:

- the integrity hash over the certificate body;
- the source and module hashes;
- the kernel verdict, by re-grounding the source text and
  re-running the kernel decision procedure;
- the declaration fingerprint and the dependency fingerprints,
  by re-running the exporter on the module;
- the typed SIR, by transcribing the SIR with this file's own
  implementation of the transcription rules (the bridge's
  implementation is semantica/sir_lean.py; the two are separate
  code and must agree);
- the proof, by regenerating the proof script from the
  re-derived typed SIR and compiling only the regenerated text.
  Text stored in the certificate is compared, never executed.

Rejections include: a proof axiom report naming sorryAx or any
axiom outside propext, Classical.choice, and Quot.sound; a
changed proof statement; a declaration or dependency whose
fingerprint differs from the module; altered parameters or
binders; a changed domain; and a missing proof obligation (a
VERIFIED certificate carries both the translation proof and the
reference proof; a REFUTED certificate carries the translation
proof).

Isolation: compiling a Lean module executes Lean code (instance
search, macros, and any `run_cmd` in the file). The verifier
compiles the caller's module and its own regenerated proof in a
fresh temporary directory, and it treats the module as trusted
input from the caller, exactly as the bridge does. Run it inside
a sandbox when the module comes from an untrusted source.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from fractions import Fraction

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence
from semantica.sir import Expr, SIRerror

_ROOT = Path(__file__).resolve().parents[1]
_EXPORT_DIR = _ROOT / "lean" / "export"
_EXPORT_BIN = _EXPORT_DIR / ".lake/build/bin/semantica_export"
_TOOLCHAIN = (_EXPORT_DIR / "lean-toolchain").read_text().strip()
_KERNEL_FILE = _ROOT / "lean" / "SemanticaKernel.lean"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
_IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
_OPS = {">=": "ge", ">": "gt", "<=": "le", "<": "lt", "==": "eq", "!=": "ne"}
_MODES = ("obligation", "permission", "prohibition",
          "power", "immunity", "exemption")
_RANK = {"nat": 0, "int": 1, "rat": 2}
_BY_RANK = ("nat", "int", "rat")


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _run(args, cwd, env):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                          text=True, timeout=600)


# -- the verifier's own transcription --------------------------------
#
# Two phases: first infer a typed tree from the SIR JSON, then
# serialize the typed tree as Lean data. The typing rules are the
# ones stated in semantica/sir_lean.py: constants type by value,
# arithmetic promotes to a common type, subtraction promotes to
# Int at least, comparisons promote both sides, and constructs
# the typed language cannot state raise ValueError.


def _num(fr):
    if fr.denominator == 1:
        if fr.numerator >= 0:
            return {"const": "nat", "value": fr.numerator}
        return {"const": "int", "value": fr.numerator}
    return {"const": "rat", "num": fr.numerator, "den": fr.denominator}


def _as(term, target):
    have = term["ty"]
    if have == target:
        return term
    ctor = {("nat", "int"): "coeNZ", ("nat", "rat"): "coeNQ",
            ("int", "rat"): "coeZQ"}[(have, target)]
    return {"ty": target, "node": ctor, "arg": term}


def _term_ty(node):
    """The type of a typed term tree."""
    if "const" in node:
        return node["const"]
    if "var" in node:
        return node["var"]
    return node["ty"]


def _wrap_ty(node, ty):
    node = dict(node)
    node["ty"] = ty
    return node


def _type_term(node, kinds):
    kind = node["kind"]
    if kind == "num":
        v = node["value"]
        if isinstance(v, bool) or isinstance(v, str) \
                or isinstance(v, float):
            raise ValueError(f"not an exact rational constant: {v!r}")
        fr = Fraction(v) if isinstance(v, int) else Fraction(v["fraction"])
        return _wrap_ty(_num(fr), _num(fr)["const"])
    if kind == "var":
        name = node["var"]
        if not _IDENT.match(name or ""):
            raise ValueError(f"bad identifier: {name!r}")
        ty = kinds.get(name)
        if ty not in ("nat", "int"):
            raise ValueError(f"term variable {name} has no numeric kind")
        return {"var": ty, "name": name, "ty": ty}
    if kind == "arith":
        op = node["value"]
        if op not in ("add", "sub", "mul", "min", "max"):
            raise ValueError(f"arithmetic outside the typed language: {op}")
        args = node["args"]
        if not args or (op == "sub" and len(args) != 2):
            raise ValueError("bad arithmetic arity")
        parts = [_type_term(a, kinds) for a in args]
        rank = max(_RANK[_term_ty(p)] for p in parts)
        if op == "sub":
            rank = max(rank, 1)
        target = _BY_RANK[rank]
        parts = [_as(p, target) for p in parts]
        tree = parts[0]
        for p in parts[1:]:
            tree = {"ty": target, "node": op, "args": [tree, p]}
        return tree
    raise ValueError(f"not an arithmetic term: {kind}")


def _type_prop(node, kinds):
    kind = node["kind"]
    if kind == "compare":
        if node.get("args"):
            lhs = _type_term(node["args"][0], kinds)
            rhs = _type_term(node["args"][1], kinds)
        else:
            if isinstance(node["value"], str):
                raise ValueError("string comparisons are outside the "
                                 "typed language")
            name = node["var"]
            if not _IDENT.match(name or ""):
                raise ValueError(f"bad identifier: {name!r}")
            if kinds.get(name) not in ("nat", "int"):
                raise ValueError(f"compared variable {name} has no "
                                 "numeric kind")
            lhs = _type_term({"kind": "var", "var": name}, kinds)
            v = node["value"]
            if isinstance(v, bool) or isinstance(v, float):
                raise ValueError(f"not an exact rational constant: {v!r}")
            fr = Fraction(v) if isinstance(v, int) \
                else Fraction(v["fraction"])
            rhs = _wrap_ty(_num(fr), _num(fr)["const"])
        target = _BY_RANK[max(_RANK[_term_ty(lhs)], _RANK[_term_ty(rhs)])]
        return {"cmp": target, "op": node["op"],
                "lhs": _strip(_as(lhs, target)),
                "rhs": _strip(_as(rhs, target))}
    if kind == "var":
        name = node["var"]
        if not _IDENT.match(name or "") or kinds.get(name) != "bool":
            raise ValueError(f"proposition variable {name} is not boolean")
        return {"bvar": name}
    if kind == "const":
        if not isinstance(node["value"], bool):
            raise ValueError("a const proposition holds a boolean")
        return {"const": node["value"]}
    if kind in ("and", "or"):
        args = node["args"]
        if not args:
            return {"const": kind == "and"}
        tree = _type_prop(args[0], kinds)
        for a in args[1:]:
            tree = {kind: [tree, _type_prop(a, kinds)]}
        return tree
    if kind == "not":
        return {"not": _type_prop(node["args"][0], kinds)}
    if kind == "modal":
        if node["value"] not in _MODES:
            raise ValueError(f"modality outside the typed language: "
                             f"{node['value']}")
        return {"modal": {"mode": node["value"],
                          "inner": _type_prop(node["args"][0], kinds)}}
    if kind == "unless":
        return {"unless": [_type_prop(node["args"][0], kinds),
                           _type_prop(node["args"][1], kinds)]}
    if kind == "decide":
        args = node["args"]
        if len(args) % 2 != 1:
            raise ValueError("a decision list has guard/outcome pairs "
                             "and a default")
        tree = _type_prop(args[-1], kinds)
        for i in range(len(args) - 3, -1, -2):
            tree = {"branch": [_type_prop(args[i], kinds),
                               _type_prop(args[i + 1], kinds), tree]}
        return tree
    raise ValueError(f"construct outside the typed language: {kind}")


def _strip(term):
    """Drop the auxiliary "ty" key from a typed term tree,
    producing the canonical typed JSON form."""
    if "const" in term:
        return {k: v for k, v in term.items() if k != "ty"}
    if "var" in term:
        return {"var": term["var"], "name": term["name"]}
    if term.get("node") in ("coeNZ", "coeNQ", "coeZQ"):
        src = {"coeNZ": ("nat", "int"), "coeNQ": ("nat", "rat"),
               "coeZQ": ("int", "rat")}[term["node"]]
        return {"coe": list(src), "arg": _strip(term["arg"])}
    return {term["node"]: term["ty"],
            "args": [_strip(a) for a in term["args"]]}


def _q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _ser_term(t):
    if "const" in t:
        if t["const"] == "nat":
            return f"(.constN {t['value']})"
        if t["const"] == "int":
            return f"(.constZ ({t['value']}))"
        return f"(.constQ (({t['num']}) / {t['den']} : Rat))"
    if "var" in t:
        return f"(.var{'N' if t['var'] == 'nat' else 'Z'} {_q(t['name'])})"
    if "coe" in t:
        ctor = {("nat", "int"): "coeNZ", ("nat", "rat"): "coeNQ",
                ("int", "rat"): "coeZQ"}[tuple(t["coe"])]
        return f"(.{ctor} {_ser_term(t['arg'])})"
    for op in ("add", "sub", "mul", "min", "max"):
        if op in t:
            suffix = {"nat": "N", "int": "Z", "rat": "Q"}[t[op]]
            return (f"(.{op}{suffix} {_ser_term(t['args'][0])} "
                    f"{_ser_term(t['args'][1])})")
    raise ValueError(f"bad typed term: {t!r}")


def _ser_prop(p):
    if "cmp" in p:
        ctor = {"nat": "cmpN", "int": "cmpZ", "rat": "cmpQ"}[p["cmp"]]
        return (f"(.{ctor} .{_OPS[p['op']]} {_ser_term(p['lhs'])} "
                f"{_ser_term(p['rhs'])})")
    if "bvar" in p:
        return f"(.bvar {_q(p['bvar'])})"
    if "const" in p:
        return f"(.const {str(p['const']).lower()})"
    for k in ("and", "or"):
        if k in p:
            return f"(.{k} {_ser_prop(p[k][0])} {_ser_prop(p[k][1])})"
    if "not" in p:
        return f"(.not {_ser_prop(p['not'])})"
    if "modal" in p:
        return f"(.modal .{p['modal']['mode']} {_ser_prop(p['modal']['inner'])})"
    if "unless" in p:
        return (f"(.unless {_ser_prop(p['unless'][0])} "
                f"{_ser_prop(p['unless'][1])})")
    if "branch" in p:
        b = p["branch"]
        return (f"(.branch {_ser_prop(b[0])} {_ser_prop(b[1])} "
                f"{_ser_prop(b[2])})")
    raise ValueError(f"bad typed proposition: {p!r}")


def transcribe(node, kinds):
    """This verifier's transcription: (lean_text, typed_json)."""
    typed = _type_prop(node, kinds)
    return _ser_prop(typed), typed


# -- proof regeneration -----------------------------------------------


def _world(params):
    slots = {"nat": [], "int": [], "rat": [], "bool": []}
    for p in params:
        name = p["name"]
        if not _IDENT.match(name):
            raise ValueError(f"bad parameter name: {name!r}")
        if p["kind"] == "nat":
            slots["nat"].append((name, name))
            slots["int"].append((name, f"({name} : Int)"))
            slots["rat"].append((name, f"({name} : Rat)"))
        elif p["kind"] == "int":
            slots["int"].append((name, name))
            slots["rat"].append((name, f"({name} : Rat)"))
        elif p["kind"] == "bool":
            slots["bool"].append((name, name))
        else:
            raise ValueError(f"bad parameter kind: {p['kind']}")
    fns = []
    for slot in ("nat", "int", "rat", "bool"):
        zero = "false" if slot == "bool" else "0"
        body = zero
        for name, val in reversed(slots[slot]):
            body = f"if s = {_q(name)} then {val} else {body}"
        fns.append(f"fun s => {body}" if slots[slot] else f"fun _ => {zero}")
    return "⟨" + ", ".join(fns) + "⟩"


def _proof_script(symbol, params, candidate_json, reference_json, helpers):
    if not _IDENT.match(symbol):
        raise ValueError(f"bad symbol: {symbol!r}")
    kinds = {}
    for p in params:
        if p["name"] in kinds:
            raise ValueError("duplicate parameter")
        kinds[p["name"]] = p["kind"]
    names = {"nat": "Nat", "int": "Int", "bool": "Bool"}
    binders = " ".join(f"({p['name']} : {names[p['kind']]})" for p in params)
    app = f"_root_.{symbol} " + " ".join(
        f"({p['name']} := {p['name']})" for p in params)
    signature = " → ".join([names[p["kind"]] for p in params] + ["Prop"])
    world = _world(params)
    unfold = ", ".join("_root_." + h for h in helpers)
    simp_only = ("simp only [Semantica.evalP, Semantica.TEval, "
                 "Semantica.CmpOp.applyN, Semantica.CmpOp.applyZ, "
                 "Semantica.CmpOp.apply]")
    chain = " <;> ".join([f"cases {p['name']}" for p in params
                          if p["kind"] == "bool"] + [simp_only])
    script = ("import Subject\nimport SemanticaKernel\n\n"
              f"example : {signature} := @_root_.{symbol}\n")
    for theorem, expr_json in (("translationChecked", candidate_json),
                               ("conditionChecked", reference_json)):
        if expr_json is None:
            continue
        data, _typed = transcribe(expr_json, kinds)
        script += (
            f"\ntheorem {theorem} {binders} : ({app}) ↔ "
            f"(Semantica.evalP {data} {world} = true) := by\n"
            f"  unfold _root_.{symbol}\n"
            f"  {chain} <;>\n"
            f"    first\n"
            f"      | rfl\n"
            f"      | omega\n"
            f"      | (simp [{unfold}] <;> omega)\n"
            f"      | (simp [{unfold}])\n"
            f"\n#print axioms {theorem}\n")
    return script


def _axioms_of(stdout, name, problems):
    m = re.search(rf"'{name}' depends on axioms: \[([^\]]*)\]", stdout)
    if m:
        used = sorted(a for a in m[1].split(", ") if a)
        bad = [a for a in used if a not in ALLOWED_AXIOMS]
        if bad:
            problems.append(f"{name} rests on unapproved axioms: "
                            + ", ".join(bad))
        return used
    if f"'{name}' does not depend on any axioms" in stdout:
        return []
    problems.append(f"missing axiom report for {name}")
    return None


# -- the verification proper -------------------------------------------


def verify(cert, source_text, module_bytes, symbol):
    problems = []

    def check(cond, msg):
        if not cond:
            problems.append(msg)

    check(cert.get("version") == "lean-certificate/1",
          f"unknown certificate version: {cert.get('version')}")
    core = {k: v for k, v in cert.items() if k != "certificate_id"}
    expect_id = _sha(json.dumps(core, sort_keys=True,
                                separators=(",", ":"), ensure_ascii=False))
    check(cert.get("certificate_id") == expect_id,
          "certificate_id does not match certificate contents")
    check(cert.get("source_sha256") == _sha(source_text),
          "source hash mismatch")
    check(cert.get("module_sha256")
          == hashlib.sha256(module_bytes).hexdigest(),
          "module hash mismatch")
    check(cert.get("symbol") == symbol, "symbol mismatch")
    check(cert.get("module_name") == "Subject", "module name mismatch")
    state = cert.get("state")
    check(state in ("VERIFIED", "REFUTED"), f"bad state: {state}")
    check(cert.get("verification_scope") == "universal-lean-checked",
          "verification scope is not the universal Lean scope")
    check(isinstance(cert.get("trusted_premises"), list)
          and bool(cert["trusted_premises"]),
          "trusted premises are missing")

    # Re-ground the source and re-run the kernel.
    try:
        interp = interpret_source(source_text)
    except SIRerror as exc:
        return [f"source does not ground: {exc}"]
    check(cert.get("reference_sir") == interp.expr.to_json(),
          "reference does not match the grounded source")
    check(cert.get("domain") == interp.domain.to_json(),
          "domain does not match the grounded source")
    check(cert.get("modality") == interp.modality, "modality mismatch")
    check(cert.get("assumptions") == [],
          "the Lean path admits no extra assumptions")
    try:
        candidate = Expr.from_json(cert["candidate_sir"])
    except (SIRerror, KeyError, TypeError, ValueError) as exc:
        return problems + [f"candidate SIR does not parse: {exc}"]
    # The source's deontic force is part of the claim: the kernel
    # wraps both the reference and the candidate in it before
    # comparing, exactly as certificate issuance does.
    reference = interp.expr
    model = candidate
    if interp.modality:
        reference = Expr.modal(interp.modality, reference)
        model = Expr.modal(interp.modality, candidate)
    outcome = check_equivalence(reference, model, interp.domain, [])
    check(outcome.state == state,
          f"kernel verdict {outcome.state} does not match the "
          f"certificate state {state}")

    env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN)
    build = _run(["lake", "build", "semantica_export"], _EXPORT_DIR, env)
    if build.returncode:
        return problems + ["cannot build the Lean exporter"]
    with tempfile.TemporaryDirectory() as directory:
        td = Path(directory)
        env["LEAN_PATH"] = str(td)
        (td / "Subject.lean").write_bytes(module_bytes)
        compiled = _run(["lean", "-o", "Subject.olean", "Subject.lean"],
                        td, env)
        check(compiled.returncode == 0, "the module does not compile")
        if compiled.returncode:
            return problems
        check(not re.search(r"uses [`']sorry[`']",
                            compiled.stdout + compiled.stderr),
              "the module's dependency chain uses sorry")
        run = _run([str(_EXPORT_BIN), "--module", "Subject", symbol],
                   td, env)
        if run.returncode:
            return problems + ["the exporter rejects the module: "
                               + run.stderr[:300]]
        payload = json.loads(run.stdout)
        check(payload.get("status") == "ok", "the exporter lowering failed")
        if payload.get("status") != "ok":
            return problems
        bad = [a for a in payload.get("axioms", [])
               if a not in ALLOWED_AXIOMS]
        check(not bad, "the declaration uses unapproved axioms: "
              + ", ".join(bad))
        check(payload.get("axioms") == cert.get("declaration_axioms"),
              "declaration axiom record mismatch")
        check(_sha(payload["decl_print"]) == cert.get("decl_fingerprint"),
              "declaration fingerprint mismatch: the declaration in the "
              "module differs from the certified one")
        deps = [{"name": n, "fingerprint": _sha(t)}
                for n, t in sorted(payload["dependency_prints"].items())]
        check(deps == cert.get("dependencies"),
              "dependency fingerprints mismatch: a dependency of the "
              "declaration differs from the certified one")
        check(_sha(json.dumps(deps, sort_keys=True,
                              separators=(",", ":"), ensure_ascii=False))
              == cert.get("dependencies_sha256"),
              "dependency fingerprint list hash mismatch")
        check(payload.get("params") == cert.get("params"),
              "parameters (the binders) mismatch")
        check(payload.get("lean_version") == cert.get("lean_version"),
              "Lean version mismatch")
        check(payload.get("sir") == cert.get("candidate_sir"),
              "candidate SIR mismatch: the module's translation differs "
              "from the certified one")

        # Re-derive the typed SIR with this file's transcription.
        kinds = {p["name"]: p["kind"] for p in cert["params"]}
        try:
            cand_text, cand_typed = transcribe(cert["candidate_sir"], kinds)
            check(cand_typed == cert["typed_sir"]["candidate"],
                  "candidate typed SIR mismatch")
            check(cand_text == cert["lean_data"]["candidate"],
                  "candidate Lean data mismatch")
            ref_json = cert["reference_sir"] if state == "VERIFIED" \
                else None
            if state == "VERIFIED":
                ref_text, ref_typed = transcribe(ref_json, kinds)
                check(ref_typed == cert["typed_sir"]["reference"],
                      "reference typed SIR mismatch")
                check(ref_text == cert["lean_data"]["reference"],
                      "reference Lean data mismatch")
            else:
                check(cert["typed_sir"]["reference"] is None
                      and cert["lean_data"]["reference"] is None,
                      "a REFUTED certificate carries no reference proof data")
        except (ValueError, KeyError, TypeError) as exc:
            return problems + [f"typed SIR re-derivation failed: {exc}"]

        # Regenerate the proof and compile only the regeneration.
        helpers = re.findall(r"^def ([A-Za-z][A-Za-z0-9_]*)\s",
                             module_bytes.decode(), re.M)
        try:
            script = _proof_script(symbol, cert["params"],
                                   cert["candidate_sir"], ref_json, helpers)
        except (ValueError, KeyError, TypeError) as exc:
            return problems + [f"proof regeneration failed: {exc}"]
        check(script == cert.get("proof_script"),
              "the recorded proof differs from the regenerated proof: "
              "a changed proof statement is rejected")
        if script != cert.get("proof_script"):
            return problems
        (td / "SemanticaKernel.lean").write_bytes(_KERNEL_FILE.read_bytes())
        kern = _run(["lean", "-o", "SemanticaKernel.olean",
                     "SemanticaKernel.lean"], td, env)
        if kern.returncode:
            return problems + ["the typed SIR kernel model does not build"]
        (td / "Check.lean").write_text(script)
        checked = _run(["lean", "Check.lean"], td, env)
        check(checked.returncode == 0,
              "the regenerated proof does not compile: "
              + checked.stdout[:300])
        if checked.returncode:
            return problems
        report = {}
        for name in ["translationChecked"] + (
                ["conditionChecked"] if state == "VERIFIED" else []):
            report[name] = _axioms_of(checked.stdout, name, problems)
        check(report == cert.get("proof_axioms"),
              "the proof axiom report differs from the certificate: "
              "a proof resting on other axioms is rejected")
        if state == "VERIFIED":
            check("conditionChecked" in cert.get("proof_axioms", {}),
                  "missing required proof obligation: conditionChecked")
        check("translationChecked" in cert.get("proof_axioms", {}),
              "missing required proof obligation: translationChecked")
    return problems


def main(argv):
    if len(argv) != 5:
        print(__doc__)
        return 2
    cert = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    source_text = Path(argv[2]).read_text(encoding="utf-8")
    module_bytes = Path(argv[3]).read_bytes()
    problems = verify(cert, source_text, module_bytes, argv[4])
    if problems:
        print("Lean certificate REJECTED")
        for p in problems:
            print(f"- {p}")
        return 1
    print("Lean certificate accepted")
    print(f"state: {cert['state']}")
    print(f"verification scope: {cert['verification_scope']}")
    print(f"declaration: {cert['symbol']} "
          f"(fingerprint {cert['decl_fingerprint'][:16]}...)")
    print(f"dependencies fingerprinted: {len(cert['dependencies'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
