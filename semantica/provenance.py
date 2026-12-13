"""Semantic provenance: which words support which claim.

The provenance graph connects every node of a bundle's
semantic expression to the evidence spans, grounding rules
and premises that support it. A node path names a
subexpression: the root is "expr", and "expr/2/0" is the
first child of the third child of the root. A leaf is a node
with no children: a variable, a constant, a plain
comparison, a number, a label. Every leaf must carry at
least one origin, a span, a rule or a premise. A leaf with
no origin is a claim with no stated support, and the graph
builder reports it.

The coverage check accounts for the source side. Every
material clause a bundle declares carries exactly one
disposition. A clause with no disposition fails the check:
no condition disappears silently. Two dispositions for one
clause fail the check. Two grounded clauses whose spans
overlap in one section are reported as overlapping
coverage, because one piece of text cannot ground two
clauses without the bundle saying which words do what.
"""
from __future__ import annotations

from .bundle import DISPOSITIONS


def expression_nodes(expr, path: str = "expr") -> dict:
    """path -> subexpression, for every node of the tree."""
    out = {path: expr}
    for i, child in enumerate(expr.args):
        out.update(expression_nodes(child, f"{path}/{i}"))
    return out


def leaf_paths(expr, path: str = "expr") -> list:
    """Paths of the leaf nodes: nodes with no children."""
    if not expr.args:
        return [path]
    out = []
    for i, child in enumerate(expr.args):
        out.extend(leaf_paths(child, f"{path}/{i}"))
    return out


def build_provenance_graph(bundle) -> dict:
    """The provenance graph of one bundle, as data: the
    expression nodes, the origin items, the links between
    them, and the problems found while building it."""
    nodes = expression_nodes(bundle.semantic_expression)
    span_ids = {s.id for s in bundle.evidence_spans}
    premise_ids = {p.id for p in bundle.premises}
    problems = []
    links = []
    linked_leaves = set()
    for link in bundle.provenance:
        node = link.get("node", "")
        if node not in nodes:
            problems.append(
                f"provenance link names unknown expression "
                f"node {node!r}")
            continue
        for sid in link.get("spans", []):
            if sid not in span_ids:
                problems.append(
                    f"provenance link for {node} names "
                    f"unknown span {sid}")
        for pid in link.get("premises", []):
            if pid not in premise_ids:
                problems.append(
                    f"provenance link for {node} names "
                    f"unknown premise {pid}")
        origins = (list(link.get("spans", []))
                   + list(link.get("rules", []))
                   + list(link.get("premises", [])))
        if not origins:
            problems.append(
                f"provenance link for {node} carries no "
                "origin")
        links.append({"node": node,
                      "expression": str(nodes[node]),
                      "spans": list(link.get("spans", [])),
                      "rules": list(link.get("rules", [])),
                      "premises": list(link.get("premises", []))})
        if node in leaf_paths(bundle.semantic_expression):
            linked_leaves.add(node)
    for path in leaf_paths(bundle.semantic_expression):
        if path not in linked_leaves:
            problems.append(
                f"expression leaf {path} "
                f"({nodes[path]}) has no provenance origin")
    return {
        "interpretation_id": bundle.interpretation_id,
        "nodes": {path: {"kind": node.kind,
                         "expression": str(node)}
                  for path, node in nodes.items()},
        "links": links,
        "problems": problems,
    }


def coverage_report(bundle) -> dict:
    """Clause coverage for one bundle. complete is True only
    when every declared clause carries exactly one
    disposition, every disposition names a real clause, and
    no two grounded clauses overlap in a section."""
    problems = []
    by_clause = {}
    for disp in bundle.dispositions:
        by_clause.setdefault(disp.clause_id, []).append(disp)
    clauses = []
    for clause in bundle.clauses:
        disps = by_clause.get(clause.id, [])
        if not disps:
            problems.append(
                f"clause {clause.id} carries no disposition; "
                "a source condition would disappear silently")
            clauses.append({"clause_id": clause.id,
                            "section_id": clause.section_id,
                            "text": clause.text,
                            "disposition": None})
            continue
        if len(disps) > 1:
            problems.append(
                f"clause {clause.id} carries "
                f"{len(disps)} dispositions")
        disp = disps[0]
        if disp.disposition not in DISPOSITIONS:
            problems.append(
                f"clause {clause.id} carries unknown "
                f"disposition {disp.disposition!r}")
        if disp.disposition == "grounded" and \
                not disp.span_ids:
            problems.append(
                f"clause {clause.id} is grounded but names "
                "no evidence span")
        if disp.disposition == \
                "resolved by external dependency" and \
                not disp.dependency_id:
            problems.append(
                f"clause {clause.id} is resolved by an "
                "external dependency but names none")
        if disp.disposition == \
                "explicitly excluded with justification" and \
                not disp.detail:
            problems.append(
                f"clause {clause.id} is excluded but carries "
                "no justification")
        clauses.append({"clause_id": clause.id,
                        "section_id": clause.section_id,
                        "text": clause.text,
                        "disposition": disp.disposition,
                        "detail": disp.detail,
                        "span_ids": list(disp.span_ids),
                        "dependency_id": disp.dependency_id})
    for disp in bundle.dispositions:
        if disp.clause_id not in {c.id for c in bundle.clauses}:
            problems.append(
                f"disposition names unknown clause "
                f"{disp.clause_id}")
    grounded = [c for c in bundle.clauses
                if by_clause.get(c.id) and
                by_clause[c.id][0].disposition == "grounded"]
    for i, a in enumerate(grounded):
        for b in grounded[i + 1:]:
            if a.section_id == b.section_id and \
                    a.start < b.end and b.start < a.end:
                problems.append(
                    f"grounded clauses {a.id} and {b.id} "
                    f"overlap in section {a.section_id}; the "
                    "same words ground two clauses")
    return {"interpretation_id": bundle.interpretation_id,
            "clauses": clauses,
            "problems": problems,
            "complete": not problems}


def evidence_report(bundle) -> dict:
    """Provenance and coverage together: the full evidence
    account of one bundle."""
    graph = build_provenance_graph(bundle)
    coverage = coverage_report(bundle)
    return {"interpretation_id": bundle.interpretation_id,
            "provenance": graph,
            "coverage": coverage,
            "problems": graph["problems"]
            + coverage["problems"]}
