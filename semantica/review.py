"""Independent review machinery for the semantic corpus.

This module turns docs/INDEPENDENT_REVIEW_PROTOCOL.md into
working records. It holds reviewer records, blind-review
assignments, independent formalizations, and an audit trail.
It computes reviewer agreement from recorded formalizations
only.

A case earns the state "reviewed" only by derivation: two
distinct domain reviewers, each with a recorded reviewer
record, a declared conflict statement, a blind assignment
that predates the formalization, and a blind-attested
independent formalization. No method sets the state
directly. A formalization for a holdout case is refused
outright: holdout reviews reach this repository only as
external packs through benchmark_sclb/blind.py, so the
holdout stays sealed from development.

Every record carries the protocol version it was made
under. The audit trail is append-only inside the store and
records each accepted record with the hash of its content.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from .taxonomy import AdjudicationRecord

PROTOCOL_VERSION = "independent-review/1"

REVIEWER_ROLES = ("domain", "formal_methods", "adjudicator", "custodian")

# The kernel verdict vocabulary a reviewer may record as the
# expected state of a case.
EXPECTED_STATES = (
    "VERIFIED", "REFUTED", "AMBIGUOUS",
    "INCONSISTENT", "INSUFFICIENT", "UNSUPPORTED",
)


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


@dataclass
class ReviewerRecord:
    """A reviewer's identity, role and qualifications.

    The record is supplied by the reviewer or by Richardson.
    This code never invents one. `conflicts_declared` must be
    true: a reviewer states their conflicts, or states that
    they have none, before any assignment.
    """

    reviewer_id: str
    role: str
    qualifications: str
    conflicts: list = field(default_factory=list)
    conflicts_declared: bool = False
    languages: list = field(default_factory=list)
    recorded_at: str = ""
    recorded_by: str = ""

    def problems(self) -> list:
        out = []
        if self.role not in REVIEWER_ROLES:
            out.append(f"unknown reviewer role: {self.role!r}")
        if not (self.qualifications or "").strip():
            out.append("a reviewer record needs qualifications")
        if not self.conflicts_declared:
            out.append("a reviewer record needs a conflict declaration")
        if not (self.recorded_by or "").strip():
            out.append("a reviewer record names who recorded it")
        if not (self.recorded_at or "").strip():
            out.append("a reviewer record needs its date")
        return out

    def to_json(self) -> dict:
        return {
            "reviewer_id": self.reviewer_id, "role": self.role,
            "qualifications": self.qualifications,
            "conflicts": list(self.conflicts),
            "conflicts_declared": self.conflicts_declared,
            "languages": list(self.languages),
            "recorded_at": self.recorded_at,
            "recorded_by": self.recorded_by,
        }

    @classmethod
    def from_json(cls, data: dict) -> "ReviewerRecord":
        rec = cls(
            reviewer_id=data["reviewer_id"], role=data["role"],
            qualifications=data["qualifications"],
            conflicts=list(data.get("conflicts", [])),
            conflicts_declared=bool(data.get("conflicts_declared", False)),
            languages=list(data.get("languages", [])),
            recorded_at=data.get("recorded_at", ""),
            recorded_by=data.get("recorded_by", ""),
        )
        problems = rec.problems()
        if problems:
            raise ValueError(
                f"invalid reviewer record {rec.reviewer_id}: "
                + "; ".join(problems))
        return rec


@dataclass
class BlindAssignment:
    """One case assigned to one reviewer under blind rules.

    `system_output_seen` must be false. An assignment that
    records exposure to system output is not a blind
    assignment and the store refuses it.
    """

    assignment_id: str
    case_id: str
    reviewer_id: str
    assigned_at: str
    protocol_version: str = PROTOCOL_VERSION
    system_output_seen: bool = False

    def problems(self) -> list:
        out = []
        if self.system_output_seen:
            out.append("a blind assignment records no system output seen")
        if self.protocol_version != PROTOCOL_VERSION:
            out.append(
                f"assignment under another protocol: {self.protocol_version!r}")
        if not (self.assigned_at or "").strip():
            out.append("an assignment needs its date")
        return out

    def to_json(self) -> dict:
        return {
            "assignment_id": self.assignment_id, "case_id": self.case_id,
            "reviewer_id": self.reviewer_id,
            "assigned_at": self.assigned_at,
            "protocol_version": self.protocol_version,
            "system_output_seen": self.system_output_seen,
        }

    @classmethod
    def from_json(cls, data: dict) -> "BlindAssignment":
        rec = cls(
            assignment_id=data["assignment_id"], case_id=data["case_id"],
            reviewer_id=data["reviewer_id"],
            assigned_at=data.get("assigned_at", ""),
            protocol_version=data.get("protocol_version", ""),
            system_output_seen=bool(data.get("system_output_seen", False)),
        )
        problems = rec.problems()
        if problems:
            raise ValueError(
                f"invalid assignment {rec.assignment_id}: "
                + "; ".join(problems))
        return rec


@dataclass
class IndependentFormalization:
    """One reviewer's own formalization of one case.

    The reviewer records it before seeing Semantica output
    and attests to that in `blind_attestation`. The reading
    label and the formal expression are the reviewer's own
    work. Nothing in this repository generates them.
    """

    case_id: str
    reviewer_id: str
    assignment_id: str
    reading: str
    formalization: str
    expected_state: str
    recorded_at: str
    blind_attestation: bool = False
    evidence: list = field(default_factory=list)

    def problems(self) -> list:
        out = []
        if not self.blind_attestation:
            out.append("a formalization needs its blind attestation")
        if not (self.reading or "").strip():
            out.append("a formalization names its reading")
        if not (self.formalization or "").strip():
            out.append("a formalization carries the reviewer's expression")
        if self.expected_state not in EXPECTED_STATES:
            out.append(f"unknown expected state: {self.expected_state!r}")
        if not (self.recorded_at or "").strip():
            out.append("a formalization needs its date")
        return out

    def to_json(self) -> dict:
        return {
            "case_id": self.case_id, "reviewer_id": self.reviewer_id,
            "assignment_id": self.assignment_id, "reading": self.reading,
            "formalization": self.formalization,
            "expected_state": self.expected_state,
            "recorded_at": self.recorded_at,
            "blind_attestation": self.blind_attestation,
            "evidence": list(self.evidence),
        }

    @classmethod
    def from_json(cls, data: dict) -> "IndependentFormalization":
        rec = cls(
            case_id=data["case_id"], reviewer_id=data["reviewer_id"],
            assignment_id=data["assignment_id"], reading=data["reading"],
            formalization=data["formalization"],
            expected_state=data["expected_state"],
            recorded_at=data.get("recorded_at", ""),
            blind_attestation=bool(data.get("blind_attestation", False)),
            evidence=list(data.get("evidence", [])),
        )
        problems = rec.problems()
        if problems:
            raise ValueError(
                f"invalid formalization for {rec.case_id}: "
                + "; ".join(problems))
        return rec


class ReviewStore:
    """The recorded state of independent review.

    `holdout_ids` names the sealed split. The store refuses
    assignments and formalizations for those cases. Review
    state is derived by `case_state` and by nothing else.
    """

    def __init__(self, holdout_ids=()):
        self.holdout_ids = set(holdout_ids)
        self.reviewers: dict[str, ReviewerRecord] = {}
        self.assignments: dict[str, BlindAssignment] = {}
        self.formalizations: list[IndependentFormalization] = []
        self.adjudications: list[AdjudicationRecord] = []
        self.audit_trail: list[dict] = []

    # -- recording -------------------------------------------------

    def _audit(self, action: str, actor: str, payload: dict, at: str):
        self.audit_trail.append({
            "seq": len(self.audit_trail) + 1,
            "action": action,
            "actor": actor,
            "at": at,
            "protocol_version": PROTOCOL_VERSION,
            "content_sha256": _digest(payload),
        })

    def _refuse_holdout(self, case_id: str):
        if case_id in self.holdout_ids:
            raise ValueError(
                f"{case_id} is in the sealed holdout split; its reviews "
                "arrive only as external packs through the blind runner")

    def add_reviewer(self, rec: ReviewerRecord):
        problems = rec.problems()
        if problems:
            raise ValueError(
                f"invalid reviewer record {rec.reviewer_id}: "
                + "; ".join(problems))
        if rec.reviewer_id in self.reviewers:
            raise ValueError(f"duplicate reviewer: {rec.reviewer_id}")
        self.reviewers[rec.reviewer_id] = rec
        self._audit("reviewer_recorded", rec.recorded_by,
                    rec.to_json(), rec.recorded_at)

    def assign(self, assignment: BlindAssignment):
        problems = assignment.problems()
        if problems:
            raise ValueError(
                f"invalid assignment {assignment.assignment_id}: "
                + "; ".join(problems))
        self._refuse_holdout(assignment.case_id)
        if assignment.reviewer_id not in self.reviewers:
            raise ValueError(
                f"assignment names an unrecorded reviewer: "
                f"{assignment.reviewer_id}")
        if assignment.assignment_id in self.assignments:
            raise ValueError(
                f"duplicate assignment: {assignment.assignment_id}")
        for other in self.assignments.values():
            if (other.case_id == assignment.case_id
                    and other.reviewer_id == assignment.reviewer_id):
                raise ValueError(
                    f"{assignment.reviewer_id} already holds an assignment "
                    f"for {assignment.case_id}")
        self.assignments[assignment.assignment_id] = assignment
        self._audit("case_assigned", assignment.reviewer_id,
                    assignment.to_json(), assignment.assigned_at)

    def add_formalization(self, form: IndependentFormalization):
        problems = form.problems()
        if problems:
            raise ValueError(
                f"invalid formalization for {form.case_id}: "
                + "; ".join(problems))
        self._refuse_holdout(form.case_id)
        assignment = self.assignments.get(form.assignment_id)
        if assignment is None:
            raise ValueError(
                f"formalization names an unknown assignment: "
                f"{form.assignment_id}")
        if (assignment.case_id != form.case_id
                or assignment.reviewer_id != form.reviewer_id):
            raise ValueError(
                "formalization does not match its assignment")
        if form.recorded_at < assignment.assigned_at:
            raise ValueError(
                "a formalization predates its blind assignment")
        for other in self.formalizations:
            if (other.case_id == form.case_id
                    and other.reviewer_id == form.reviewer_id):
                raise ValueError(
                    f"{form.reviewer_id} already formalized {form.case_id}")
        self.formalizations.append(form)
        self._audit("formalization_recorded", form.reviewer_id,
                    form.to_json(), form.recorded_at)

    def add_adjudication(self, rec: AdjudicationRecord):
        problems = rec.problems()
        if problems:
            raise ValueError(
                f"invalid adjudication record {rec.disagreement_id}: "
                + "; ".join(problems))
        self.adjudications.append(rec)
        self._audit("disagreement_adjudicated", rec.adjudicator or "",
                    rec.to_json(), rec.recorded_at)

    # -- derivation ------------------------------------------------

    def formalizations_for(self, case_id: str) -> list:
        return [f for f in self.formalizations if f.case_id == case_id]

    def disagreements_for(self, case_id: str) -> list:
        forms = self.formalizations_for(case_id)
        if len(forms) < 2:
            return []
        readings = {(f.reading, f.expected_state) for f in forms}
        return forms if len(readings) > 1 else []

    def case_state(self, case_id: str) -> str:
        """Derive the review state of one case from records.

        States: unreviewed, awaiting_review, reviewed,
        adjudicated. Reviewed needs two distinct domain
        reviewers with recorded formalizations. Adjudicated
        needs reviewed, plus every disagreement on the case
        closed by an adjudication record that resolves it or
        records it as standing unresolved.
        """
        forms = self.formalizations_for(case_id)
        domain_reviewers = {
            f.reviewer_id for f in forms
            if self.reviewers[f.reviewer_id].role == "domain"
        }
        if len(domain_reviewers) < 2:
            assigned = any(
                a.case_id == case_id for a in self.assignments.values())
            return "awaiting_review" if (assigned or forms) else "unreviewed"
        if self.disagreements_for(case_id):
            # Reviewers disagree. The case is adjudicated once
            # an adjudication record for it exists. The record
            # resolves the disagreement or records it as
            # standing unresolved; both close the workflow.
            return "adjudicated" if self.adjudications_for(case_id) \
                else "reviewed"
        return "reviewed"

    def adjudications_for(self, case_id: str) -> list:
        return [r for r in self.adjudications if r.case_id == case_id]

    def reviewed_case_ids(self) -> list:
        ids = {f.case_id for f in self.formalizations}
        ids |= {a.case_id for a in self.assignments.values()}
        return sorted(
            c for c in ids if self.case_state(c) in ("reviewed", "adjudicated"))

    # -- agreement ---------------------------------------------------

    def agreement_statistics(self) -> dict:
        """Pairwise reading agreement over recorded reviews.

        A case enters the statistic only when two or more
        formalizations are recorded for it. Agreement means
        every recorded formalization names the same reading
        and the same expected state. With no such case the
        statistic is not measurable and says so.
        """
        cases = {}
        for form in self.formalizations:
            cases.setdefault(form.case_id, []).append(form)
        multi = {c: fs for c, fs in cases.items() if len(fs) >= 2}
        agreements = sum(
            1 for fs in multi.values()
            if len({(f.reading, f.expected_state) for f in fs}) == 1)
        return {
            "cases_with_two_or_more_formalizations": len(multi),
            "agreements": agreements,
            "rate": (agreements / len(multi)) if multi else None,
            "measurable": bool(multi),
        }

    # -- serialization ----------------------------------------------

    def to_json(self) -> dict:
        return {
            "protocol_version": PROTOCOL_VERSION,
            "reviewers": [r.to_json() for r in self.reviewers.values()],
            "assignments": [a.to_json() for a in self.assignments.values()],
            "formalizations": [f.to_json() for f in self.formalizations],
            "adjudications": [r.to_json() for r in self.adjudications],
            "audit_trail": list(self.audit_trail),
        }

    @classmethod
    def from_json(cls, data: dict, holdout_ids=()) -> "ReviewStore":
        if data.get("protocol_version") != PROTOCOL_VERSION:
            raise ValueError(
                f"review records under another protocol: "
                f"{data.get('protocol_version')!r}")
        store = cls(holdout_ids=holdout_ids)
        for raw in data.get("reviewers", []):
            store.add_reviewer(ReviewerRecord.from_json(raw))
        for raw in data.get("assignments", []):
            store.assign(BlindAssignment.from_json(raw))
        for raw in data.get("formalizations", []):
            store.add_formalization(IndependentFormalization.from_json(raw))
        for raw in data.get("adjudications", []):
            store.add_adjudication(AdjudicationRecord.from_json(raw))
        recorded = [e["action"] for e in store.audit_trail]
        carried = [e["action"] for e in data.get("audit_trail", [])]
        if recorded != carried:
            raise ValueError(
                "the audit trail does not match the records it trails")
        return store
