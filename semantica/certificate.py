"""Proof-carrying semantic certificates.

A certificate is a self-contained JSON document. Anyone can verify it
offline, with no LLM and no network: verification re-derives everything
from the source text itself. It re-runs the grounding rules and rejects
the certificate if the stated reference interpretation, domain, rules or
evidence spans do not follow from the source; it re-parses the candidate
source and rejects the certificate if the stated candidate does not
follow from it; and it re-runs the kernel and rejects the certificate if
the stated result, counterexample, world counts or certification level
do not follow from those inputs.

`created_by` is recorded for provenance only and is excluded from the
integrity hash and ignored by verification (kernel independence,
Theorem 5): replacing the author cannot change the verdict.
"""
from __future__ import annotations

import hashlib
import json

from .grounding import RULES, Interpretation, UnsupportedSource, interpret_source
from .kernel import KernelResult, check_ambiguity, check_equivalence, sha256_text
from .parser import parse_model_text
from .sir import Domain, Expr

CERT_VERSION = "semantica-cert/1"
SCOPE = ("Declared reference interpretation only. This certificate "
         "establishes equivalence between the candidate formalization and "
         "the reference interpretation under the declared grounding rules, "
         "domain and assumptions. It does not establish absolute "
         "legislative intent.")


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _core(cert: dict) -> dict:
    return {k: v for k, v in cert.items()
            if k not in ("certificate_id", "created_by", "created_at")}


def certificate_id(cert: dict) -> str:
    return hashlib.sha256(_canonical(_core(cert)).encode("utf-8")).hexdigest()


def _decide(source_text, reference, candidate, domain, assumptions, spans,
            extras) -> KernelResult:
    """The one decision procedure, shared by issuance and verification."""
    result = check_equivalence(reference, candidate, domain,
                               assumptions=assumptions,
                               source_text=source_text, spans=spans)
    if extras and result.state in ("VERIFIED", "REFUTED"):
        amb = check_ambiguity([reference, *extras], domain, assumptions)
        if amb is not None:
            # Ambiguity about the source meaning outranks a verdict about
            # one candidate: the honest state is AMBIGUOUS (or UNSUPPORTED
            # when a competing interpretation uses undeclared variables).
            if amb.state == "UNSUPPORTED":
                return KernelResult("UNSUPPORTED", amb.reasons)
            return KernelResult(amb.state, amb.reasons, amb.counterexample,
                                worlds_checked=result.worlds_checked,
                                admissible_worlds=result.admissible_worlds)
    return result


_FLIP_OP = {">": "<=", ">=": "<", "<": ">=", "<=": ">",
            "==": "!=", "!=": "=="}


def _normalize(expr: Expr) -> Expr:
    """Canonical form under pure rewriting: negations pushed inward
    (comparator flips, De Morgan, double negation), nested and/or
    flattened, arguments sorted and deduplicated, constants folded.

    Two expressions with the same normal form are the same reading in
    different notation. They are one interpretation, not two, and the
    second adds no robustness evidence toward Level 5.
    """
    if expr.kind == "not":
        inner = expr.args[0]
        if inner.kind == "compare":
            return Expr.compare(inner.var, _FLIP_OP[inner.op], inner.value)
        if inner.kind == "const":
            return Expr.const(not inner.value)
        if inner.kind == "not":
            return _normalize(inner.args[0])
        if inner.kind == "and":
            return _normalize(Expr.or_(*[Expr.not_(a) for a in inner.args]))
        if inner.kind == "or":
            return _normalize(Expr.and_(*[Expr.not_(a) for a in inner.args]))
        return Expr.not_(_normalize(inner))
    if expr.kind in ("and", "or"):
        flat = []
        for a in expr.args:
            na = _normalize(a)
            if na.kind == expr.kind:
                flat.extend(na.args)
            elif na.kind == "const":
                if expr.kind == "and" and not na.value:
                    return Expr.const(False)
                if expr.kind == "or" and na.value:
                    return Expr.const(True)
                # identity element: drop it
            else:
                flat.append(na)
        uniq = {_canonical(a.to_json()): a for a in flat}
        args = [uniq[k] for k in sorted(uniq)]
        if not args:
            return Expr.const(expr.kind == "and")
        if len(args) == 1:
            return args[0]
        return Expr(expr.kind, args=tuple(args))
    return expr


def _distinct_extras(reference: Expr, extras) -> list:
    """Competing interpretations that are not rewrites of the reference.

    A duplicate, or a pure syntactic rewrite such as ¬(age < 18) for
    age ≥ 18, adds no robustness evidence, so it does not count toward
    Level 5. A genuinely different formula that agrees with the
    reference over the domain does count.
    """
    ref = _canonical(_normalize(reference).to_json())
    seen, out = set(), []
    for e in extras:
        key = _canonical(_normalize(e).to_json())
        if key != ref and key not in seen:
            seen.add(key)
            out.append(e)
    return out


