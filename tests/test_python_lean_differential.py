"""Differential campaign between the Python SIR and the Lean
semantics in lean/SemanticaKernel.lean.

This is differential testing. It is evidence, not proof: it
compares two implementations on generated cases and reports
disagreements. The proved correspondence is the embedding
theorem evalP_ofExpr in the Lean file itself.

Two campaigns, both with fixed seeds and fixed sizes so a run is
reproducible:

- Evaluation campaign (seed 20261213): 240 generated expressions,
  each evaluated by Python and by Lean's evalP (on the typed SIR
  transcription) on up to 8 integer-valued worlds each. The
  worlds are integer-valued because the typed data reads its
  variables from the Int slot; rational constants do appear in
  the expressions and exercise the rational comparisons.
- Verdict campaign (seed 20261214): 160 generated
  reference/candidate pairs, each decided by the Python kernel
  and by Lean's checkEquiv over the same 48 worlds (a full
  product of the value sets below, with rational world values
  included). The verdicts must agree on every pair.

Skipped when no Lean toolchain is present.
"""
import os
import random
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / "lean" / "SemanticaKernel.lean"
_TOOLCHAIN = (ROOT / "lean" / "export" / "lean-toolchain").read_text().strip()

import sys  # noqa: E402

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from semantica.kernel import check_equivalence  # noqa: E402
from semantica.sir import Domain, Expr  # noqa: E402
from semantica.sir_lean import transcribe  # noqa: E402

SEED_EVAL = 20261213
N_EVAL = 240
WORLDS_PER_EXPR = 8
SEED_VERDICT = 20261214
N_PAIRS = 160

KINDS = {"x": "int", "y": "int", "a": "bool", "b": "bool"}
NUM_POOL = [Fraction(-3), Fraction(-1), Fraction(0), Fraction(1),
            Fraction(2), Fraction(5), Fraction(17), Fraction(18),
            Fraction(19), Fraction(40), Fraction(1, 2), Fraction(3, 2),
            Fraction(-5, 2), Fraction(7, 3)]
OPS = [">=", ">", "<=", "<", "==", "!="]
MODES = ["obligation", "permission", "prohibition",
         "power", "immunity", "exemption"]


def _lean():
    p = shutil.which("lean")
    if p:
        return p
    cand = Path.home() / ".elan" / "bin" / "lean"
    return str(cand) if cand.exists() else None


pytestmark = pytest.mark.skipif(_lean() is None,
                                reason="no Lean toolchain available")


# -- generation ---------------------------------------------------------


def gen_term(rng, depth):
    if depth <= 0 or rng.random() < 0.45:
        if rng.random() < 0.6:
            return Expr.var(rng.choice(["x", "y"]))
        return Expr.num(rng.choice(NUM_POOL))
    op = rng.choice(["add", "sub", "mul", "min", "max"])
    return Expr.arith(op, gen_term(rng, depth - 1),
                      gen_term(rng, depth - 1))


def gen_prop(rng, depth):
    r = rng.random()
    if depth <= 0 or r < 0.34:
        if rng.random() < 0.55:
            return Expr.compare(rng.choice(["x", "y"]), rng.choice(OPS),
                                rng.choice(NUM_POOL))
        return Expr.compare_terms(gen_term(rng, 1), rng.choice(OPS),
                                  gen_term(rng, 1))
    if r < 0.44:
        return Expr.var(rng.choice(["a", "b"]))
    if r < 0.58:
        f = Expr.and_ if rng.random() < 0.5 else Expr.or_
        return f(gen_prop(rng, depth - 1), gen_prop(rng, depth - 1))
    if r < 0.66:
        return Expr.not_(gen_prop(rng, depth - 1))
    if r < 0.76:
        return Expr.modal(rng.choice(MODES), gen_prop(rng, depth - 1))
    if r < 0.87:
        return Expr.unless_(gen_prop(rng, depth - 1),
                            gen_prop(rng, depth - 1))
    pairs = [(gen_prop(rng, depth - 1), gen_prop(rng, depth - 1))]
    if rng.random() < 0.4:
        pairs.append((gen_prop(rng, depth - 1), gen_prop(rng, depth - 1)))
    return Expr.decide(pairs, gen_prop(rng, depth - 1))


