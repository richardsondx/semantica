"""Interpretation sensitivity analysis.

Verification asks whether a bundle's conclusion holds.
Sensitivity analysis asks how fragile the conclusion is:
which declared change would move it, which premise carries
it, and where two defensible readings first part company.
The engine measures fragility. It never picks a winner
among defensible readings, and it never invents a reading:
every variant it tests rests on a basis the bundle or the
repository declares.

The pieces:

- Variants. A variant is the bundle's claim under one
  declared change: a competing reading a precedent adopts,
  a competing reading declared on another ground, a reading
  a canon selects when applied alone, or an exception
  guard declared in sensitivity/declared_variants.json.
  Each variant records its dimension, its basis and its
  evidence label. A variant whose basis is a user-supplied
  assumption, an unresolved question or a declared
  paraphrase is labelled speculative. A speculative variant
  is never presented as equally supported.

- Disagreement witnesses. For each pair of expressions
  (the baseline and each variant, and each pair of
  variants) the engine searches the declared domain for a
  separating world: the first in the domain's enumeration
  order, and the smallest under this ordering: worlds
  compare first by the sum of the absolute values of their
  numeric variables, then by their values in declared
  variable order, numbers ascending, False before True,
  labels in text order. The search enumerates every world
  in the declared domain, so a pair that does not separate
  is reported as agreeing on every world of the declared
  domain. The report claims nothing outside that domain.
  Two expressions that differ only in deontic force
  evaluate identically; the kernel compares force
  structurally, and so does this search.

- Premise sensitivity. Each premise is removed, weakened,
  strengthened and replaced, one at a time, on copies,
  through the challenge machinery where it fits. The
  original bundle is never mutated. Weakening and
  strengthening move the premise's kind one step along
  KIND_LADDER. A premise weakened to an unresolved
  question carries nothing: the items it alone supports
  leave the weakened copy. Replacement is defined only
  where the bundle declares an alternative: a premise
  that supports an authority node has as its declared
  alternative the premise supporting another node for the
  same provision that adopts a different reading. The
  replaced copy drops the premise and promotes the
  alternative reading. A premise with no declared
  alternative records replacement as not applicable.

- Canon sensitivity. Where a bundle declares canons and
  the repository carries a declared statutory context for
  the bundle, the canon machinery of semantica/canons.py
  runs over the declared readings: the declared canon set,
  each canon alone, and the declared set with each canon
  removed. Two canons that select different readings when
  applied alone are a conflict, reported with both
  outcomes.

- Precedent sensitivity. Each authority node is removed
  on a copy and the bundle is reassessed. The governing
  precedent is also replaced by each declared alternative
  node, and the reading that governs in its place is
  recorded. Two nodes in one graph that adopt different
  readings are a disagreement, reported with both
  outcomes and the resolution at the bundle date.

- Temporal sensitivity. The bundle is reassessed at each
  date the bundle and its dependencies declare: the
  bundle date, each authority node's first and last
  active dates, each dependency's effective date. A date
  where the conclusion changes is a change point. A
  bundle that declares no dates reports temporal
  sensitivity as not applicable. No date is invented.

- Classification. The conclusion is the governing
  reading, the supported scope and the scope result
  together. The classification is one of:
  contradicted: one declared change makes a different
    named reading govern, or a conflict stands unresolved
    at the bundle date;
  underdetermined: the baseline conclusion selects no
    governing reading while declared readings disagree,
    or the claimed scope is INSUFFICIENT on the baseline
    evidence;
  premise-sensitive: a premise change moves the
    conclusion without flipping the governing reading to
    another named reading;
  robust: no declared single change moves the conclusion.

- Certificates. Each analysed bundle receives a
  sensitivity certificate (sensitivity-certificate/1):
  the variants, the witnesses, the premise ranking, the
  canon, precedent and temporal results, the conflicts,
  the unresolved dependencies, the evidence gaps, the
  classification and the scope. The certificate carries
  no timestamp and no random element, so the same bundle
  produces the same certificate bytes on every run.
"""
from __future__ import annotations

import copy
import json
from fractions import Fraction
from pathlib import Path

from .authority import resolve as resolve_authority
from .bundle import PREMISE_KINDS, bundle_hash
from .canons import apply_canons
from .challenge import remove_premise
from .completeness import assess_bundle
from .dependencies import analyze_dependencies
from .kernel import _modal_subterms, _split_modal, sha256_text
from .parser import parse_model_text
from .readings import load_readings
from .sir import Domain, Expr, merge_domains

