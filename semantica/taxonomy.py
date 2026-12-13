"""The disagreement taxonomy for independent review.

Every disagreement between two recorded readings of the same
case is classified under exactly one of these classes. The
classes are data. Adjudication records name one class each,
and a record that names no class, or a class outside this
list, is invalid.

- grounding error: a reading rests on source words it cannot
  support, or drops a condition the source states.
- translation error: a formal expression does not preserve
  the meaning of the reading it claims to encode.
- interpretation dispute: two readings of the same source
  stay defensible after the facts are settled.
- source ambiguity: the source text itself supports more
  than one reading and no declared rule selects one.
- dependency gap: a material dependency is unresolved, so
  the claimed scope cannot be established.
- reviewer error: a recorded review misstates the source,
  the formalization, or the protocol it worked under.
- system error: the software produced a result its own
  specification forbids, or failed to produce one it
  requires.

Adjudication outcomes are also data: a disagreement is
either resolved, with the resolution recorded, or it stands
unresolved. No third outcome exists, and an unresolved
disagreement is never deleted to improve a count.
"""
from __future__ import annotations

from dataclasses import dataclass, field

DISAGREEMENT_CLASSES = (
    "grounding error",
    "translation error",
    "interpretation dispute",
    "source ambiguity",
    "dependency gap",
    "reviewer error",
    "system error",
)

ADJUDICATION_OUTCOMES = ("resolved", "unresolved")


@dataclass
class AdjudicationRecord:
    """One recorded disagreement and its adjudication state.

    `source` names the repository record the disagreement
    comes from. A record without a source pointer is an
    invented disagreement and the loader rejects it.
    """

    disagreement_id: str
    case_id: str
    classification: str
    description: str
    source: str
    outcome: str
    resolution: str | None = None
    adjudicator: str | None = None
    recorded_at: str = ""
    parties: list = field(default_factory=list)

    def problems(self) -> list:
        out = []
        if self.classification not in DISAGREEMENT_CLASSES:
            out.append(
                f"unknown disagreement class: {self.classification!r}")
        if self.outcome not in ADJUDICATION_OUTCOMES:
            out.append(f"unknown adjudication outcome: {self.outcome!r}")
        if self.outcome == "resolved" and not (self.resolution or "").strip():
            out.append("a resolved disagreement needs its resolution")
        if self.outcome == "unresolved" and self.resolution:
            out.append("an unresolved disagreement carries no resolution")
        if not (self.source or "").strip():
            out.append("an adjudication record needs its source pointer")
        if not (self.description or "").strip():
            out.append("an adjudication record needs its description")
        if not (self.recorded_at or "").strip():
            out.append("an adjudication record needs its date")
        return out

    def to_json(self) -> dict:
        return {
            "disagreement_id": self.disagreement_id,
            "case_id": self.case_id,
            "classification": self.classification,
            "description": self.description,
            "source": self.source,
            "outcome": self.outcome,
            "resolution": self.resolution,
            "adjudicator": self.adjudicator,
            "recorded_at": self.recorded_at,
            "parties": list(self.parties),
        }

    @classmethod
    def from_json(cls, data: dict) -> "AdjudicationRecord":
        rec = cls(
            disagreement_id=data["disagreement_id"],
            case_id=data["case_id"],
            classification=data["classification"],
            description=data["description"],
            source=data["source"],
            outcome=data["outcome"],
            resolution=data.get("resolution"),
            adjudicator=data.get("adjudicator"),
            recorded_at=data.get("recorded_at", ""),
            parties=list(data.get("parties", [])),
        )
        problems = rec.problems()
        if problems:
            raise ValueError(
                f"invalid adjudication record {rec.disagreement_id}: "
                + "; ".join(problems))
        return rec