def mutate(rng, expr):
    """A small change to an expression, or the expression itself."""
    r = rng.random()
    if r < 0.30:
        return expr
    j = expr.to_json()

    def walk(node):
        if isinstance(node, dict):
            if node.get("kind") == "compare" \
                    and isinstance(node.get("value"), int):
                node["value"] += rng.choice([-2, -1, 1, 2])
                return True
            if node.get("kind") == "num" \
                    and isinstance(node.get("value"), int):
                node["value"] += rng.choice([-1, 1])
                return True
            if node.get("kind") == "modal":
                node["value"] = rng.choice(
                    [m for m in MODES if m != node["value"]])
                return True
            for v in node.values():
                if walk(v):
                    return True
        elif isinstance(node, list):
            for v in node:
                if walk(v):
                    return True
        return False

    if walk(j):
        return Expr.from_json(j)
    return Expr.not_(expr)


# -- Lean rendering for the kernel campaign ------------------------------


def rat_text(fr):
    if fr.denominator == 1:
        return f"({fr.numerator} : Rat)"
    return f"({fr.numerator} / {fr.denominator} : Rat)"


def kernel_term(node):
    kind = node["kind"]
    if kind == "var":
        return f"(.var \"{node['var']}\")"
    if kind == "num":
        v = node["value"]
        fr = Fraction(v) if isinstance(v, int) else Fraction(v["fraction"])
        return f"(.const {rat_text(fr)})"
    if kind == "arith":
        args = [kernel_term(a) for a in node["args"]]
        text = args[0]
        for a in args[1:]:
            text = f"(.{node['value']} {text} {a})"
        return text
    raise ValueError(kind)


def kernel_expr(node):
    kind = node["kind"]
    op = {">=": "ge", ">": "gt", "<=": "le", "<": "lt",
          "==": "eq", "!=": "ne"}
    if kind == "compare":
        if node.get("args"):
            return (f"(.cmpT {kernel_term(node['args'][0])} "
                    f"{kernel_term(node['args'][1])} .{op[node['op']]})")
        v = node["value"]
        fr = Fraction(v) if isinstance(v, int) else Fraction(v["fraction"])
        return f"(.cmp \"{node['var']}\" .{op[node['op']]} {rat_text(fr)})"
    if kind == "var":
        return f"(.var \"{node['var']}\")"
    if kind == "const":
        return f"(.const {str(node['value']).lower()})"
    if kind in ("and", "or"):
        text = kernel_expr(node["args"][0])
        for a in node["args"][1:]:
            text = f"(.{kind} {text} {kernel_expr(a)})"
        return text
    if kind == "not":
        return f"(.not {kernel_expr(node['args'][0])})"
    if kind == "modal":
        return f"(.modal .{node['value']} {kernel_expr(node['args'][0])})"
    if kind == "unless":
        return (f"(.unless {kernel_expr(node['args'][0])} "
                f"{kernel_expr(node['args'][1])})")
    if kind == "decide":
        args = node["args"]
        text = kernel_expr(args[-1])
        for i in range(len(args) - 3, -1, -2):
            text = (f"(.branch {kernel_expr(args[i])} "
                    f"{kernel_expr(args[i + 1])} {text})")
        return text
    raise ValueError(kind)


def kernel_world(w):
    def fn(entries, zero):
        body = zero
        for name, val in reversed(entries):
            body = f"if s = \"{name}\" then {val} else {body}"
        return f"fun s => {body}"

    vals = fn([(k, rat_text(Fraction(w[k]))) for k in ("x", "y")], "(0 : Rat)")
    bools = fn([(k, str(w[k]).lower()) for k in ("a", "b")], "false")
    return f"⟨{vals}, {bools}⟩"


def typed_world(w):
    def fn(entries, zero):
        if not entries:
            return f"fun _ => {zero}"
        body = zero
        for name, val in reversed(entries):
            body = f"if s = \"{name}\" then {val} else {body}"
        return f"fun s => {body}"

    ints = fn([("x", str(w["x"])), ("y", str(w["y"]))], "0")
    rats = fn([("x", f"({w['x']} : Rat)"), ("y", f"({w['y']} : Rat)")],
              "(0 : Rat)")
    bools = fn([("a", str(w["a"]).lower()), ("b", str(w["b"]).lower())],
               "false")
    return f"⟨fun _ => 0, {ints}, {rats}, {bools}⟩"


# -- Lean running ----------------------------------------------------------


