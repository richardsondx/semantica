"""Cross-provision priority: "subject to", "notwithstanding",
and "despite" headers, resolved declaratively.

Real Acts constantly subordinate one provision to another
("Subject to section 9, ...") or lift one above another
("Notwithstanding section 9, ..." / "Despite section 9,
..."). This module gives those headers a general,
inspectable meaning with no case data:

- `parse_priority_header` recognizes a leading header and
  returns the relation, the target reference as written,
  and the remaining text. It is a syntactic recognizer
  only; which provision the reference names is declared by
  the caller, never guessed.
- `resolve_priority` lowers a declared link between two
  provisions to `Expr.decide`: for "subject to", the
  target governs wherever its guard holds and the carrying
  provision governs otherwise; for "notwithstanding" and
  "despite", the carrying provision governs wherever its
  own guard holds and the target governs otherwise.
- `make_priority_record` packages a resolution for a
  certificate; verification recomputes the resolved
  expression from the carried inputs, so altering the
  relation, either model, or either guard breaks the
  record even under a recomputed certificate hash.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .sir import Expr

RELATIONS = ("subject_to", "notwithstanding")

_HEADER_RE = re.compile(
    r"^\s*(Subject to|Notwithstanding|Despite)\s+(.+?),\s+",
    re.IGNORECASE | re.DOTALL)


@dataclass(frozen=True)
class PriorityLink:
    """A declared priority link: the provision carrying the
    header, the relation its header states, and the target
    reference as written in the header."""
    provision: str
    relation: str
    target: str

    def __post_init__(self):
        if self.relation not in RELATIONS:
            raise ValueError(
                f"unknown priority relation: {self.relation!r}")


def parse_priority_header(text: str):
    """Recognize a leading priority header. Returns
    (relation, target_reference, remainder) or None when
    the text carries no such header."""
    m = _HEADER_RE.match(text or "")
    if not m:
        return None
    word = m.group(1).lower()
    relation = ("subject_to" if word == "subject to"
                else "notwithstanding")
    return relation, m.group(2).strip(), text[m.end():]


def resolve_priority(relation: str, self_expr: Expr,
                     self_guard: Expr, target_expr: Expr,
                     target_guard: Expr) -> Expr:
    """Lower a priority link to Expr.decide.

    subject_to: where the target's guard holds, the target
    decides; otherwise the carrying provision decides.
    notwithstanding / despite: where the carrying
    provision's guard holds, it decides; otherwise the
    target decides."""
    if relation == "subject_to":
        return Expr.decide([(target_guard, target_expr)],
                           self_expr)
    if relation == "notwithstanding":
        return Expr.decide([(self_guard, self_expr)],
                           target_expr)
    raise ValueError(f"unknown priority relation: {relation!r}")


def make_priority_record(link: PriorityLink, self_expr: Expr,
                         self_guard: Expr, target_expr: Expr,
                         target_guard: Expr) -> dict:
    """The priority_resolution record a certificate
    carries: the declared link, both provisions' models
    and guards, and the resolved model. Verification
    recomputes the resolved model from the inputs."""
    from .certificate import _record_hash
    resolved = resolve_priority(link.relation, self_expr,
                                self_guard, target_expr,
                                target_guard)
    inputs = {"provision": link.provision,
              "relation": link.relation,
              "target": link.target,
              "self_model": str(self_expr),
              "self_guard": str(self_guard),
              "target_model": str(target_expr),
              "target_guard": str(target_guard)}
    return {**inputs, "resolved": str(resolved),
            "input_hash": _record_hash(inputs)}