CERTIFICATE_VERSION = "sensitivity-certificate/1"

ROOT = Path(__file__).resolve().parent.parent

# Evidence kinds from strongest to weakest standing. A
# premise weakened one step moves one place down this
# ladder; a premise strengthened one step moves one place
# up. The ladder holds exactly the kinds semantica/bundle.py
# declares.
KIND_LADDER = (
    "direct source evidence",
    "judicially established premise",
    "trusted external fact",
    "explicitly declared interpretation",
    "inferred consequence",
    "user-supplied assumption",
    "unresolved question",
)
assert set(KIND_LADDER) == set(PREMISE_KINDS)

_SPECULATIVE_KINDS = ("user-supplied assumption",
                      "unresolved question")

_SCOPE_STATEMENT = (
    "Sensitivity is computed over the bundle's declared "
    "domain, declared readings, declared premises, "
    "declared canons, declared authority graph and "
    "declared dates. A result states what happens under "
    "those declared changes only. It claims nothing about "
    "readings, premises or dates the bundle and the "
    "repository do not declare.")


# ---------------------------------------------------------------- helpers

def _copy(bundle):
    from .bundle import InterpretationBundle
    return InterpretationBundle.from_json(
        copy.deepcopy(bundle.to_json()))


def _jsonable(value):
    """Convert a value to plain JSON data, deterministically.
    Fractions ride as {"fraction": "n/d"}, the encoding
    semantica/sir.py uses for rational constants."""
    if isinstance(value, Fraction):
        return {"fraction": f"{value.numerator}/"
                            f"{value.denominator}"}
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _world_json(world: dict) -> dict:
    return {k: _jsonable(world[k]) for k in sorted(world)}


def conclusion_signature(assessment: dict) -> dict:
    """The conclusion of an assessment, as comparable data:
    the governing reading, the scope outcome, and the
    findings. Two assessments with the same signature
    conclude the same thing for sensitivity purposes."""
    c = assessment["conclusion"]
    return {
        "governing_reading": c["governing_reading"],
        "expression_reading": c["expression_reading"],
        "expression_matches_governing":
            c["expression_matches_governing"],
        "readings_agree": c["readings_agree"],
        "disagreements": sorted(
            d["reading"] for d in c["disagreements"]),
        "supported_scope": assessment["supported_scope"],
        "scope_result": assessment["scope_result"],
        "findings": sorted(
            f"{f['check']}: {f['item']}"
            for f in assessment["completeness"]["findings"]),
    }


def _effect(before: dict, after: dict) -> tuple:
    """The size of a change between two conclusion
    signatures, as (level, text). Level 3: the governing
    reading flips to a different named reading. Level 2:
    the governing reading is lost or gained, or the
    supported scope or scope result changes. Level 1: the
    disagreements or findings change and the governing
    reading and scope stay. Level 0: no change."""
    if before == after:
        return 0, "no change to the conclusion"
    bg, ag = before["governing_reading"], \
        after["governing_reading"]
    if bg != ag:
        if bg is not None and ag is not None:
            return 3, (f"the governing reading changes "
                       f"from {bg} to {ag}")
        if ag is None:
            return 2, (f"the governing reading {bg} is "
                       "lost; no reading governs")
        return 2, (f"a governing reading appears: {ag}; "
                   "none governed before")
    if before["supported_scope"] != after["supported_scope"] \
            or before["scope_result"] != \
            after["scope_result"]:
        return 2, (f"the supported scope changes from "
                   f"{before['supported_scope']} "
                   f"({before['scope_result']}) to "
                   f"{after['supported_scope']} "
                   f"({after['scope_result']})")
    return 1, ("the disagreements or findings change; the "
               "governing reading and the supported scope "
               "stay")


def _signature_summary(sig: dict) -> dict:
    return {"governing_reading": sig["governing_reading"],
            "supported_scope": sig["supported_scope"],
            "scope_result": sig["scope_result"]}


# ---------------------------------------------------------------- variants

def _evidence_label(origin_kind: str) -> str:
    if origin_kind in _SPECULATIVE_KINDS:
        return "speculative"
    return "evidence-supported"