@pytest.fixture(scope="module")
def kernel_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("diffkernel")
    (d / "SemanticaKernel.lean").write_bytes(KERNEL.read_bytes())
    env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN)
    r = subprocess.run([_lean(), "-o", "SemanticaKernel.olean",
                        "SemanticaKernel.lean"], cwd=d, env=env,
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    return d


def run_checks(kernel_dir, name, defs, check_lines):
    """Write one Lean file holding the shared definitions and the
    checks (chunked, so no single list literal is deep), run it,
    and return the printed list of failing check names."""
    parts = ["import SemanticaKernel\n\nopen Semantica\n"]
    parts += defs
    chunks = [check_lines[i:i + 200]
              for i in range(0, len(check_lines), 200)]
    names = []
    for k, chunk in enumerate(chunks):
        parts.append(f"def checks{k} : List (String × Bool) := [\n"
                     + ",\n".join(chunk) + "]\n")
        names.append(f"checks{k}")
    parts.append("def checks : List (String × Bool) := "
                 + " ++ ".join(names) + "\n")
    parts.append("#eval checks.filter (fun p => !p.2) |>.map Prod.fst\n")
    f = kernel_dir / name
    f.write_text("\n".join(parts), encoding="utf-8")
    env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN,
               LEAN_PATH=str(kernel_dir))
    r = subprocess.run([_lean(), str(f)], capture_output=True, text=True,
                       timeout=900, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = [ln.strip() for ln in (r.stdout + r.stderr).splitlines()
             if ln.strip().startswith("[")]
    assert lines, r.stdout + r.stderr
    return lines[-1]


# -- campaigns -------------------------------------------------------------


def test_evalp_differential_campaign(kernel_dir):
    rng = random.Random(SEED_EVAL)
    xs = [-2, 0, 3, 17, 18, 19, 40]
    ys = [-5, 0, 7, 18]
    defs = []
    lines = []
    total = 0
    for i in range(N_EVAL):
        expr = gen_prop(rng, 3)
        data, _typed = transcribe(expr.to_json(), KINDS)
        defs.append(f"def d{i} : Semantica.SIRP := {data}\n")
        for j in range(WORLDS_PER_EXPR):
            w = {"x": rng.choice(xs), "y": rng.choice(ys),
                 "a": rng.random() < 0.5, "b": rng.random() < 0.5}
            expected = expr.evaluate(w)
            lines.append(
                f"  (\"e{i}w{j}\", Semantica.evalP d{i} "
                f"{typed_world(w)} == {str(expected).lower()})")
            total += 1
    result = run_checks(kernel_dir, "EvalCampaign.lean", defs, lines)
    assert result == "[]", \
        f"evalP disagrees with Python evaluate on: {result}"
    assert total == N_EVAL * WORLDS_PER_EXPR


def test_kernel_verdict_differential_campaign(kernel_dir):
    rng = random.Random(SEED_VERDICT)
    xs = [Fraction(-2), Fraction(0), Fraction(19), Fraction(3, 2)]
    ys = [Fraction(-5), Fraction(0), Fraction(7)]
    worlds = [{"x": x, "y": y, "a": a, "b": b}
              for x in xs for y in ys
              for a in (False, True) for b in (False, True)]
    assert len(worlds) == 48
    domain = Domain(variables={
        "x": {"type": "int", "values": xs},
        "y": {"type": "int", "values": ys},
        "a": {"type": "bool", "values": [False, True]},
        "b": {"type": "bool", "values": [False, True]},
    })
    world_list = "[" + ", ".join(kernel_world(w) for w in worlds) + "]"
    defs = [f"def worlds : List Semantica.World := {world_list}\n"]
    lines = ["  (\"inc\", (match Semantica.checkEquiv (.const true) "
             "(.const false) worlds [.const false] with "
             "| .inconsistent => true | _ => false))"]
    counts = {"VERIFIED": 0, "REFUTED": 0}
    for i in range(N_PAIRS):
        ref = gen_prop(rng, 3)
        cand = mutate(rng, ref)
        outcome = check_equivalence(ref, cand, domain, [])
        assert outcome.state in counts, outcome
        counts[outcome.state] += 1
        defs.append(f"def r{i} : Semantica.Expr := "
                    f"{kernel_expr(ref.to_json())}\n")
        defs.append(f"def c{i} : Semantica.Expr := "
                    f"{kernel_expr(cand.to_json())}\n")
        lines.append(
            f"  (\"p{i}\", (match Semantica.checkEquiv r{i} c{i} "
            f"worlds [] with "
            f"| .verified => \"VERIFIED\" | .refuted _ => \"REFUTED\" "
            f"| .inconsistent => \"INCONSISTENT\") "
            f"== \"{outcome.state}\")")
    result = run_checks(kernel_dir, "VerdictCampaign.lean", defs, lines)
    assert result == "[]", \
        f"checkEquiv disagrees with the Python kernel on: {result}"
    # The campaign is only meaningful if both verdicts occur.
    assert counts["VERIFIED"] >= 20, counts
    assert counts["REFUTED"] >= 20, counts
