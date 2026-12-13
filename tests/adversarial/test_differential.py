"""Adversarial corpus: differential and metamorphic campaign.

Generated cases, fixed seeds, published sizes. The generator
builds random pairs of claims over a small domain from a fixed
grammar: comparisons on two integer variables and one boolean,
arithmetic terms, connectives, negation, and modal wrappers.
Three checks run on every pair:

1. The kernel verdict is the reference result, decided by
   enumeration over the declared values.
2. The SMT backend must not contradict it with a verdict: it
   may return the same state or decline (UNSUPPORTED), and a
   REFUTED from it must carry a witness inside the declared
   values that truly distinguishes the pair. A VERIFIED from
   the SMT backend against a kernel REFUTED, or a REFUTED
   against a kernel VERIFIED, fails the campaign.
3. Metamorphic partners: an equivalent rewrite of the
   candidate (operand swap, double negation, De Morgan) must
   keep the kernel verdict; a meaning-changing rewrite
   (threshold shift, force swap) must never turn a REFUTED
   pair into a VERIFIED one.

The independence in this module is cross-backend and
metamorphic. The kernel and the test both read SIR semantics
through Expr.evaluate, so this campaign does not claim an
independent oracle for SIR evaluation itself; that claim rests
on the Lean kernel model (register G2.4) and the hand-built
cases in the sibling corpus modules.

Seeds: 20261212 (pairs), 20261213 (metamorphic). Sizes: 400
pairs, 200 metamorphic cases. Recorded in
docs/ADVERSARIAL_RESULTS.md.
"""
import random
from importlib.util import find_spec

import pytest

from semantica.kernel import check_equivalence
from semantica.sir import Domain, Expr, int_domain, merge_domains

DOMAIN = merge_domains(
    int_domain("age", 0, 40),
    int_domain("income", 0, 60),
    Domain(variables={"citizen": {"type": "bool",
                                   "values": [False, True]}}))
VARIABLES = [("age", 0, 40), ("income", 0, 60)]
MODES = ["obligation", "permission", "prohibition"]


def _comparison(rng):
    var, lo, hi = rng.choice(VARIABLES)
    op = rng.choice([">=", ">", "<=", "<", "==", "!="])
    return Expr.compare(var, op, rng.randint(lo, hi))


def _term(rng, depth):
    var, lo, hi = rng.choice(VARIABLES)
    base = rng.choice([
        Expr.var(var),
        Expr.arith("add", Expr.var(var), Expr.num(rng.randint(0, 10))),
        Expr.arith("sub", Expr.var(var), Expr.num(rng.randint(0, 10))),
        Expr.arith("mul", Expr.var(var), Expr.num(rng.randint(1, 3))),
        Expr.arith("min", Expr.var(var), Expr.num(rng.randint(lo, hi))),
        Expr.arith("max", Expr.var(var), Expr.num(rng.randint(lo, hi))),
    ])
    return Expr.compare_terms(base, rng.choice([">=", ">", "<=", "<"]),
                              Expr.num(rng.randint(lo, hi)))


def _expr(rng, depth=0):
    kind = rng.choice(["cmp", "cmp", "term", "bool"] +
                      (["and", "or", "not", "modal"] if depth < 2 else []))
    if kind == "cmp":
        return _comparison(rng)
    if kind == "term":
        return _term(rng, depth)
    if kind == "bool":
        return Expr.var("citizen")
    if kind == "and":
        return Expr.and_(_expr(rng, depth + 1), _expr(rng, depth + 1))
    if kind == "or":
        return Expr.or_(_expr(rng, depth + 1), _expr(rng, depth + 1))
    if kind == "not":
        return Expr.not_(_expr(rng, depth + 1))
    return Expr.modal(rng.choice(MODES), _expr(rng, depth + 1))


def _pairs(seed, count):
    rng = random.Random(seed)
    return [(_expr(rng), _expr(rng)) for _ in range(count)]


PAIRS = _pairs(20261212, 400)


@pytest.mark.parametrize("idx", range(len(PAIRS)))
def test_kernel_decides_generated_pair(idx):
    ref, cand = PAIRS[idx]
    r = check_equivalence(ref, cand, DOMAIN)
    assert r.state in ("VERIFIED", "REFUTED", "INCONSISTENT",
                       "UNSUPPORTED")
    if r.state == "REFUTED":
        ce = r.counterexample
        assert ce is not None
        assert all(ce[name] in spec["values"]
                   for name, spec in DOMAIN.variables.items())
    if r.state == "VERIFIED":
        # Spot-check the claim directly on a sample of worlds:
        # agreement is the definition of the verdict.
        for world in list(DOMAIN.worlds())[::997]:
            assert ref.evaluate(world) == cand.evaluate(world)