def generate_variants(bundle, declared_variants=()) -> list:
    """The variants of one bundle that its declared data
    supports, before the canon sweep adds its own. Each
    variant is a dict with id, dimension, name,
    evidence_label, basis, expression (an Expr) and domain
    (the domain its expression ranges over)."""
    variants = []
    baseline_json = bundle.semantic_expression.to_json()
    nodes_by_reading = {}
    if bundle.authority_graph is not None:
        for node in bundle.authority_graph.nodes:
            nodes_by_reading.setdefault(
                node.reading, []).append(node.id)
    premise_for_item = {}
    for premise in bundle.premises:
        for item in premise.supports:
            premise_for_item.setdefault(item, premise.id)
    for reading in bundle.competing_interpretations:
        if reading.expression.to_json() == baseline_json:
            continue
        if reading.name in nodes_by_reading:
            nodes = sorted(nodes_by_reading[reading.name])
            basis = (f"authority node(s) {', '.join(nodes)} "
                     f"adopt this reading")
            supporters = [premise_for_item[n] for n in nodes
                          if n in premise_for_item]
            if supporters:
                basis += (f"; premise "
                          f"{', '.join(sorted(supporters))} "
                          "carries the node(s)")
            dimension = "precedent selection"
        else:
            basis = ("declared as a competing reading of "
                     f"this bundle, with origin kind "
                     f"{reading.origin_kind}")
            dimension = "grounding choice"
        variants.append({
            "id": f"variant-{reading.id}",
            "dimension": dimension,
            "name": reading.name,
            "evidence_label": _evidence_label(
                reading.origin_kind),
            "basis": basis,
            "expression": reading.expression,
            "domain": bundle.domain,
        })
    for entry in declared_variants:
        if entry["interpretation_id"] != \
                bundle.interpretation_id:
            continue
        guard = parse_model_text(entry["guard_model"])
        domain_data = bundle.domain.to_json()
        for var in entry["guard_variables"]:
            domain_data["variables"][var] = {
                "type": "bool", "values": [False, True]}
        variants.append({
            "id": entry["id"],
            "dimension": entry["dimension"],
            "name": entry["name"],
            "evidence_label": entry["evidence_label"],
            "basis": entry["basis"],
            "expression": Expr.and_(
                bundle.semantic_expression,
                Expr.not_(guard)),
            "domain": Domain.from_json(domain_data),
        })
    return variants


def load_declared_variants(path=None) -> list:
    """The declared variant data of
    sensitivity/declared_variants.json: variant
    declarations that rest on repository material outside
    the bundles themselves. Each entry names its basis.
    An entry with no basis is rejected."""
    path = Path(path) if path else \
        ROOT / "sensitivity" / "declared_variants.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data["entries"]
    for entry in entries:
        if not entry.get("basis"):
            raise ValueError(
                f"declared variant {entry.get('id')} "
                "carries no basis")
        if entry["evidence_label"] not in (
                "evidence-supported", "speculative"):
            raise ValueError(
                f"declared variant {entry['id']} carries "
                f"unknown evidence label "
                f"{entry['evidence_label']!r}")
    return entries


# ---------------------------------------------------------------- witnesses

def _force_differs(a: Expr, b: Expr) -> bool:
    """Deontic force comparison, mirroring the kernel: the
    root modes must match, and the modal subterms below
    the root must match in force and content."""
    mode_a, inner_a = _split_modal(a)
    mode_b, inner_b = _split_modal(b)
    if mode_a != mode_b:
        return True
    return _modal_subterms(inner_a) != _modal_subterms(inner_b)


def _world_order_key(world: dict, names: list) -> tuple:
    total = Fraction(0)
    parts = []
    for name in names:
        v = world[name]
        if isinstance(v, bool):
            parts.append((1, Fraction(int(v)), ""))
        elif isinstance(v, (int, Fraction)):
            total += abs(Fraction(v))
            parts.append((0, Fraction(v), ""))
        else:
            parts.append((2, Fraction(0), str(v)))
    return (total, tuple(parts))