def _level(state: str, extras, reference: Expr | None = None) -> int:
    """Certification hierarchy (README): 0 interpreted, 1 source grounded,
    2 structurally verified, 3 adversarially tested, 4 formally equivalent,
    5 robust across admissible interpretations.

    The v0 kernel issues only 0, 2, 4 and 5. Level 1 describes a grounded
    proposal that has not passed structural checks; level 3 is a process
    property (independent challenge) and is recorded by the challenge
    workflow, not asserted by the kernel. A failed or blocked check is
    level 0: nothing has been established.
    """
    if state == "VERIFIED":
        robust = _distinct_extras(reference, extras) if reference is not None else extras
        return 5 if robust else 4
    if state in ("REFUTED", "AMBIGUOUS"):
        return 2
    return 0


def build_certificate(source_text: str, interpretation: Interpretation,
                      candidate: Expr, candidate_source: str,
                      assumptions: list | None = None,
                      extra_interpretations: list | None = None,
                      extra_interpretation_sources: list | None = None,
                      created_by: str | None = None) -> dict:
    assumptions = assumptions or []
    extras = extra_interpretations or []
    extra_sources = extra_interpretation_sources or []
    result = _decide(source_text, interpretation.expr, candidate,
                     interpretation.domain, assumptions,
                     interpretation.spans, extras)
    cert = {
        "version": CERT_VERSION,
        "scope": SCOPE,
        "certification_level": _level(result.state, extras, interpretation.expr),
        "source": {"text": source_text, "sha256": sha256_text(source_text)},
        "reference": interpretation.expr.to_json(),
        "candidate": candidate.to_json(),
        "candidate_source": candidate_source,
        "domain": interpretation.domain.to_json(),
        "assumptions": [a.to_json() for a in assumptions],
        "extra_interpretations": [e.to_json() for e in extras],
        "extra_interpretation_sources": extra_sources,
        "grounding_rules": [
            {"id": r, "description": RULES[r].description,
             "trusted_premise": RULES[r].trusted_premise}
            for r in interpretation.rules_used],
        "evidence_spans": interpretation.spans,
        "interpretation_notes": interpretation.notes,
        "method": "exhaustive enumeration over the declared finite domain",
        "result": {"state": result.state, "reasons": result.reasons,
                   "counterexample": result.counterexample,
                   "worlds_checked": result.worlds_checked,
                   "admissible_worlds": result.admissible_worlds},
    }
    if created_by:
        cert["created_by"] = created_by
    cert["certificate_id"] = certificate_id(cert)
    return cert


def _parse_candidate_source(text: str) -> Expr:
    stripped = text.strip()
    if stripped.startswith("{"):
        return Expr.from_json(json.loads(stripped))
    return parse_model_text(text)


def _in_domain(world: dict, domain: Domain) -> bool:
    if set(world.keys()) != set(domain.variables.keys()):
        return False
    return all(world[name] in spec["values"]
               for name, spec in domain.variables.items())


