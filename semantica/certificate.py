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


def _encode_world(world):
    """Counterexample worlds may hold exact rational values;
    JSON cannot. A Fraction rides as {"num": n, "den": d} and
    _decode_world restores it, so a certificate round trip
    keeps the exact value."""
    if world is None:
        return None
    from fractions import Fraction
    out = {}
    for k, v in world.items():
        if isinstance(v, Fraction):
            out[k] = {"num": v.numerator, "den": v.denominator}
        else:
            out[k] = v
    return out


def _decode_world(ce):
    if not isinstance(ce, dict):
        return ce
    from fractions import Fraction
    out = {}
    for k, v in ce.items():
        if isinstance(v, dict) and set(v) == {"num", "den"} \
                and isinstance(v["num"], int) \
                and isinstance(v["den"], int):
            out[k] = Fraction(v["num"], v["den"])
        else:
            out[k] = v
    return out


def _assoc_normal(expr: Expr) -> str:
    """Canonical JSON with nested and/or flattened and arguments
    sorted. Associativity and argument order are notation, not
    meaning, so a re-parsed source may differ from a grounded
    expression in those respects only."""
    def norm(e: Expr) -> dict:
        if e.kind in ("and", "or"):
            flat = []
            for a in e.args:
                na = norm(a)
                if na.get("kind") == e.kind:
                    flat.extend(na["args"])
                else:
                    flat.append(na)
            flat.sort(key=lambda d: json.dumps(d, sort_keys=True))
            return {"kind": e.kind, "args": flat}
        d = e.to_json()
        if e.args:
            d["args"] = [norm(a) for a in e.args]
        return d
    return _canonical(norm(expr))


def _core(cert: dict) -> dict:
    return {k: v for k, v in cert.items()
            if k not in ("certificate_id", "created_by", "created_at")}


def certificate_id(cert: dict) -> str:
    return hashlib.sha256(_canonical(_core(cert)).encode("utf-8")).hexdigest()


def _decide_smt_large(source_text, reference, candidate, domain,
                      assumptions, spans, extras, modality) -> KernelResult:
    """The large-domain decision path for the SMT backend.

    The guards that do not depend on enumeration (declared
    variables, evidence spans) run exactly as in the exhaustive
    path. The verdict itself comes from the SMT backend: REFUTED
    rests on a witness replayed through Expr.evaluate inside the
    backend; VERIFIED rests on the solver's unsatisfiability
    answer, with no enumeration cross-check, and the reason says
    so. World counts are reported as 0: they were not counted.
    """
    from .kernel import validate_spans
    from .smt import check_equivalence_smt
    declared = set(domain.variables.keys())
    for label, e in (("candidate", candidate), ("reference", reference)):
        extra = e.variables() - declared
        if extra:
            return KernelResult(
                "UNSUPPORTED",
                [f"{label} uses undeclared variable(s): {sorted(extra)}"])
    if not spans:
        return KernelResult(
            "INSUFFICIENT",
            ["no source evidence spans declared; every interpretation "
             "requires identified evidence (invariant 3)"])
    problems = validate_spans(source_text, spans)
    if problems:
        return KernelResult("INSUFFICIENT", problems)
    for label, e in (("candidate", candidate), ("reference", reference)):
        for node in e.walk():
            if node.kind != "compare" or node.unit is None:
                continue
            declared_unit = domain.variables.get(node.var, {}).get("unit")
            if declared_unit is not None and node.unit != declared_unit:
                return KernelResult(
                    "UNSUPPORTED",
                    [f"unit mismatch in the {label}: variable "
                     f"{node.var} is declared in {declared_unit} but the "
                     f"comparison is written in {node.unit}"])
    result = check_equivalence_smt(reference, candidate, domain, assumptions)
    note = (f"domain has {domain.size()} worlds, above the enumeration "
            f"limit of {SMT_ENUMERATION_LIMIT}; decided by the SMT "
            "backend without enumeration")
    proof_pin = None
    extra_reasons = []
    if result.state == "VERIFIED":
        # A second solver must agree, and must produce the proof.
        from .proofcheck import unsat_proof
        try:
            outcome = unsat_proof(reference, candidate, domain, assumptions)
        except Exception as e:
            outcome = None
            extra_reasons.append(
                f"UNSAT proof production unavailable ({e}); this "
                "VERIFIED verdict rests on the SMT solver alone")
        if outcome and outcome.get("kind") == "unsat":
            proof_pin = {"solver": outcome["solver"],
                         "format": outcome["format"],
                         "sha256": outcome["sha256"]}
            extra_reasons.append(
                "cvc5 independently proved the difference query "
                "unsatisfiable and produced a proof; the certificate "
                "pins its SHA-256 (independent checking of the proof "
                "artifact needs carcara; see docs/SCOPE.md)")
        elif outcome and outcome.get("kind") == "sat":
            w = outcome["witness"]
            inside = all(w.get(name) in spec["values"]
                         for name, spec in domain.variables.items()
                         if name in w)
            if inside and reference.evaluate(w) != candidate.evaluate(w):
                return KernelResult(
                    "UNSUPPORTED",
                    ["solver disagreement: the SMT backend reported "
                     "VERIFIED but cvc5 produced a replayed "
                     "counterexample inside the declared domain; "
                     "issuing no verdict is the sound response"])
            extra_reasons.append(
                "cvc5 found a differing world only outside the "
                "declared values, so no UNSAT proof was produced; "
                "this VERIFIED verdict rests on the SMT solver")
    result = KernelResult(result.state,
                          [note] + extra_reasons + list(result.reasons),
                          counterexample=result.counterexample,
                          worlds_checked=0, admissible_worlds=0,
                          proof=proof_pin)
    if extras and result.state in ("VERIFIED", "REFUTED"):
        for e in extras:
            wrapped = e if e.kind == "modal" or not modality \
                else Expr.modal(modality, e)
            d = check_equivalence_smt(reference, wrapped, domain, assumptions)
            if d.state == "REFUTED":
                return KernelResult(
                    "AMBIGUOUS",
                    ["competing interpretations disagree; the ambiguity "
                     "is preserved, not resolved (invariant 12)"],
                    counterexample=d.counterexample)
            if d.state == "UNSUPPORTED":
                return KernelResult("UNSUPPORTED", d.reasons)
    return result