def find_witness(expr_a: Expr, expr_b: Expr,
                 domain: Domain) -> dict:
    """Search the declared domain for a world where two
    expressions part company. The search enumerates every
    world in the domain. first_world is the first
    separating world in enumeration order; smallest_world
    is the smallest separating world under the ordering
    stated in this module's docstring. A pair that differs
    only in deontic force separates structurally: every
    world shows the difference, and the first world is
    reported as the witness with the kind stated."""
    names = list(domain.variables.keys())
    total = domain.size()
    scope = (f"The search enumerated every world in the "
             f"declared domain ({total} worlds); the result "
             "decides separation inside the declared domain "
             "only.")
    if _force_differs(expr_a, expr_b):
        first = next(domain.worlds(), None)
        return {"separated": True, "kind": "deontic force",
                "first_world": _world_json(first)
                if first is not None else None,
                "smallest_world": _world_json(first)
                if first is not None else None,
                "worlds_searched": total, "scope": scope,
                "note": "the expressions differ in deontic "
                        "force; evaluation alone cannot "
                        "separate them, so the first world "
                        "of the domain is the witness"}
    separating = []
    for world in domain.worlds():
        if expr_a.evaluate(world) != expr_b.evaluate(world):
            separating.append(world)
    if not separating:
        return {"separated": False, "kind": "none",
                "first_world": None, "smallest_world": None,
                "worlds_searched": total, "scope": scope,
                "note": "the expressions agree on every "
                        "world in the declared domain"}
    smallest = min(separating,
                   key=lambda w: _world_order_key(w, names))
    return {"separated": True, "kind": "evaluation",
            "first_world": _world_json(separating[0]),
            "smallest_world": _world_json(smallest),
            "worlds_searched": total, "scope": scope,
            "note": ""}


def witness_search(bundle, variants: list) -> list:
    """Witnesses for the baseline against each variant and
    for each pair of variants. A pair whose domains
    conflict cannot be searched; the pair records the
    problem instead of a result."""
    members = [{
        "id": "baseline",
        "expression": bundle.semantic_expression,
        "domain": bundle.domain,
    }] + variants
    results = []
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            a, b = members[i], members[j]
            try:
                domain = merge_domains(a["domain"],
                                       b["domain"])
            except Exception as e:
                results.append({
                    "a": a["id"], "b": b["id"],
                    "separated": None, "kind": "unsearched",
                    "first_world": None,
                    "smallest_world": None,
                    "worlds_searched": 0, "scope": "",
                    "note": f"the pair's domains conflict: "
                            f"{e}"})
                continue
            found = find_witness(a["expression"],
                                 b["expression"], domain)
            if a["expression"].to_json() == \
                    b["expression"].to_json():
                found["note"] = ("the two expressions are "
                                 "identical; they agree on "
                                 "every world in the declared "
                                 "domain by construction")
            results.append({"a": a["id"], "b": b["id"],
                            **found})
    return results


# ---------------------------------------------------------------- premises

def _drop_solely_supported(changed, premise) -> list:
    """Remove the items one premise alone supports from a
    copied bundle, the cascade semantica/challenge.py
    applies on premise removal. Returns the removed item
    ids."""
    supporters = {}
    for p in changed.premises:
        for item in p.supports:
            supporters.setdefault(item, set()).add(p.id)
    removed = sorted(item for item in supporters
                     if supporters[item] == {premise.id})
    for item in removed:
        if changed.authority_graph is not None:
            changed.authority_graph.nodes = [
                n for n in changed.authority_graph.nodes
                if n.id != item]
        changed.interpretive_canons = [
            c for c in changed.interpretive_canons
            if c.id != item]
        changed.evidence_spans = [
            s for s in changed.evidence_spans
            if s.id != item]
        changed.definitions = [
            d for d in changed.definitions
            if d.term != item]
        changed.competing_interpretations = [
            r for r in changed.competing_interpretations
            if r.id != item]
    for disp in changed.dispositions:
        disp.span_ids = [s for s in disp.span_ids
                         if s not in removed]
    changed.provenance = [
        {**link,
         "spans": [s for s in link.get("spans", [])
                   if s not in removed],
         "premises": [p for p in link.get("premises", [])
                      if p != premise.id]}
        for link in changed.provenance]
    return removed


