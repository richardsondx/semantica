"""Evidence completeness checks and bundle assessment.

The completeness checks ask one question per item: does the
evidence in the bundle support the scope the bundle claims?
Each finding names the bundle, the item and the
consequence. A finding that blocks the claimed scope makes
the result for that scope INSUFFICIENT. The report always
states the strongest scope the evidence supports. No check
failure passes silently, and no scope is upgraded to hide
one.

assess_bundle runs the whole account: schema validation,
provenance, coverage, dependency analysis, completeness,
the authority conclusion where a graph is declared, and the
agreement check between the bundle expression and each
competing reading. The challenge interface in the CLI
reassesses a changed copy of a bundle through this same
function; the verification engine is never touched.
"""
from __future__ import annotations

from .authority import resolve as resolve_authority
from .bundle import validate_bundle
from .dependencies import analyze_dependencies, strongest_scope
from .kernel import check_equivalence
from .priority import unresolved_scope
from .provenance import coverage_report, evidence_report

# Dispositions that leave a clause unestablished at any
# scope beyond a stated local claim.
_OPEN_DISPOSITIONS = ("unresolved", "unsupported",
                      "ambiguous")


def _finding(check, item, consequence, blocks):
    return {"check": check, "item": item,
            "consequence": consequence, "blocks": blocks}


def completeness_report(bundle, dep_analysis=None,
                        coverage=None) -> dict:
    """The completeness findings for one bundle. blocks
    names the scope a finding blocks: whole-provision,
    local-condition, or any."""
    if dep_analysis is None:
        dep_analysis = analyze_dependencies(bundle)
    if coverage is None:
        coverage = coverage_report(bundle)
    findings = []
    iid = bundle.interpretation_id

    for problem in coverage["problems"]:
        findings.append(_finding(
            "missing material clause", iid,
            f"coverage: {problem}", "any"))

    statuses = dep_analysis["statuses"]
    for dep_id, s in statuses.items():
        if s["material"] and \
                s["effective_status"] != "resolved":
            findings.append(_finding(
                "unresolved external dependency", dep_id,
                f"dependency {dep_id} on {s['target']} is "
                f"{s['effective_status']}; the whole "
                "provision claim cannot rest on it",
                "whole-provision"))

    for premise in bundle.premises:
        if premise.kind in ("user-supplied assumption",
                            "explicitly declared interpretation") \
                and not premise.justification:
            findings.append(_finding(
                "unjustified assumption", premise.id,
                f"premise {premise.id} states no "
                "justification; a reviewer cannot weigh it",
                "whole-provision"))

    span_ids = {s.id for s in bundle.evidence_spans}
    for q in bundle.quantities:
        if not q.span_id or q.span_id not in span_ids:
            findings.append(_finding(
                "unsupported quantity", q.name,
                f"quantity {q.name} names no evidence span "
                "in the source; its value is unsupported",
                "whole-provision"))

    dep_by_id = {d.id: d for d in bundle.dependencies}
    for disp in bundle.dispositions:
        if disp.disposition == \
                "resolved by external dependency":
            dep = dep_by_id.get(disp.dependency_id)
            if dep is not None and dep.kind == "exception" \
                    and statuses[dep.id]["effective_status"] \
                    != "resolved":
                findings.append(_finding(
                    "omitted exception guard", disp.clause_id,
                    f"clause {disp.clause_id} rests on "
                    f"exception {dep.id}, which is "
                    "unresolved; the guard is omitted",
                    "whole-provision"))
    for dep in bundle.dependencies:
        if dep.kind == "exception" and \
                statuses[dep.id]["effective_status"] \
                != "resolved":
            findings.append(_finding(
                "omitted exception guard", dep.id,
                f"exception dependency {dep.id} on "
                f"{dep.target} is unresolved; no guard from "
                "the target text is applied",
                "whole-provision"))
    primary_text = bundle.primary_section().text
    if unresolved_scope(primary_text) and not any(
            d.kind == "exception" for d in bundle.dependencies):
        findings.append(_finding(
            "omitted exception guard", iid,
            "the primary text carries an exception or "
            "priority marker and the bundle declares no "
            "exception dependency", "whole-provision"))

    for dep in bundle.dependencies:
        if dep.effective_date and bundle.effective_date and \
                dep.effective_date > bundle.effective_date:
            findings.append(_finding(
                "incompatible effective dates", dep.id,
                f"dependency {dep.id} takes effect "
                f"{dep.effective_date}, after the bundle "
                f"date {bundle.effective_date}",
                "whole-provision"))
    if bundle.authority_graph is not None:
        for node in bundle.authority_graph.nodes:
            if node.effective_from > bundle.effective_date:
                findings.append(_finding(
                    "incompatible effective dates", node.id,
                    f"authority {node.id} takes effect "
                    f"{node.effective_from}, after the "
                    f"bundle date {bundle.effective_date}",
                    "whole-provision"))

    for dep in bundle.dependencies:
        if dep.kind == "definition" and \
                statuses[dep.id]["effective_status"] \
                != "resolved":
            findings.append(_finding(
                "unverified external definition", dep.id,
                f"the definition at {dep.target} is not "
                "carried in the bundle; the term's meaning "
                "is unverified", "whole-provision"))

    if bundle.authority_graph is not None:
        provisions = {n.provision
                      for n in bundle.authority_graph.nodes}
        for provision in sorted(provisions):
            res = resolve_authority(bundle.authority_graph,
                                    provision,
                                    bundle.effective_date)
            active = [n for n in bundle.authority_graph.nodes
                      if n.provision == provision
                      and n.active_at(bundle.effective_date)]
            readings = {n.reading for n in active}
            if res["selected"] is None and len(readings) > 1:
                findings.append(_finding(
                    "conflicting authoritative sources",
                    provision,
                    "active authorities adopt different "
                    "readings and the graph selects none at "
                    f"{bundle.effective_date}",
                    "whole-provision"))

    expr = bundle.semantic_expression
    leaves = [n for n in expr.walk() if not n.args]
    if bundle.opaque_predicates and all(
            (n.kind == "var" and n.var in
             bundle.opaque_predicates) or n.kind == "const"
            for n in leaves):
        findings.append(_finding(
            "entirely opaque interpretation", iid,
            "every leaf of the expression is a declared "
            "opaque predicate; the interpretation states no "
            "checkable content", "any"))

    return {"interpretation_id": iid, "findings": findings}