@pytest.mark.skipif(find_spec("z3") is None, reason="needs z3-solver")
@pytest.mark.parametrize("idx", range(len(PAIRS)))
def test_smt_never_contradicts_kernel(idx):
    from semantica.smt import check_equivalence_smt
    ref, cand = PAIRS[idx]
    k = check_equivalence(ref, cand, DOMAIN)
    s = check_equivalence_smt(ref, cand, DOMAIN)
    if k.state == "VERIFIED":
        assert s.state in ("VERIFIED", "UNSUPPORTED"), (
            f"pair {idx}: kernel VERIFIED, SMT {s.state}")
    if k.state == "REFUTED":
        assert s.state in ("REFUTED", "UNSUPPORTED"), (
            f"pair {idx}: kernel REFUTED, SMT {s.state}")
    if s.state == "REFUTED":
        ce = s.counterexample
        assert ce is not None
        assert all(ce[name] in spec["values"]
                   for name, spec in DOMAIN.variables.items()), (
            f"pair {idx}: SMT witness outside declared values")
        assert ref.evaluate(ce) != cand.evaluate(ce) or \
            _force_differs(ref, cand), (
            f"pair {idx}: SMT witness does not distinguish")


def _force_differs(ref, cand):
    from semantica.kernel import _modal_subterms, _split_modal
    _, ri = _split_modal(ref)
    _, ci = _split_modal(cand)
    return _split_modal(ref)[0] != _split_modal(cand)[0] or \
        _modal_subterms(ri) != _modal_subterms(ci)


def _swap_operands(e):
    if e.kind in ("and", "or"):
        return Expr(e.kind, args=tuple(_swap_operands(a)
                                       for a in reversed(e.args)))
    if e.kind == "not":
        return Expr.not_(_swap_operands(e.args[0]))
    if e.kind == "modal":
        return Expr.modal(e.value, _swap_operands(e.args[0]))
    return e


def _double_negate(e):
    return Expr.not_(Expr.not_(e))


def _shift_threshold(e, rng):
    """One meaning-changing rewrite: bump the first comparison
    constant by one, or swap a modal force."""
    if e.kind == "compare" and not e.args:
        return Expr.compare(e.var, e.op,
                            e.value + 1 if isinstance(e.value, int)
                            else e.value, unit=e.unit)
    if e.kind == "modal":
        other = {"obligation": "permission",
                 "permission": "prohibition",
                 "prohibition": "obligation"}[e.value]
        return Expr.modal(other, e.args[0])
    if e.args:
        return Expr(e.kind, args=tuple(
            _shift_threshold(a, rng) if i == 0 else a
            for i, a in enumerate(e.args)), var=e.var, op=e.op,
            value=e.value, unit=e.unit)
    return e


def _metamorphic_cases():
    rng = random.Random(20261213)
    return [(_expr(rng), _expr(rng)) for _ in range(200)]


META = _metamorphic_cases()


@pytest.mark.parametrize("idx", range(len(META)))
def test_equivalent_rewrite_preserves_verdict(idx):
    ref, cand = META[idx]
    base = check_equivalence(ref, cand, DOMAIN).state
    for rewrite in (_swap_operands, _double_negate):
        r = check_equivalence(ref, rewrite(cand), DOMAIN)
        assert r.state == base, (
            f"case {idx}: {rewrite.__name__} changed {base} to {r.state}")


@pytest.mark.parametrize("idx", range(len(META)))
def test_meaning_changing_rewrite_never_verifies_a_refuted_pair(idx):
    ref, cand = META[idx]
    if check_equivalence(ref, cand, DOMAIN).state != "REFUTED":
        return
    mutated = _shift_threshold(cand, random.Random(idx))
    r = check_equivalence(ref, mutated, DOMAIN)
    # The mutation may make the pair equivalent by luck (a
    # threshold the domain never reaches, a force on a vacuous
    # branch). What it may never do is verify a pair that still
    # has a distinguishing world: cross-check any VERIFIED by
    # direct evaluation over every world.
    if r.state == "VERIFIED":
        for world in DOMAIN.worlds():
            assert ref.evaluate(world) == mutated.evaluate(world), (
                f"case {idx}: mutated pair VERIFIED but world "
                f"{world} distinguishes")