def _declared_alternative(bundle, premise):
    """The declared alternative to a premise: another
    premise that supports an authority node for the same
    provision adopting a different reading. Returns
    (premise, node, reading_name) or None."""
    if bundle.authority_graph is None:
        return None
    nodes = {n.id: n for n in bundle.authority_graph.nodes}
    own_nodes = [nodes[i] for i in premise.supports
                 if i in nodes]
    if not own_nodes:
        return None
    for other in bundle.premises:
        if other.id == premise.id:
            continue
        for item in other.supports:
            node = nodes.get(item)
            if node is None:
                continue
            for own in own_nodes:
                if node.provision == own.provision and \
                        node.reading != own.reading:
                    return other, node, node.reading
    return None


def premise_sensitivity(bundle, baseline_sig: dict) -> list:
    """Remove, weaken, strengthen and replace each premise
    of the bundle, one at a time, on copies. The original
    bundle is never mutated."""
    results = []
    for premise in bundle.premises:
        entry = {"premise": premise.id, "kind": premise.kind,
                 "operations": []}
        removed = remove_premise(bundle, premise.id)
        after = conclusion_signature(
            assess_bundle(removed["bundle"]))
        level, text = _effect(baseline_sig, after)
        entry["operations"].append({
            "operation": "remove", "applicable": True,
            "removed_items": removed["removed_items"],
            "effect_level": level, "effect": text,
            "after": _signature_summary(after)})

        idx = KIND_LADDER.index(premise.kind)
        if idx == len(KIND_LADDER) - 1:
            entry["operations"].append({
                "operation": "weaken", "applicable": False,
                "reason": "the premise already stands at "
                          "the weakest kind on the ladder, "
                          "an unresolved question",
                "effect_level": 0,
                "effect": "not applicable",
                "after": _signature_summary(baseline_sig)})
        else:
            changed = _copy(bundle)
            target = next(p for p in changed.premises
                          if p.id == premise.id)
            target.kind = KIND_LADDER[idx + 1]
            dropped = []
            if target.kind == "unresolved question":
                dropped = _drop_solely_supported(
                    changed, target)
                target.supports = []
            after = conclusion_signature(
                assess_bundle(changed))
            level, text = _effect(baseline_sig, after)
            entry["operations"].append({
                "operation": "weaken", "applicable": True,
                "new_kind": target.kind,
                "removed_items": dropped,
                "effect_level": level, "effect": text,
                "after": _signature_summary(after)})

        if idx == 0:
            entry["operations"].append({
                "operation": "strengthen",
                "applicable": False,
                "reason": "the premise already stands at "
                          "the strongest kind on the "
                          "ladder, direct source evidence",
                "effect_level": 0,
                "effect": "not applicable",
                "after": _signature_summary(baseline_sig)})
        else:
            changed = _copy(bundle)
            target = next(p for p in changed.premises
                          if p.id == premise.id)
            target.kind = KIND_LADDER[idx - 1]
            after = conclusion_signature(
                assess_bundle(changed))
            level, text = _effect(baseline_sig, after)
            entry["operations"].append({
                "operation": "strengthen",
                "applicable": True,
                "new_kind": target.kind,
                "effect_level": level, "effect": text,
                "after": _signature_summary(after)})

        alternative = _declared_alternative(bundle, premise)
        if alternative is None:
            entry["operations"].append({
                "operation": "replace", "applicable": False,
                "reason": "the bundle declares no "
                          "alternative premise for this "
                          "premise: it supports no authority "
                          "node with a rival declared "
                          "reading",
                "effect_level": 0,
                "effect": "not applicable",
                "after": _signature_summary(baseline_sig)})
        else:
            alt_premise, alt_node, alt_reading = alternative
            changed = remove_premise(
                bundle, premise.id)["bundle"]
            for reading in \
                    changed.competing_interpretations:
                if reading.name == alt_reading:
                    changed.semantic_expression = \
                        reading.expression
            after = conclusion_signature(
                assess_bundle(changed))
            level, text = _effect(baseline_sig, after)
            entry["operations"].append({
                "operation": "replace", "applicable": True,
                "alternative_premise": alt_premise.id,
                "alternative_reading": alt_reading,
                "effect_level": level, "effect": text,
                "after": _signature_summary(after)})
        results.append(entry)
    return results


def premise_ranking(premise_results: list) -> list:
    """Premises ranked by the effect of their removal,
    largest first. Ties break by premise id, ascending.
    The rule is stated here so a reader can recompute the
    ranking from the recorded effects."""
    rows = []
    for entry in premise_results:
        for op in entry["operations"]:
            if op["operation"] == "remove":
                rows.append({
                    "premise": entry["premise"],
                    "removal_effect_level": op["effect_level"],
                    "removal_effect": op["effect"]})
    rows.sort(key=lambda r: (-r["removal_effect_level"],
                             r["premise"]))
    return rows