def _conclusion(bundle) -> dict:
    """What the bundle's own machinery concludes: whether
    the declared readings agree, and which reading the
    declared authority graph governs at the bundle date."""
    readings = {r.name: r.expression
                for r in bundle.competing_interpretations}
    expr = bundle.semantic_expression
    own_name = None
    for name, candidate in readings.items():
        if candidate.to_json() == expr.to_json():
            own_name = name
    disagreements = []
    for name, candidate in readings.items():
        if candidate.to_json() == expr.to_json():
            continue
        result = check_equivalence(expr, candidate,
                                   bundle.domain, [])
        if result.state != "VERIFIED":
            disagreements.append(
                {"reading": name, "state": result.state,
                 "counterexample": result.counterexample})
    governing = None
    governing_node = None
    if bundle.authority_graph is not None:
        provisions = {n.provision
                      for n in bundle.authority_graph.nodes}
        for provision in sorted(provisions):
            res = resolve_authority(bundle.authority_graph,
                                    provision,
                                    bundle.effective_date)
            if res["selected"] is not None:
                governing = res["selected"]
                governing_node = res["selected_node"]
    return {
        "expression_reading": own_name,
        "governing_reading": governing,
        "governing_node": governing_node,
        "expression_matches_governing":
            (own_name == governing)
            if governing is not None and own_name is not None
            else None,
        "disagreements": disagreements,
        "readings_agree": not disagreements,
    }


def assess_bundle(bundle) -> dict:
    """The full account of one bundle. Deterministic: the
    same bundle always produces the same assessment."""
    validation = validate_bundle(bundle)
    evidence = evidence_report(bundle)
    dep_analysis = analyze_dependencies(bundle)
    completeness = completeness_report(
        bundle, dep_analysis, evidence["coverage"])
    supported = strongest_scope(
        bundle, dep_analysis, evidence["coverage"]["complete"])
    for f in completeness["findings"]:
        if f["blocks"] == "any":
            supported = "insufficient"
    claimed = bundle.verification_scope
    scope_result = "SUPPORTED"
    if claimed == "whole-provision" and \
            supported != "whole-provision":
        scope_result = "INSUFFICIENT"
    if claimed == "local-condition" and \
            supported == "insufficient":
        scope_result = "INSUFFICIENT"
    depends_on_premises = sorted(
        {pid for link in bundle.provenance
         for pid in link.get("premises", [])}
        | {p.id for p in bundle.premises if p.supports})
    return {
        "interpretation_id": bundle.interpretation_id,
        "validation_problems": validation,
        "evidence": evidence,
        "dependencies": dep_analysis,
        "completeness": completeness,
        "conclusion": _conclusion(bundle),
        "claimed_scope": claimed,
        "supported_scope": supported,
        "scope_result": scope_result,
        "depends_on": {
            "premises": depends_on_premises,
            "unresolved_dependencies":
                dep_analysis["whole_provision_blockers"],
        },
    }
