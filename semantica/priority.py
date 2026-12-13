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


_SCOPE_MARKER_RE = re.compile(
    r"\b(?:subject to|notwithstanding|despite|except as|unless otherwise|"
    r"except (?:under|where|when|if)|sous réserve|malgré)\b",
    re.IGNORECASE)


def unresolved_scope(text):
    """Conservative guard, including headers blanked by phrase maps."""
    from .deadlines import needs_time_evidence
    return needs_time_evidence(text) or bool(
        _SCOPE_MARKER_RE.search(text or ""))


def scope_guard_markers(text):
    """The markers that make the scope guard fire, each named
    as written in the text with up to eight of the words that
    follow it, so a record can name what it flags. A text
    that needs time evidence and carries no marker is named
    for that need."""
    from .deadlines import needs_time_evidence
    names = []
    for m in _SCOPE_MARKER_RE.finditer(text or ""):
        following = (text[m.end():].split(",", 1)[0]).split()
        words = following[:8]
        while words and words[-1].casefold() in (
                "and", "or", "the", "a", "an", "to", "of", "in"):
            words.pop()
        name = m.group(0)
        if words:
            name += " " + " ".join(words)
        names.append(name)
    if not names and needs_time_evidence(text):
        names.append("time evidence")
    return names


def unresolved_dependency_name(text):
    """The name a record gives the unresolved dependency the
    scope guard flags in a text: the target reference of a
    leading priority header where the text carries one, else
    the first scope guard marker as written. None when the
    guard does not fire."""
    header = parse_priority_header(text)
    if header:
        return header[1]
    markers = scope_guard_markers(text)
    return markers[0] if markers else None


def check_linked_exception(source, target, target_text, guard, candidate):
    """Check a declared subject-to exception. The guard is an explicit
    premise supplied by the reviewer, never inferred from the target text.
    Only conjunctive boolean facts and locally grounded conditions are used.
    """
    from .compositional import interpret_source_compositional
    from .kernel import KernelResult, check_equivalence, sha256_text
    from .sir import Domain, merge_domains
    from .parser import parse_model_text

    header = parse_priority_header(source)
    if (not header or header[:2] != ("subject_to", target)
            or not target_text.strip() or unresolved_scope(target_text)
            or unresolved_scope(header[2])):
        return KernelResult("INSUFFICIENT", ["missing or nested priority link"])
    local = interpret_source_compositional(header[2])
    if local.modality or not any(e.kind == "compare" for e in local.expr.walk()):
        return KernelResult("UNSUPPORTED", ["expected a bare local condition"])
    exception = parse_model_text(guard)
    if (not exception.variables() or exception.variables() & local.expr.variables()
            or any(n.kind not in ("and", "var") for n in exception.walk())):
        return KernelResult("UNSUPPORTED", ["expected distinct exception facts"])
    facts = Domain(variables={v: {"type": "bool", "values": [False, True]}
                              for v in sorted(exception.variables())})
    domain = merge_domains(local.domain, facts)
    resolved = resolve_priority("subject_to", local.expr, local.expr,
                                Expr.const(False), exception)
    from .smt import check_equivalence_smt
    check = check_equivalence_smt if domain.size() > 100000 else check_equivalence
    out = check(resolved, parse_model_text(candidate), domain, [])
    out.reasons.append(f"Declared exception {target} ({sha256_text(target_text)}): "
                       f"{guard}. Review this premise against the target text.")
    return out