# ---------------------------------------------------------------- canons

def _context_for(bundle):
    """The declared statutory context the repository
    carries for a bundle, or None. The context builders
    are the case modules; this lookup names them by
    bundle id because the bundle schema carries no
    context field."""
    if bundle.interpretation_id == "rizzo-1998":
        from .rizzo import rizzo_context
        return rizzo_context()
    if bundle.interpretation_id == "bell-expressvu-2002":
        from .bundle_fixtures import _load_bell_data
        return _load_bell_data().bell_context()
    return None


def canon_sensitivity(bundle) -> dict:
    """The canon sweep for one bundle: the declared canon
    set, each canon alone, and the declared set with each
    canon removed, run through semantica/canons.py over
    the declared readings. Conflicts between canons that
    select different readings are findings."""
    declared = [c.name for c in bundle.interpretive_canons]
    if not declared:
        return {"applicable": False,
                "reason": "the bundle declares no "
                          "interpretive canons",
                "declared_canons": [], "conflicts": []}
    context = _context_for(bundle)
    if context is None:
        return {"applicable": False,
                "reason": "the repository carries no "
                          "declared statutory context for "
                          "this bundle, so the canon "
                          "machinery has no trigger data",
                "declared_canons": declared, "conflicts": []}
    entry = load_readings()[context.primary.text]
    readings, domain = entry["readings"], entry["domain"]

    def sweep(names):
        result = apply_canons(context, readings, names,
                              domain, ordered=True)
        return {"canons": list(names),
                "selected": result["selected"],
                "rejected": sorted(result["rejected"])}

    alone = {}
    for name in declared:
        alone[name] = sweep([name])
    without = {}
    for name in declared:
        rest = [n for n in declared if n != name]
        without[name] = sweep(rest)
    conflicts = []
    selections = {name: r["selected"]
                  for name, r in alone.items()
                  if r["selected"] is not None}
    distinct = sorted(set(selections.values()))
    if len(distinct) > 1:
        conflicts.append({
            "kind": "canon conflict",
            "items": sorted(selections),
            "outcomes": selections,
            "consequence": "canons declared in the same "
                           "bundle select different "
                           "readings when each is applied "
                           "alone; the engine reports the "
                           "conflict and selects no winner"})
    return {"applicable": True,
            "declared_canons": declared,
            "declared_set": sweep(declared),
            "each_alone": alone,
            "each_removed": without,
            "conflicts": conflicts}


def canon_variants(bundle, canon_result: dict) -> list:
    """Variants the canon sweep supports: each reading a
    declared canon selects when applied alone, where the
    reading differs from the bundle's expression."""
    if not canon_result.get("applicable"):
        return []
    context = _context_for(bundle)
    entry = load_readings()[context.primary.text]
    readings = entry["readings"]
    baseline_json = bundle.semantic_expression.to_json()
    variants = []
    for name in canon_result["declared_canons"]:
        selected = canon_result["each_alone"][name][
            "selected"]
        if selected is None or selected not in readings:
            continue
        expr = readings[selected]
        if expr.to_json() == baseline_json:
            continue
        variants.append({
            "id": f"variant-canon-{name.lower()}",
            "dimension": "canon selection",
            "name": selected,
            "evidence_label": "evidence-supported",
            "basis": f"canon {name}, declared in this "
                     "bundle, selects this reading when "
                     "applied alone over the declared "
                     "readings",
            "expression": expr,
            "domain": bundle.domain,
        })
    return variants


# ---------------------------------------------------------------- precedents

