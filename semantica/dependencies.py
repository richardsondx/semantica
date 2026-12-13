"""The versioned dependency graph of an interpretation.

A bundle declares its dependencies as data: the provision
the interpretation covers, the target each dependency points
at, the kind of target, the reference form the source uses,
and the version and effective date the author pins. This
module builds the graph from that data and computes the
effective status of every dependency:

- resolved: the bundle carries the target text verbatim.
  A target text carries its target only under the standard
  in target_text_defect below: real content, and, where the
  bundle itself carries the target section, equality with
  that section's text.
- unresolved: the target is named but its text is not
  carried, so nothing about it is established. A dependency
  declared resolved whose target text fails the standard
  computes as unresolved here.
- circular: the dependency sits on a cycle. A cycle is a
  finding. The engine reports it and never picks a winner.
- conflicting: two priority claims govern each other. A
  conflict is a finding. The engine reports it and never
  picks a winner.

Priority forms derive a governs relation. "subject to"
makes the target govern the carrying provision.
"notwithstanding" and "despite" make the carrying provision
govern the target. When the governs relation runs in both
directions between one pair, the pair is in conflict.

Scope discipline: a material dependency that is not
resolved blocks the whole-provision scope. The strongest
scope the evidence supports is computed here and stated in
every report. A local result never prints as a whole
provision result.
"""
from __future__ import annotations

PRIORITY_FORMS = ("subject to", "notwithstanding", "despite")

# The target text standard. A dependency counts as resolved
# only when its target text carries the target. Carrying
# means all of these:
#
# - the text holds real content: at least MIN_TARGET_WORDS
#   words and at least MIN_TARGET_CHARS non-whitespace
#   characters, so a space, a newline, or a single character
#   never carries a target;
# - the text is not a placeholder: a stripped text on
#   PLACEHOLDER_TARGET_TEXTS names no target;
# - where the bundle carries a section whose id is the
#   dependency's target, the text equals that section's text
#   exactly, the same verbatim check the validator applies
#   to clause and span texts against their sections.
MIN_TARGET_WORDS = 2
MIN_TARGET_CHARS = 8
PLACEHOLDER_TARGET_TEXTS = frozenset({
    "tbd", "todo", "to do", "n/a", "na", "none", "nil",
    "placeholder", "xxx", "see above", "see text",
    "as above", "see below",
})


def target_text_defect(bundle, dep):
    """Why dep's target text fails to carry its target,
    stated in one clause, or None when the text carries it
    under the standard above."""
    text = dep.target_text or ""
    stripped = text.strip()
    if not stripped:
        return "carries no target text"
    if stripped.casefold().strip(".") in \
            PLACEHOLDER_TARGET_TEXTS:
        return "carries a placeholder in place of the " \
               "target text"
    words = stripped.split()
    non_space = sum(1 for ch in text if not ch.isspace())
    if len(words) < MIN_TARGET_WORDS or \
            non_space < MIN_TARGET_CHARS:
        return "carries target text too slight to be the " \
               "target: a resolved dependency must carry " \
               f"at least {MIN_TARGET_WORDS} words and " \
               f"{MIN_TARGET_CHARS} non-whitespace characters"
    for section in getattr(bundle, "sections", []):
        if section.id == dep.target:
            if text != section.text:
                return "carries target text that differs " \
                       "from the text of the target section " \
                       "the bundle itself carries"
            break
    return None


def _governs_pairs(bundle) -> list:
    """(governor, governed, dependency id) triples derived
    from the priority reference forms."""
    pairs = []
    for dep in bundle.dependencies:
        if dep.reference_form == "subject to":
            pairs.append((dep.target, dep.from_id, dep.id))
        elif dep.reference_form in ("notwithstanding",
                                    "despite"):
            pairs.append((dep.from_id, dep.target, dep.id))
    return pairs


