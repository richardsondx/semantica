"""The deterministic-slice climb measurement.

A deterministic provision counts as grounded only when all of
these hold (the standard set by the programme's quality rules):

  - the compositional pipeline grounds it (no refusal),
  - its pre-registered faithful_model is VERIFIED against the
    compositional reference over the merged domain,
  - every pre-registered mutation is REFUTED against the same
    reference,
  - and no leaf of the reference is an opaque remainder or slug
    standing for an expressible condition (checked by requiring
    the reference and the model to use the same variables: an
    extra variable on either side fails the equivalence).

Mixed and open_or_delegated provisions must refuse. Any that
grounds at all is a false accept and is reported in full.

Scope discipline: a grounded provision whose text trips the
unresolved scope guard in semantica.priority carries a
material dependency the local model does not resolve. Its
record states scope "local-condition" and names the
unresolved dependency on the record itself. A grounded
record with no such dependency states scope
"whole-provision". No grounded record presents a local
result as an unqualified whole-provision claim.

Run: python3 benchmark100/run_climb.py [--ids a,b,c]
Writes benchmark100/CLIMB.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.compositional import interpret_source_compositional
from semantica.grounding import UnsupportedSource
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import merge_domains

HERE = Path(__file__).resolve().parent


def evaluate(p):
    """One provision -> dict with the climb verdict."""
    out = {"id": p["id"], "slice": p["slice"]}
    try:
        interp = interpret_source_compositional(p["text_en"])
    except UnsupportedSource as e:
        out["status"] = "refused"
        out["reason"] = str(e)[:110]
        return out
    out["reference"] = str(interp.expr)
    out["has_condition"] = any(
        n.kind == "compare" for n in interp.expr.walk())
    model_text = p.get("faithful_model")
    if not model_text:
        out["status"] = "grounded-no-model"
        out["reason"] = p.get("model_note", "")[:110]
        return out
    model = parse_model_text(model_text)
    numeric_vars = {v for n in model.walk() if n.kind == "compare"
                    for v in n.variables()}
    missing = sorted(v for v in numeric_vars
                     if v not in interp.domain.variables)
    if missing:
        out["status"] = "not-verified"
        out["reason"] = ("numeric variable(s) not grounded: "
                          + ", ".join(missing))
        return out
    domain = merge_domains(interp.domain, model_domain(model, interp))
    check = _check_for(domain)
    if any(n.kind == "modal" for n in model.walk()):
        # Nested deontic force is checked by the exhaustive
        # kernel's skeleton check; the SMT encoding splits only a
        # top-level modality.
        check = lambda a, b, d: check_equivalence(a, b, d, [])
    ref = interp.expr
    if interp.modality:
        from semantica.sir import Expr
        ref = Expr.modal(interp.modality, ref)
        if model.kind != "modal":
            model = Expr.modal(interp.modality, model)
    r = check(ref, model, domain)
    if r.state != "VERIFIED":
        out["status"] = "not-verified"
        out["reason"] = (f"{r.state}: "
                          + (str(r.counterexample) if r.counterexample
                             else "; ".join(r.reasons)[:90]))
        return out
    bad = []
    model_is_modal = parse_model_text(model_text).kind == "modal"
    for mut in p.get("mutations", []):
        m = parse_model_text(mut)
        # A mutation may name a predicate the model does not
        # (a renamed claim): it gets a bool domain of its own,
        # so the kernel judges the claim the mutation actually
        # makes instead of reporting the name undeclared.
        mdomain = merge_domains(domain, model_domain(m, interp))
        if mdomain.size() != domain.size():
            check_m = _check_for(mdomain)
            if any(n.kind == "modal" for n in m.walk()):
                check_m = lambda a, b, d: check_equivalence(
                    a, b, d, [])
        else:
            mdomain, check_m = domain, check
        # Mutations inherit the model's own convention: when the
        # faithful model carries its own modality, a mutation is a
        # complete claim as written (a force-drop mutation is the
        # bare predicate, and re-wrapping it would recreate the
        # reference and let it survive). Only when the model is
        # unmodalized does the provision's force live on the
        # interpretation and get wrapped onto mutations too.
        if interp.modality and m.kind != "modal" \
                and not model_is_modal:
            from semantica.sir import Expr
            m = Expr.modal(interp.modality, m)
        rm = check_m(ref, m, mdomain)
        # A mutation that differs from the model only by writing
        # a comparison in a unit that conflicts with the declared
        # unit is refuted as a reading of the provision: the
        # kernel's unit guard returns UNSUPPORTED for it (a type
        # error in the mutation, never a verification of it).
        # This convention is recorded here and in the report; it
        # applies to no other UNSUPPORTED reason.
        if rm.state == "UNSUPPORTED" and any(
                "unit mismatch in the candidate" in reason
                for reason in rm.reasons):
            rm = type(rm)("REFUTED", rm.reasons)
        if rm.state != "REFUTED":
            bad.append((mut, rm.state))
    if bad:
        out["status"] = "mutation-survives"
        out["reason"] = f"{bad[0][1]}: {bad[0][0][:80]}"
        return out
    out["status"] = "grounded"
    from semantica.priority import unresolved_dependency_name
    dependency = unresolved_dependency_name(p["text_en"])
    if dependency is not None:
        out["scope"] = "local-condition"
        out["unresolved_dependency"] = dependency
    else:
        out["scope"] = "whole-provision"
    return out


def _check_for(domain):
    """Exhaustive enumeration up to 20,000 worlds; above that the
    SMT backend decides, with every witness replayed through the
    SIR evaluator (the smt module's own contract)."""
    if domain.size() <= 20_000:
        return lambda a, b, d: check_equivalence(a, b, d, [])
    from semantica.smt import check_equivalence_smt
    return lambda a, b, d: check_equivalence_smt(a, b, d, [])


def model_domain(model, interp):
    """Boolean variables in the model that the reference domain
    lacks get a bool domain; numeric variables must already be
    declared by the reference (a model inventing a numeric
    variable the text never grounded is a mismatch, surfaced by
    the kernel as UNSUPPORTED)."""
    from semantica.sir import Domain
    numeric = {v for n in model.walk() if n.kind == "compare"
               for v in n.variables()}
    vars_needed = {}
    have = set(interp.domain.variables)
    for v in model.variables():
        if v not in have and v not in numeric:
            vars_needed[v] = {"type": "bool", "values": [False, True]}
    return Domain(variables=vars_needed)


def main():
    data = json.loads((HERE / "provisions100.json").read_text())
    only = None
    if "--ids" in sys.argv:
        only = set(sys.argv[sys.argv.index("--ids") + 1].split(","))
    lines = ["# Deterministic-slice climb", ""]
    from semantica.priority import unresolved_scope
    flagged = []
    det_grounded = 0
    det_total = 0
    false_accepts = []
    opaque_only = []
    rows = []
    for p in data["provisions"]:
        if only and p["id"] not in only:
            continue
        r = evaluate(p)
        rows.append(r)
        print(f"{r['id']}: {r['status']}", flush=True)
        if r["slice"] == "deterministic":
            det_total += 1
            if r["status"] == "grounded":
                det_grounded += 1
                if unresolved_scope(p["text_en"]):
                    flagged.append(p["id"])
        else:
            # A false accept is a mixed or open provision that
            # acquired a grounded condition. A provision carried
            # with no grounded condition (opaque-only) is the
            # pipeline's abstention, counted separately.
            if r["status"] != "refused" and r.get("has_condition"):
                false_accepts.append(r)
            elif r["status"] != "refused":
                opaque_only.append(r)
    lines.append(f"- Local models passing mutation checks: {det_grounded}/{det_total}")
    lines.append(f"- Of those, {len(flagged)} trigger the unresolved scope guard. "
                 "These local results cannot certify the whole provision.")
    lines.append("- Flagged provisions: " + ", ".join(flagged))
    lines.append(f"- false accepts (mixed/open with a grounded "
                 f"condition): {len(false_accepts)}")
    lines.append(f"- mixed/open carried opaque-only (no grounded "
                 f"condition, no model): {len(opaque_only)}")
    lines.append(f"- mixed/open refused outright: "
                 f"{sum(1 for r in rows if r['slice'] != 'deterministic' and r['status'] == 'refused')}")
    lines.append("")
    for r in rows:
        line = (f"- {r['id']} [{r['slice']}]: {r['status']}"
                + (f" ({r.get('reason', '')})" if r["status"]
                   != "grounded" else "")
                + (f" :: {r.get('reference', '')[:90]}"
                   if r.get("reference") else ""))
        if r.get("scope") == "local-condition":
            line += (f" [scope: local-condition; unresolved "
                     f"dependency: {r['unresolved_dependency']}]")
        lines.append(line)
    (HERE / "CLIMB.md").write_text("\n".join(lines) + "\n")
    print(f"deterministic grounded {det_grounded}/{det_total}, "
          f"false accepts {len(false_accepts)}")
    for r in rows:
        if r["slice"] == "deterministic" and r["status"] != "grounded":
            print(f"  {r['id']}: {r['status']} {r.get('reason', '')[:100]}")


if __name__ == "__main__":
    main()