def precedent_sensitivity(bundle, baseline_sig: dict) -> dict:
    """Removal of each authority node, replacement of the
    governing node by each declared alternative, and the
    disagreement finding where nodes adopt different
    readings."""
    graph = bundle.authority_graph
    if graph is None or not graph.nodes:
        return {"applicable": False,
                "reason": "the bundle declares no "
                          "authority graph",
                "conflicts": []}
    removals = []
    for node in graph.nodes:
        changed = _copy(bundle)
        changed.authority_graph.nodes = [
            n for n in changed.authority_graph.nodes
            if n.id != node.id]
        after = conclusion_signature(
            assess_bundle(changed))
        level, text = _effect(baseline_sig, after)
        removals.append({
            "node": node.id, "reading": node.reading,
            "effect_level": level, "effect": text,
            "after": _signature_summary(after)})
    governing_node = None
    for node in graph.nodes:
        if node.reading == \
                baseline_sig["governing_reading"]:
            governing_node = node
    replacements = []
    if governing_node is not None:
        for node in graph.nodes:
            if node.id == governing_node.id or \
                    node.reading == governing_node.reading:
                continue
            changed = _copy(bundle)
            changed.authority_graph.nodes = [
                n for n in changed.authority_graph.nodes
                if n.id != governing_node.id]
            after = conclusion_signature(
                assess_bundle(changed))
            level, text = _effect(baseline_sig, after)
            replacements.append({
                "replaced_node": governing_node.id,
                "alternative_node": node.id,
                "alternative_reading": node.reading,
                "effect_level": level, "effect": text,
                "after": _signature_summary(after)})
    conflicts = []
    readings = {n.reading for n in graph.nodes}
    if len(readings) > 1:
        provisions = {n.provision for n in graph.nodes}
        resolution = None
        for provision in sorted(provisions):
            res = resolve_authority(
                graph, provision, bundle.effective_date)
            if res["selected"] is not None:
                resolution = res["selected"]
        conflicts.append({
            "kind": "precedent disagreement",
            "items": sorted(n.id for n in graph.nodes),
            "outcomes": {n.id: n.reading
                         for n in graph.nodes},
            "resolution_at_bundle_date": resolution,
            "consequence": "precedents declared in the "
                           "same graph adopt different "
                           "readings; the graph resolves "
                           "the disagreement at the bundle "
                           "date by tier and date, and the "
                           "sensitivity results record "
                           "what each removal and "
                           "replacement does to that "
                           "resolution"})
    return {"applicable": True, "removals": removals,
            "replacements": replacements,
            "conflicts": conflicts}


# ---------------------------------------------------------------- temporal

def temporal_sensitivity(bundle) -> dict:
    """Reassessment at each declared date: the bundle
    date, authority nodes' first and last active dates,
    and dependencies' effective dates. A date where the
    conclusion triple (governing reading, supported
    scope, scope result) differs from the previous date
    is a change point."""
    dates = set()
    if bundle.effective_date:
        dates.add(bundle.effective_date)
    if bundle.authority_graph is not None:
        for node in bundle.authority_graph.nodes:
            dates.add(node.effective_from)
            if node.superseded_on:
                dates.add(node.superseded_on)
    for dep in bundle.dependencies:
        if dep.effective_date:
            dates.add(dep.effective_date)
    if not dates:
        return {"applicable": False,
                "reason": "the bundle, its authority "
                          "graph and its dependencies "
                          "declare no effective dates, "
                          "versions or amendments; no "
                          "temporal data is invented",
                "points": [], "change_points": []}
    points = []
    change_points = []
    previous = None
    for date in sorted(dates):
        changed = _copy(bundle)
        changed.effective_date = date
        sig = conclusion_signature(assess_bundle(changed))
        triple = _signature_summary(sig)
        points.append({"date": date, **triple})
        key = (triple["governing_reading"],
               triple["supported_scope"],
               triple["scope_result"])
        if previous is not None and key != previous:
            change_points.append(date)
        previous = key
    return {"applicable": True, "points": points,
            "change_points": change_points}


# ---------------------------------------------------------------- certificate

def _classification(bundle, baseline_sig, premise_results,
                    conflicts) -> str:
    flips = False
    moves = False
    for entry in premise_results:
        for op in entry["operations"]:
            if not op["applicable"]:
                continue
            after = op["after"]
            if after["governing_reading"] is not None and \
                    baseline_sig["governing_reading"] \
                    is not None and \
                    after["governing_reading"] != \
                    baseline_sig["governing_reading"]:
                flips = True
            if op["effect_level"] >= 1:
                moves = True
    unresolved_conflict = any(
        c["kind"] == "canon conflict" or
        (c["kind"] == "precedent disagreement" and
         c.get("resolution_at_bundle_date") is None)
        for c in conflicts)
    if flips or unresolved_conflict:
        return "contradicted"
    if baseline_sig["scope_result"] == "INSUFFICIENT" or \
            (baseline_sig["governing_reading"] is None and
             baseline_sig["disagreements"]):
        return "underdetermined"
    if moves:
        return "premise-sensitive"
    return "robust"