METHODS = {
    "exhaustive": "exhaustive enumeration over the declared finite domain",
    "smt": "SMT (z3) with witness replay, cross-checked by exhaustive "
           "enumeration where the domain is small enough to enumerate",
}

# Above this many worlds, the SMT backend decides without enumerating
# first. REFUTED verdicts still rest on a replayed witness; VERIFIED
# verdicts at that scale rest on the solver, and the certificate's
# reasons say so.
SMT_ENUMERATION_LIMIT = 10_000


def _decide(source_text, reference, candidate, domain, assumptions, spans,
            extras, modality=None, backend="exhaustive") -> KernelResult:
    """The one decision procedure, shared by issuance and verification."""
    from .priority import unresolved_scope
    if spans and all(span.get("opaque_fallback") for span in spans):
        return KernelResult("INSUFFICIENT", [
            "Every source span is an opaque fallback. No independent condition to check."])
    if unresolved_scope(source_text):
        return KernelResult("INSUFFICIENT", [
            "External priority or exception unresolved. Only the local condition "
            "was extracted. Supply a separate linked interpretation."])
    if modality:
        # The source's deontic force is part of the claim. Wrap the
        # bare reference so the kernel's modal guard compares force
        # as well as content: a bare or differently-modal candidate
        # is REFUTED, never silently treated as the same claim.
        reference = Expr.modal(modality, reference)
    if backend == "smt" and domain.size() > SMT_ENUMERATION_LIMIT:
        return _decide_smt_large(source_text, reference, candidate, domain,
                                 assumptions, spans, extras, modality)
    result = check_equivalence(reference, candidate, domain,
                               assumptions=assumptions,
                               source_text=source_text, spans=spans)
    if backend == "smt" and result.state in ("VERIFIED", "REFUTED",
                                             "INCONSISTENT"):
        from .smt import check_equivalence_smt
        smt_result = check_equivalence_smt(reference, candidate, domain,
                                           assumptions)
        if smt_result.state != result.state:
            return KernelResult(
                "UNSUPPORTED",
                [f"backend disagreement: exhaustive enumeration gives "
                 f"{result.state}, the SMT backend gives "
                 f"{smt_result.state}; a disagreement between backends "
                 "is a soundness alarm and no verdict is issued"],
                worlds_checked=result.worlds_checked,
                admissible_worlds=result.admissible_worlds)
    if extras and result.state in ("VERIFIED", "REFUTED"):
        if modality:
            extras = [e if e.kind == "modal" else Expr.modal(modality, e)
                      for e in extras]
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