def verify_certificate(cert: dict, source_text: str | None = None) -> tuple:
    """Independently verify a certificate. Returns (ok, problems).

    Recomputes everything from the source text and the candidate source.
    Does not trust the stated reference, the stated result, the stated
    hash, or the author. Malformed certificates return problems, never
    raise.
    """
    problems: list = []
    try:
        if cert.get("version") != CERT_VERSION:
            return False, [f"unknown certificate version: {cert.get('version')!r}"]
        if cert.get("certificate_id") != certificate_id(cert):
            problems.append("certificate_id does not match certificate contents "
                            "(contents were altered after issuance)")
        src = cert["source"]
        text = source_text if source_text is not None else src["text"]
        if sha256_text(text) != src["sha256"]:
            problems.append("source hash mismatch: the source text supplied does "
                            "not match the source this certificate was issued for")
        if source_text is not None and src.get("text") != source_text:
            problems.append("certificate carries a different source text than supplied")

        reference = Expr.from_json(cert["reference"])
        candidate = Expr.from_json(cert["candidate"])
        domain = Domain.from_json(cert["domain"])
        assumptions = [Expr.from_json(a) for a in cert.get("assumptions", [])]
        extras = [Expr.from_json(e) for e in cert.get("extra_interpretations", [])]
        spans = cert.get("evidence_spans")

        # Re-grounding: the reference must follow from the source under
        # the declared grounding rules, not from the author's say-so.
        try:
            grounded = interpret_source(text)
            if grounded.expr.to_json() != cert["reference"]:
                problems.append("stated reference interpretation does not "
                                "follow from the source under the declared "
                                "grounding rules")
            if grounded.domain.to_json() != cert["domain"]:
                problems.append("stated domain does not follow from the source "
                                "under the declared grounding rules")
            if [g["id"] for g in cert["grounding_rules"]] != grounded.rules_used:
                problems.append("stated grounding rules do not match the rules "
                                "that ground this source")
            if grounded.spans != spans:
                problems.append("stated evidence spans do not match the spans "
                                "produced by grounding this source")
            if grounded.notes != cert.get("interpretation_notes", []):
                problems.append("stated interpretation notes do not match "
                                "the notes produced by grounding this source")
        except UnsupportedSource as e:
            problems.append(f"source cannot be grounded by the declared rules: {e}")

        # Pinned descriptive claims: the scope, method and grounding-rule
        # texts are part of what a reader trusts, so they are verified
        # against the code's own constants, not taken from the certificate.
        if cert.get("scope") != SCOPE:
            problems.append("stated scope does not match the certificate "
                            "protocol's scope text")
        if cert.get("method") != "exhaustive enumeration over the declared finite domain":
            problems.append("stated method does not match the kernel's method")
        for g in cert.get("grounding_rules", []):
            rule = RULES.get(g.get("id"))
            if rule is None or g.get("description") != rule.description or \
                    g.get("trusted_premise") != rule.trusted_premise:
                problems.append(f"grounding rule {g.get('id')!r} text does not "
                                "match the declared rule")
        if cert["result"]["state"] not in ("REFUTED", "AMBIGUOUS") and \
                cert["result"].get("counterexample") is not None:
            problems.append("certificate in state "
                            f"{cert['result']['state']} carries a counterexample")

        # Re-parsing: the candidate must follow from its stated source.
        try:
            reparsed = _parse_candidate_source(cert["candidate_source"])
            if reparsed.to_json() != cert["candidate"]:
                problems.append("stated candidate does not follow from the "
                                "stated candidate source")
        except Exception as e:
            problems.append(f"candidate source cannot be parsed: {e}")

        # Competing interpretations must also carry re-parseable sources.
        extra_sources = cert.get("extra_interpretation_sources", [])
        if extras and len(extra_sources) != len(extras):
            problems.append("competing interpretations carry no source text "
                            "to re-parse; robustness claims require one "
                            "source per competing interpretation")
        for i, (e, es) in enumerate(zip(extras, extra_sources)):
            try:
                if _parse_candidate_source(es).to_json() != e.to_json():
                    problems.append(f"competing interpretation {i} does not "
                                    "follow from its stated source")
            except Exception as ex:
                problems.append(f"competing interpretation {i} source cannot "
                                f"be parsed: {ex}")

        # Re-running the kernel: the stated result must follow.
        result = _decide(text, reference, candidate, domain, assumptions,
                         spans, extras)
        stated = cert["result"]["state"]
        if result.state != stated:
            problems.append(
                f"stated result {stated} does not follow: re-running the kernel "
                f"gives {result.state}")
        if cert["result"].get("worlds_checked") != result.worlds_checked or \
                cert["result"].get("admissible_worlds") != result.admissible_worlds:
            problems.append("stated world counts do not match a re-run of the kernel")
        if cert.get("certification_level") != _level(result.state, extras, reference):
            problems.append("stated certification level does not follow from "
                            "the verified result")
        if stated in ("REFUTED", "AMBIGUOUS"):
            ce = cert["result"].get("counterexample")
            if ce is None:
                problems.append(f"{stated} certificate carries no counterexample/witness")
            else:
                if not _in_domain(ce, domain):
                    problems.append("stated counterexample lies outside the "
                                    "declared domain")
                elif not all(a.evaluate(ce) for a in assumptions):
                    problems.append("stated counterexample does not satisfy "
                                    "the declared assumptions (inadmissible)")
                elif stated == "REFUTED" and \
                        reference.evaluate(ce) == candidate.evaluate(ce):
                    problems.append("stated counterexample does not actually "
                                    "distinguish reference from candidate")
                elif ce != result.counterexample:
                    problems.append("stated counterexample is not the "
                                    "counterexample the kernel produces")
    except Exception as e:  # malformed certificate: report, never crash
        problems.append(f"malformed certificate: {e}")
    return (len(problems) == 0), problems


def dumps(cert: dict) -> str:
    return json.dumps(cert, indent=2, ensure_ascii=False) + "\n"
