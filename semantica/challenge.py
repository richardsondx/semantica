"""Challenging an interpretation bundle.

A challenge never touches the verification engine and never
mutates the bundle under challenge. Each operation builds a
changed copy, reassesses the copy through
semantica.completeness.assess_bundle, and reports the
result before and after, with the premises and dependencies
each result rests on.

remove_premise drops one declared premise. The items the
premise alone supports leave with it: authority nodes,
canons, evidence spans, definitions, competing readings.
An item another premise also supports stays. Dependencies
are facts about the source text; no premise supports one,
so no challenge removes one.

replace_reading promotes a declared competing reading to
the bundle's expression, or adopts the expression of
another bundle over the same source. The original bundle
is untouched either way.

compare_bundles places two bundles side by side: what each
one commits to, where they agree, and where they disagree.
"""
from __future__ import annotations

import copy

from .bundle import InterpretationBundle
from .completeness import assess_bundle


def _copy(bundle) -> InterpretationBundle:
    return InterpretationBundle.from_json(
        copy.deepcopy(bundle.to_json()))


def _supported_items(bundle) -> dict:
    """item id -> set of premise ids that support it."""
    out = {}
    for premise in bundle.premises:
        for item in premise.supports:
            out.setdefault(item, set()).add(premise.id)
    return out


def remove_premise(bundle, premise_id: str) -> dict:
    """Reassess the bundle without one premise. Returns the
    before and after assessments and what left with the
    premise. Raises KeyError for an unknown premise id."""
    ids = {p.id for p in bundle.premises}
    if premise_id not in ids:
        raise KeyError(f"unknown premise: {premise_id}")
    before = assess_bundle(bundle)
    changed = _copy(bundle)
    supporters = _supported_items(changed)
    removed_items = sorted(
        item for item in supporters
        if supporters[item] == {premise_id})
    changed.premises = [p for p in changed.premises
                        if p.id != premise_id]
    for item in removed_items:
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
                         if s not in removed_items]
    changed.provenance = [
        {**link,
         "spans": [s for s in link.get("spans", [])
                   if s not in removed_items],
         "premises": [p for p in link.get("premises", [])
                      if p != premise_id]}
        for link in changed.provenance]
    changed.review_status = (
        f"challenged: premise {premise_id} removed")
    after = assess_bundle(changed)
    return {"operation": "remove-premise",
            "premise": premise_id,
            "removed_items": removed_items,
            "before": before, "after": after,
            "bundle": changed}


def replace_reading(bundle, other) -> dict:
    """Reassess the bundle under a competing reading. other
    is a bundle: when its interpretation_id names a
    competing reading of this bundle, that reading is
    promoted; when it covers the same source, its
    expression is adopted. Raises ValueError when neither
    holds."""
    before = assess_bundle(bundle)
    changed = _copy(bundle)
    promoted = None
    for reading in changed.competing_interpretations:
        if other.interpretation_id == reading.id:
            promoted = reading
    if promoted is not None:
        changed.semantic_expression = promoted.expression
        label = promoted.name
    elif other.source_hash() == bundle.source_hash():
        changed.semantic_expression = other.semantic_expression
        label = other.interpretation_id
    else:
        raise ValueError(
            "the replacement is neither a declared "
            "competing reading of this bundle nor a bundle "
            "over the same source")
    changed.review_status = (
        f"challenged: reading replaced by {label}")
    after = assess_bundle(changed)
    return {"operation": "replace-reading",
            "reading": label,
            "before": before, "after": after,
            "bundle": changed}


def compare_bundles(a, b) -> dict:
    """Side-by-side commitments, agreements and
    disagreements of two bundles."""
    def commitments(bundle):
        assessment = assess_bundle(bundle)
        return {
            "interpretation_id": bundle.interpretation_id,
            "source_hash": bundle.source_hash(),
            "expression": str(bundle.semantic_expression),
            "claimed_scope": bundle.verification_scope,
            "supported_scope": assessment["supported_scope"],
            "governing_reading":
                assessment["conclusion"]["governing_reading"],
            "premises": {p.id: p.statement
                         for p in bundle.premises},
            "unresolved_dependencies":
                assessment["depends_on"]
                ["unresolved_dependencies"],
        }
    ca, cb = commitments(a), commitments(b)
    agreements = []
    disagreements = []
    if ca["source_hash"] == cb["source_hash"]:
        agreements.append("same source sections")
    else:
        disagreements.append("different source sections")
    if ca["expression"] == cb["expression"]:
        agreements.append("same semantic expression")
    else:
        disagreements.append(
            f"expressions differ: {ca['expression']} vs "
            f"{cb['expression']}")
    shared = set(ca["premises"]) & set(cb["premises"])
    for pid in sorted(shared):
        if ca["premises"][pid] == cb["premises"][pid]:
            agreements.append(f"premise {pid} shared")
        else:
            disagreements.append(
                f"premise {pid} stated differently")
    for pid in sorted(set(ca["premises"]) - set(cb["premises"])):
        disagreements.append(f"premise {pid} only in "
                             f"{a.interpretation_id}")
    for pid in sorted(set(cb["premises"]) - set(ca["premises"])):
        disagreements.append(f"premise {pid} only in "
                             f"{b.interpretation_id}")
    if ca["governing_reading"] == cb["governing_reading"]:
        if ca["governing_reading"] is not None:
            agreements.append(
                f"governing reading "
                f"{ca['governing_reading']} in both")
    else:
        disagreements.append(
            f"governing readings differ: "
            f"{ca['governing_reading']} vs "
            f"{cb['governing_reading']}")
    if ca["supported_scope"] == cb["supported_scope"]:
        agreements.append(
            f"supported scope {ca['supported_scope']} in "
            "both")
    else:
        disagreements.append(
            f"supported scopes differ: "
            f"{ca['supported_scope']} vs "
            f"{cb['supported_scope']}")
    return {"a": ca, "b": cb, "agreements": agreements,
            "disagreements": disagreements}