def _provenance_grounds(provenance_text: str, extra: Expr,
                        source_text: str | None) -> bool:
    """A provenance entry counts only if it is a real, independent
    source: its text differs from the main source (ignoring
    surrounding whitespace) and grounding it under the declared
    rules produces exactly the competing interpretation it claims
    to come from. A dummy string, or the main source with a trailing
    space, grounds nothing and mints nothing."""
    if not provenance_text or not provenance_text.strip():
        return False
    if source_text is not None and \
            provenance_text.strip() == source_text.strip():
        return False
    try:
        grounded = interpret_source(provenance_text.strip())
    except Exception:
        return False
    return _assoc_normal(grounded.expr) == _assoc_normal(extra)


def _level(state: str, extras, reference: Expr | None = None,
           provenance=None, source_text: str | None = None) -> int:
    """Certification hierarchy (README): 0 interpreted, 1 source grounded,
    2 structurally verified, 3 adversarially tested, 4 formally equivalent,
    5 robust across admissible interpretations.

    The v0 kernel issues only 0, 2, 4 and 5. Level 1 describes a grounded
    proposal that has not passed structural checks; level 3 is a process
    property (independent challenge) and is recorded by the challenge
    workflow, not asserted by the kernel. A failed or blocked check is
    level 0: nothing has been established.

    Level 5 rule, stated plainly: a competing interpretation counts
    toward robustness only when it carries independent provenance, a
    source text of its own that differs from the main source and
    grounds, under the declared rules, to exactly that competing
    interpretation (the French text of the same provision is the
    canonical case). A bare
    formula, however it is written, is one person's rewrite of the
    same reading and mints nothing. Agreement itself is enforced by
    the kernel: any competing interpretation that disagrees on an
    admissible world makes the result AMBIGUOUS, not Level 5.
    """
    if state == "VERIFIED":
        origins = provenance or []
        robust = any(_provenance_grounds(o, e, source_text)
                     for o, e in zip(origins, extras))
        return 5 if robust else 4
    if state in ("REFUTED", "AMBIGUOUS"):
        return 2
    return 0


def build_certificate(source_text: str, interpretation: Interpretation,
                      candidate: Expr, candidate_source: str,
                      assumptions: list | None = None,
                      extra_interpretations: list | None = None,
                      extra_interpretation_sources: list | None = None,
                      extra_interpretation_provenance: list | None = None,
                      created_by: str | None = None,
                      backend: str = "exhaustive",
                      validity_window: dict | None = None,
                      source_uri: str | None = None,
                      context=None,
                      authority_chain: dict | None = None,
                      bilingual_pair: dict | None = None,
                      temporal_application: dict | None = None,
                      priority_resolution: dict | None = None) -> dict:
    assumptions = assumptions or []
    extras = extra_interpretations or []
    extra_sources = extra_interpretation_sources or []
    provenance = extra_interpretation_provenance or [""] * len(extras)
    result = _decide(source_text, interpretation.expr, candidate,
                     interpretation.domain, assumptions,
                     interpretation.spans, extras,
                     modality=interpretation.modality, backend=backend)
    cert = {
        "version": CERT_VERSION,
        "scope": SCOPE,
        "certification_level": _level(result.state, extras,
                                      interpretation.expr,
                                      provenance=provenance,
                                      source_text=source_text),
        "source": {"text": source_text, "sha256": sha256_text(source_text)},
        "reference": interpretation.expr.to_json(),
        "candidate": candidate.to_json(),
        "candidate_source": candidate_source,
        "domain": interpretation.domain.to_json(),
        "assumptions": [a.to_json() for a in assumptions],
        "extra_interpretations": [e.to_json() for e in extras],
        "extra_interpretation_sources": extra_sources,
        "extra_interpretation_provenance": provenance,
        "modality": interpretation.modality,
        # Attested provenance metadata: covered by the certificate
        # hash, format-checked at verification, and labelled as
        # attested rather than derived. The kernel derives meaning
        # from the source text; it cannot derive when a provision
        # was in force, so that claim rides on the attestation.
        "validity_window": validity_window,
        "source_uri": source_uri,
        "grounding_rules": [
            {"id": r, "description": RULES[r].description,
             "trusted_premise": RULES[r].trusted_premise}
            for r in interpretation.rules_used],
        "evidence_spans": interpretation.spans,
        "interpretation_notes": interpretation.notes,
        "method": METHODS[backend],
        "result": {"state": result.state, "reasons": result.reasons,
                   "counterexample": _encode_world(result.counterexample),
                   "worlds_checked": result.worlds_checked,
                   "admissible_worlds": result.admissible_worlds,
                   "unsat_proof": result.proof},
    }
    if created_by:
        cert["created_by"] = created_by
    if context is not None:
        # The statutory context bundle rides in the core, so
        # its section hashes are inside the integrity hash,
        # and verification re-validates every section text
        # against its pinned hash.
        cert["context"] = context.to_json()
    canons = getattr(interpretation, "canons_applied", None)
    if canons:
        cert["canons_applied"] = list(canons)
    if authority_chain is not None:
        cert["authority_chain"] = authority_chain
    if bilingual_pair is not None:
        cert["bilingual_pair"] = bilingual_pair
    if temporal_application is not None:
        cert["temporal_application"] = temporal_application
    if priority_resolution is not None:
        cert["priority_resolution"] = priority_resolution
    cert["certificate_id"] = certificate_id(cert)
    return cert