def _evidence_gaps(bundle, dep_analysis) -> list:
    gaps = []
    statuses = dep_analysis["statuses"]
    for dep in bundle.dependencies:
        if statuses[dep.id]["material"] and \
                statuses[dep.id]["effective_status"] != \
                "resolved":
            gaps.append({
                "kind": "unresolved dependency",
                "item": dep.id,
                "detail": f"the dependency on {dep.target} "
                          f"is "
                          f"{statuses[dep.id]['effective_status']}; "
                          "its target text is not established "
                          "in the bundle"})
    disp_by_clause = {d.clause_id: d
                      for d in bundle.dispositions}
    for clause in bundle.clauses:
        disp = disp_by_clause.get(clause.id)
        if disp is not None and disp.disposition in (
                "unresolved", "unsupported", "ambiguous"):
            gaps.append({
                "kind": "open clause",
                "item": clause.id,
                "detail": f"the clause carries the "
                          f"disposition "
                          f"{disp.disposition}"})
    for premise in bundle.premises:
        if premise.kind == "unresolved question":
            gaps.append({
                "kind": "unresolved premise",
                "item": premise.id,
                "detail": "the premise is declared as an "
                          "unresolved question"})
    return gaps


def analyze_bundle(bundle, declared_variants=()) -> dict:
    """The full sensitivity analysis of one bundle, as a
    sensitivity certificate. Deterministic: the same
    bundle produces the same certificate content on every
    run."""
    baseline_assessment = assess_bundle(bundle)
    baseline_sig = conclusion_signature(baseline_assessment)
    dep_analysis = analyze_dependencies(bundle)

    canons = canon_sensitivity(bundle)
    variants = generate_variants(bundle, declared_variants)
    variants = variants + canon_variants(bundle, canons)
    witnesses = witness_search(bundle, variants)
    premises = premise_sensitivity(bundle, baseline_sig)
    ranking = premise_ranking(premises)
    precedents = precedent_sensitivity(bundle, baseline_sig)
    temporal = temporal_sensitivity(bundle)

    conflicts = []
    conflicts += canons.get("conflicts", [])
    conflicts += precedents.get("conflicts", [])
    for finding in dep_analysis["findings"]:
        conflicts.append({
            "kind": finding["kind"],
            "items": finding["items"],
            "consequence": finding["consequence"]})
    classification = _classification(
        bundle, baseline_sig, premises, conflicts)

    own_name = baseline_sig["expression_reading"]
    cert = {
        "certificate_version": CERTIFICATE_VERSION,
        "interpretation_id": bundle.interpretation_id,
        "bundle_hash": bundle_hash(bundle),
        "baseline": {
            "expression": str(bundle.semantic_expression),
            "expression_reading": own_name,
            "claimed_scope": bundle.verification_scope,
            **_signature_summary(baseline_sig),
            "disagreements": baseline_sig["disagreements"],
        },
        "variants": [{
            "id": v["id"], "dimension": v["dimension"],
            "name": v["name"],
            "evidence_label": v["evidence_label"],
            "basis": v["basis"],
            "expression": str(v["expression"]),
        } for v in variants],
        "witnesses": witnesses,
        "premise_sensitivity": premises,
        "premise_ranking": ranking,
        "canon_sensitivity": canons,
        "precedent_sensitivity": precedents,
        "temporal_sensitivity": temporal,
        "conflicts": conflicts,
        "unresolved_dependencies":
            dep_analysis["whole_provision_blockers"],
        "evidence_gaps": _evidence_gaps(bundle,
                                         dep_analysis),
        "stability_classification": classification,
        "verification_scope": _SCOPE_STATEMENT,
    }
    cert["certificate_id"] = sha256_text(json.dumps(
        _jsonable(cert), sort_keys=True))
    return cert


def certificate_bytes(cert: dict) -> bytes:
    """The canonical bytes of a certificate: JSON with
    sorted keys and two-space indent, ending in a newline.
    The runner writes these bytes; the tests regenerate
    and compare."""
    return (json.dumps(_jsonable(cert), indent=2,
                       sort_keys=True) + "\n").encode("utf-8")