def _cycles(edges) -> list:
    """Cycles in a directed graph given as (from, to) edges.
    Each cycle is returned once, as a list of nodes in cycle
    order, rotated to start at its smallest node id."""
    graph = {}
    for a, b in edges:
        graph.setdefault(a, []).append(b)
    found = []
    seen = set()

    def visit(node, stack):
        for nxt in graph.get(node, []):
            if nxt in stack:
                cycle = stack[stack.index(nxt):]
                key = frozenset(cycle)
                if key not in seen:
                    seen.add(key)
                    first = min(range(len(cycle)),
                                key=lambda i: cycle[i])
                    found.append(cycle[first:]
                                 + cycle[:first])
            elif nxt not in visited:
                stack.append(nxt)
                visit(nxt, stack)
                stack.pop()
        visited.add(node)

    visited = set()
    for node in sorted(graph):
        if node not in visited:
            visit(node, [node])
    return found


def dependency_graph(bundle) -> dict:
    """The dependency graph of one bundle, as data: nodes,
    edges with their reference forms, and the governs pairs
    the priority forms derive."""
    nodes = {bundle.interpretation_id}
    edges = []
    for dep in bundle.dependencies:
        nodes.add(dep.from_id)
        nodes.add(dep.target)
        edges.append({"id": dep.id, "from": dep.from_id,
                      "to": dep.target, "kind": dep.kind,
                      "reference_form": dep.reference_form,
                      "version": dep.version,
                      "effective_date": dep.effective_date})
    return {"interpretation_id": bundle.interpretation_id,
            "nodes": sorted(nodes),
            "edges": edges,
            "governs": [{"governor": g, "governed": d,
                         "via": dep_id}
                        for g, d, dep_id in
                        _governs_pairs(bundle)]}


def analyze_dependencies(bundle) -> dict:
    """Effective statuses and findings for one bundle's
    dependencies. Findings name the items involved; nothing
    is resolved silently."""
    edges = [(d.from_id, d.target) for d in bundle.dependencies]
    cycles = _cycles(edges)
    in_cycle = set()
    for cycle in cycles:
        in_cycle.update(cycle)
    governs = _governs_pairs(bundle)
    findings = []
    for cycle in cycles:
        findings.append({
            "kind": "circular dependency",
            "items": cycle,
            "consequence": "the dependency chain returns to "
                           "itself; no member of the cycle is "
                           "established by the chain"})
    conflicted = set()
    directions = {}
    for governor, governed, dep_id in governs:
        directions.setdefault((governor, governed),
                              []).append(dep_id)
    for (governor, governed), ids in sorted(directions.items()):
        if (governed, governor) in directions:
            pair = tuple(sorted((governor, governed)))
            if pair not in conflicted:
                conflicted.add(pair)
                findings.append({
                    "kind": "conflicting priority",
                    "items": list(pair),
                    "consequence": "each side claims to "
                                   "govern the other; the "
                                   "graph reports the conflict "
                                   "and selects no winner"})
    statuses = {}
    for dep in bundle.dependencies:
        if dep.from_id in in_cycle and dep.target in in_cycle:
            status = "circular"
        elif tuple(sorted((dep.from_id, dep.target))) \
                in conflicted:
            status = "conflicting"
        elif dep.status == "resolved" and \
                target_text_defect(bundle, dep) is None:
            status = "resolved"
        else:
            status = "unresolved"
        statuses[dep.id] = {
            "target": dep.target, "kind": dep.kind,
            "reference_form": dep.reference_form,
            "declared_status": dep.status,
            "effective_status": status,
            "material": dep.material}
    blockers = [dep_id for dep_id, s in statuses.items()
                if s["material"]
                and s["effective_status"] != "resolved"]
    return {"interpretation_id": bundle.interpretation_id,
            "graph": dependency_graph(bundle),
            "statuses": statuses,
            "cycles": cycles,
            "findings": findings,
            "whole_provision_blockers": blockers}


def strongest_scope(bundle, dep_analysis,
                    coverage_complete: bool) -> str:
    """The strongest scope the evidence supports. A missing
    clause disposition caps the bundle at insufficient: a
    clause that vanished cannot be cleared at any scope. A
    material unresolved dependency caps the bundle at
    local-condition. Only a bundle with full coverage and
    every material dependency resolved supports its whole
    provision claim."""
    if not coverage_complete:
        return "insufficient"
    if dep_analysis["whole_provision_blockers"]:
        return "local-condition"
    return "whole-provision"