def _record_hash(payload: dict) -> str:
    return sha256_text(json.dumps(payload, sort_keys=True))


def make_bilingual_record(en_source: str, fr_source: str,
                          en_expr, fr_expr, domain) -> dict:
    """The bilingual_pair record a certificate carries: both
    source texts with their hashes, both grounded
    expressions, and the Canon-Bilingual-Shared-Meaning
    output computed over the given domain. Verification
    recomputes the output from the carried expressions and
    domain, so altering either text, either expression, or
    the canon name breaks the record even under a fresh
    certificate hash."""
    from .canons import bilingual_shared_meaning
    out = bilingual_shared_meaning(en_expr, fr_expr, domain)
    inputs = {"en_source": en_source, "fr_source": fr_source,
              "en_model": str(en_expr), "fr_model": str(fr_expr)}
    return {**inputs,
            "en_sha256": sha256_text(en_source),
            "fr_sha256": sha256_text(fr_source),
            "canon": "Canon-Bilingual-Shared-Meaning",
            "shared": str(out["shared"]),
            "divergence_world": _encode_world(
                out["divergence_world"]),
            "input_hash": _record_hash(inputs)}


def make_temporal_record(kind: str, effective_date: str,
                         fact_date: str, hearing_date: str) -> dict:
    """The temporal_application record a certificate
    carries: the Canon-Non-Retroactivity inputs and outcome.
    Verification recomputes the outcome from the inputs and
    re-derives the input hash, so altering any date or the
    amendment kind breaks the record even under a fresh
    certificate hash."""
    from .canons import temporal_application as _apply
    out = _apply(kind, effective_date, fact_date, hearing_date)
    inputs = {"amendment_kind": kind,
              "effective_date": effective_date,
              "fact_date": fact_date,
              "hearing_date": hearing_date}
    return {**inputs, "canon": "Canon-Non-Retroactivity",
            "result": out["result"], "reason": out["reason"],
            "input_hash": _record_hash(inputs)}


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

        # Statutory context: every carried section text must
        # match the hash pinned for it inside the core.
        if cert.get("context") is not None:
            from .context import StatutoryContext
            _ctx = StatutoryContext.from_json(cert["context"])
            problems += _ctx.validation_problems()
            for _s in _ctx.sections():
                if _s.to_json()["sha256"] != \
                        _ctx.pinned_hashes.get(_s.id):
                    problems.append(
                        f"context section {_s.id} hash field "
                        "disagrees with its text")
        # Authority chain: replay the resolution from the
        # carried graph snapshot and compare selections.
        if cert.get("authority_chain") is not None:
            from .authority import replay_chain
            problems += replay_chain(cert["authority_chain"])

        # Bilingual pair: recompute the shared meaning from
        # the carried expressions over the carried domain.
        if cert.get("bilingual_pair") is not None:
            rec = cert["bilingual_pair"]
            try:
                from .canons import bilingual_shared_meaning
                _dom = Domain.from_json(cert["domain"])
                _en = parse_model_text(rec["en_model"])
                _fr = parse_model_text(rec["fr_model"])
                _out = bilingual_shared_meaning(_en, _fr, _dom)
                if rec.get("canon") != \
                        "Canon-Bilingual-Shared-Meaning":
                    problems.append(
                        "bilingual pair does not name the "
                        "bilingual canon")
                if sha256_text(rec["en_source"]) != \
                        rec.get("en_sha256") or \
                        sha256_text(rec["fr_source"]) != \
                        rec.get("fr_sha256"):
                    problems.append(
                        "bilingual pair source hashes do not "
                        "match its source texts")
                _inputs = {"en_source": rec["en_source"],
                           "fr_source": rec["fr_source"],
                           "en_model": rec["en_model"],
                           "fr_model": rec["fr_model"]}
                if _record_hash(_inputs) != rec.get("input_hash"):
                    problems.append(
                        "bilingual pair input hash does not "
                        "match its carried inputs")
                if str(_out["shared"]) != rec.get("shared"):
                    problems.append(
                        "bilingual shared meaning does not "
                        "recompute from the carried expressions")
                if _encode_world(_out["divergence_world"]) != \
                        rec.get("divergence_world"):
                    problems.append(
                        "bilingual divergence world does not "
                        "recompute from the carried expressions")
            except Exception as e:
                problems.append(
                    f"bilingual pair cannot be replayed: {e}")

        # Temporal application: recompute the non-retroactivity
        # outcome from the carried dates and kind.
        if cert.get("temporal_application") is not None:
            rec = cert["temporal_application"]
            try:
                from .canons import temporal_application as _ta
                _out = _ta(rec["amendment_kind"],
                           rec["effective_date"],
                           rec["fact_date"], rec["hearing_date"])
                if rec.get("canon") != "Canon-Non-Retroactivity":
                    problems.append(
                        "temporal record does not name the "
                        "non-retroactivity canon")
                if _out["result"] != rec.get("result"):
                    problems.append(
                        "temporal application outcome does not "
                        "recompute from the carried dates and "
                        "amendment kind")
                _inputs = {"amendment_kind": rec["amendment_kind"],
                           "effective_date": rec["effective_date"],
                           "fact_date": rec["fact_date"],
                           "hearing_date": rec["hearing_date"]}
                if _record_hash(_inputs) != rec.get("input_hash"):
                    problems.append(
                        "temporal record input hash does not "
                        "match its carried inputs")
            except Exception as e:
                problems.append(
                    f"temporal record cannot be replayed: {e}")

        # Priority resolution: recompute the resolved model
        # from the carried link, models, and guards.
        if cert.get("priority_resolution") is not None:
            rec = cert["priority_resolution"]
            try:
                from .parser import parse_model_text as _pmt
                from .priority import (PriorityLink,
                                       resolve_priority as _rp)
                _link = PriorityLink(
                    provision=rec["provision"],
                    relation=rec["relation"],
                    target=rec["target"])
                _resolved = _rp(
                    _link.relation, _pmt(rec["self_model"]),
                    _pmt(rec["self_guard"]),
                    _pmt(rec["target_model"]),
                    _pmt(rec["target_guard"]))
                if str(_resolved) != rec.get("resolved"):
                    problems.append(
                        "priority resolution does not "
                        "recompute from the carried link, "
                        "models, and guards")
                _inputs = {k: rec[k] for k in (
                    "provision", "relation", "target",
                    "self_model", "self_guard", "target_model",
                    "target_guard")}
                if _record_hash(_inputs) != rec.get("input_hash"):
                    problems.append(
                        "priority record input hash does not "
                        "match its carried inputs")
            except Exception as e:
                problems.append(
                    f"priority record cannot be replayed: {e}")

        reference = Expr.from_json(cert["reference"])
        candidate = Expr.from_json(cert["candidate"])
        domain = Domain.from_json(cert["domain"])
        assumptions = [Expr.from_json(a) for a in cert.get("assumptions", [])]
        extras = [Expr.from_json(e) for e in cert.get("extra_interpretations", [])]
        spans = cert.get("evidence_spans")

        # Re-grounding: the reference must follow from the source under
        # the declared grounding rules, not from the author's say-so.
        # A certificate that declares the compositional pipeline is
        # re-grounded by that pipeline; anything else by the strict
        # rules. The declared rules in the certificate choose the
        # pipeline, and the comparison below binds the result either
        # way.
        grounded_modality = None
        try:
            declared_rules = [r.get("id") for r in
                              cert.get("grounding_rules", [])]
            if "C1-compositional" in declared_rules:
                from .compositional import interpret_source_compositional
                _ctx = None
                if cert.get("context") is not None:
                    from .context import StatutoryContext
                    _ctx = StatutoryContext.from_json(cert["context"])
                grounded = interpret_source_compositional(
                    text, context=_ctx,
                    canons=cert.get("canons_applied"),
                    authority_chain=cert.get("authority_chain"))
                if getattr(grounded, "canons_applied", []) != \
                        cert.get("canons_applied", []):
                    problems.append(
                        "stated canons_applied do not match the "
                        "canons that ground this source under "
                        "its carried context")
            else:
                grounded = interpret_source(text)
            grounded_modality = grounded.modality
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
            if grounded.modality != cert.get("modality"):
                problems.append("stated modality does not match the modality "
                                "produced by grounding this source")
        except UnsupportedSource as e:
            problems.append(f"source cannot be grounded by the declared rules: {e}")

        # Pinned descriptive claims: the scope, method and grounding-rule
        # texts are part of what a reader trusts, so they are verified
        # against the code's own constants, not taken from the certificate.
        if cert.get("scope") != SCOPE:
            problems.append("stated scope does not match the certificate "
                            "protocol's scope text")
        if cert.get("method") not in METHODS.values():
            problems.append("stated method does not match a method the "
                            "kernel offers")
        vw = cert.get("validity_window")
        if vw is not None:
            try:
                from datetime import date as _date
                lo = _date.fromisoformat(vw["effective_from"]) \
                    if vw.get("effective_from") else None
                hi = _date.fromisoformat(vw["effective_until"]) \
                    if vw.get("effective_until") else None
                if lo and hi and lo > hi:
                    problems.append("validity window ends before it begins")
            except Exception:
                problems.append("validity window is malformed; expected "
                                "ISO dates (YYYY-MM-DD) or null bounds")
        uri = cert.get("source_uri")
        if uri is not None and not (isinstance(uri, str) and
                                    uri.startswith(("http://", "https://"))):
            problems.append("source_uri is present but is not an http(s) URI")
        pin = (cert.get("result") or {}).get("unsat_proof")
        if pin is not None:
            import re as _re
            if not (isinstance(pin, dict) and pin.get("solver")
                    and pin.get("format")
                    and _re.fullmatch(r"[0-9a-f]{64}", str(pin.get("sha256", "")))):
                problems.append("unsat_proof pin is malformed; expected "
                                "solver, format, and a SHA-256 hash")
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
            if _assoc_normal(reparsed) != _assoc_normal(candidate):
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
                if _assoc_normal(_parse_candidate_source(es)) != _assoc_normal(e):
                    problems.append(f"competing interpretation {i} does not "
                                    "follow from its stated source")
            except Exception as ex:
                problems.append(f"competing interpretation {i} source cannot "
                                f"be parsed: {ex}")

        # Re-running the kernel: the stated result must follow. The
        # backend follows the certificate's stated method, so a
        # large-domain SMT certificate re-decides by the same path.
        result = _decide(text, reference, candidate, domain, assumptions,
                         spans, extras, modality=grounded_modality,
                         backend="smt" if cert.get("method") == METHODS["smt"]
                         else "exhaustive")
        stated = cert["result"]["state"]
        if result.state != stated:
            problems.append(
                f"stated result {stated} does not follow: re-running the kernel "
                f"gives {result.state}")
        if cert["result"].get("worlds_checked") != result.worlds_checked or \
                cert["result"].get("admissible_worlds") != result.admissible_worlds:
            problems.append("stated world counts do not match a re-run of the kernel")
        provenance = cert.get("extra_interpretation_provenance")
        if provenance is not None and len(provenance) != len(extras):
            problems.append("competing interpretation provenance does not "
                            "match the competing interpretations")
            provenance = None
        if cert.get("certification_level") != _level(
                result.state, extras, reference,
                provenance=provenance or [""] * len(extras),
                source_text=text):
            problems.append("stated certification level does not follow from "
                            "the verified result")
        if stated in ("REFUTED", "AMBIGUOUS"):
            ce = _decode_world(cert["result"].get("counterexample"))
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
                    # A deontic-force refutation is the one case where
                    # the contents may agree at the witness: what
                    # distinguishes the claims there is the mode.
                    from .kernel import _split_modal
                    cand_mode = _split_modal(candidate)[0]
                    if grounded_modality == cand_mode:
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
