"""Evidence-carrying interpretation bundles.

A certificate states a verdict. A bundle states an
interpretation: what the source claims, which words support
each part of the claim, which meaning was assigned to those
words, which premises were introduced, and which
dependencies stay open. A reviewer reads the bundle alone
and can answer seven questions:

- what exactly does this interpretation claim,
- which source words support each claim,
- which meaning was assigned to those words,
- which assumptions were introduced,
- which dependencies remain unresolved,
- which competing readings exist,
- what would cause this interpretation to fail.

Every premise and every evidence item carries a kind, from
PREMISE_KINDS. A premise with no kind is rejected by the
validator. Case knowledge lives in bundle data. The schema,
the validator, and the checks in semantica/provenance.py,
semantica/dependencies.py and semantica/completeness.py hold
no case data.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from fractions import Fraction

from .authority import AuthorityGraph
from .definitions import DefinitionBinding
from .dependencies import target_text_defect
from .kernel import sha256_text, validate_spans
from .sir import Domain, Expr

SCHEMA_VERSION = "interpretation-bundle/1"

# The kind of a premise or an evidence item. Every premise
# and every evidence span in a bundle carries exactly one.
PREMISE_KINDS = (
    "direct source evidence",
    "explicitly declared interpretation",
    "inferred consequence",
    "trusted external fact",
    "judicially established premise",
    "user-supplied assumption",
    "unresolved question",
)

# The disposition of one material source clause. Every
# material clause in a bundle carries exactly one.
DISPOSITIONS = (
    "grounded",
    "declared opaque",
    "resolved by external dependency",
    "explicitly excluded with justification",
    "ambiguous",
    "unsupported",
    "unresolved",
)

DEPENDENCY_KINDS = (
    "section",
    "definition",
    "exception",
    "regulation",
    "incorporated document",
    "amendment",
    "effective date",
    "judicial authority",
    "contract document",
)

REFERENCE_FORMS = (
    "subject to",
    "despite",
    "notwithstanding",
    "except where",
    "unless otherwise provided",
    "defined term",
    "nested reference",
    "plain",
)

SCOPES = ("whole-provision", "local-condition")

REQUIRED_FIELDS = (
    "interpretation_id", "source_document", "source_version",
    "jurisdiction", "effective_date", "source_hash",
    "evidence_spans", "semantic_expression", "quantities",
    "units", "domain", "assumptions", "grounding_rules",
    "opaque_predicates", "definitions", "exceptions",
    "cross_references", "interpretive_canons",
    "authority_graph", "competing_interpretations",
    "unresolved_dependencies", "provenance", "review_status",
    "verification_scope",
)


@dataclass
class BundleSection:
    """One source section carried inside the bundle, with
    its verbatim text. Spans and clauses point into a
    section by id and offset."""
    id: str
    text: str
    uri: str = ""
    role: str = "primary"

    def to_json(self) -> dict:
        return {"id": self.id, "text": self.text,
                "uri": self.uri, "role": self.role}

    @staticmethod
    def from_json(d: dict) -> "BundleSection":
        return BundleSection(id=d["id"], text=d["text"],
                             uri=d.get("uri", ""),
                             role=d.get("role", "primary"))


@dataclass
class EvidenceSpan:
    """A span of source text offered as evidence. The kind
    states what sort of evidence it is. The validator checks
    the offsets against the section text, the same
    fabricated-citation guard the kernel applies."""
    id: str
    section_id: str
    start: int
    end: int
    text: str
    kind: str

    def to_json(self) -> dict:
        return {"id": self.id, "section_id": self.section_id,
                "start": self.start, "end": self.end,
                "text": self.text, "kind": self.kind}

    @staticmethod
    def from_json(d: dict) -> "EvidenceSpan":
        return EvidenceSpan(
            id=d["id"], section_id=d["section_id"],
            start=d["start"], end=d["end"], text=d["text"],
            kind=d["kind"])


@dataclass
class Premise:
    """One declared premise. supports names the bundle items
    this premise carries: authority node ids, canon ids,
    span ids, definition terms, competing reading ids. A
    challenge can remove a premise, and the items it alone
    supports leave with it. Dependencies are facts about the
    source text, so no premise supports a dependency and no
    challenge removes one."""
    id: str
    statement: str
    kind: str
    justification: str = ""
    supports: list = field(default_factory=list)

    def to_json(self) -> dict:
        return {"id": self.id, "statement": self.statement,
                "kind": self.kind,
                "justification": self.justification,
                "supports": list(self.supports)}

    @staticmethod
    def from_json(d: dict) -> "Premise":
        return Premise(id=d["id"], statement=d["statement"],
                       kind=d["kind"],
                       justification=d.get("justification", ""),
                       supports=list(d.get("supports", [])))


@dataclass
class SourceClause:
    """One material clause of a source section, declared by
    the bundle author. The coverage check accounts for every
    clause; a clause with no disposition fails the check."""
    id: str
    section_id: str
    start: int
    end: int
    text: str

    def to_json(self) -> dict:
        return {"id": self.id, "section_id": self.section_id,
                "start": self.start, "end": self.end,
                "text": self.text}

    @staticmethod
    def from_json(d: dict) -> "SourceClause":
        return SourceClause(
            id=d["id"], section_id=d["section_id"],
            start=d["start"], end=d["end"], text=d["text"])


@dataclass
class ClauseDisposition:
    """The disposition of one clause. span_ids names the
    evidence spans that ground it. dependency_id names the
    dependency that resolves it. detail carries the
    justification for an exclusion."""
    clause_id: str
    disposition: str
    detail: str = ""
    span_ids: list = field(default_factory=list)
    dependency_id: str = ""

    def to_json(self) -> dict:
        return {"clause_id": self.clause_id,
                "disposition": self.disposition,
                "detail": self.detail,
                "span_ids": list(self.span_ids),
                "dependency_id": self.dependency_id}

    @staticmethod
    def from_json(d: dict) -> "ClauseDisposition":
        return ClauseDisposition(
            clause_id=d["clause_id"],
            disposition=d["disposition"],
            detail=d.get("detail", ""),
            span_ids=list(d.get("span_ids", [])),
            dependency_id=d.get("dependency_id", ""))


@dataclass
class Quantity:
    """One quantity the interpretation uses. span_id names
    the evidence span that carries the number in the source.
    A quantity with no span is unsupported, and the
    completeness check says so."""
    name: str
    value: str
    unit: str
    span_id: str = ""

    def to_json(self) -> dict:
        return {"name": self.name, "value": self.value,
                "unit": self.unit, "span_id": self.span_id}

    @staticmethod
    def from_json(d: dict) -> "Quantity":
        return Quantity(name=d["name"], value=d["value"],
                        unit=d["unit"],
                        span_id=d.get("span_id", ""))


@dataclass
class Dependency:
    """One declared dependency of the interpretation on
    something outside the primary text. status is the bundle
    author's declaration: "resolved" only when target_text
    carries the target under the standard in
    semantica.dependencies.target_text_defect (real content,
    no placeholder, and equality with the target section's
    text where the bundle carries that section). The
    dependency analysis recomputes the effective status and
    can downgrade a declaration to circular, conflicting,
    or unresolved."""
    id: str
    from_id: str
    target: str
    kind: str
    reference_form: str
    status: str = "unresolved"
    version: str = ""
    effective_date: str = ""
    target_text: str = ""
    note: str = ""
    material: bool = True

    def to_json(self) -> dict:
        return {"id": self.id, "from_id": self.from_id,
                "target": self.target, "kind": self.kind,
                "reference_form": self.reference_form,
                "status": self.status, "version": self.version,
                "effective_date": self.effective_date,
                "target_text": self.target_text,
                "note": self.note, "material": self.material}

    @staticmethod
    def from_json(d: dict) -> "Dependency":
        return Dependency(
            id=d["id"], from_id=d["from_id"],
            target=d["target"], kind=d["kind"],
            reference_form=d["reference_form"],
            status=d.get("status", "unresolved"),
            version=d.get("version", ""),
            effective_date=d.get("effective_date", ""),
            target_text=d.get("target_text", ""),
            note=d.get("note", ""),
            material=d.get("material", True))


@dataclass
class CompetingReading:
    """One competing reading of the same source, as an
    expression over the bundle domain. origin_kind states
    what sort of premise the reading rests on."""
    id: str
    name: str
    expression: Expr
    origin_kind: str
    note: str = ""

    def to_json(self) -> dict:
        return {"id": self.id, "name": self.name,
                "expression": self.expression.to_json(),
                "origin_kind": self.origin_kind,
                "note": self.note}

    @staticmethod
    def from_json(d: dict) -> "CompetingReading":
        return CompetingReading(
            id=d["id"], name=d["name"],
            expression=Expr.from_json(d["expression"]),
            origin_kind=d["origin_kind"],
            note=d.get("note", ""))


@dataclass
class CanonEntry:
    id: str
    name: str

    def to_json(self) -> dict:
        return {"id": self.id, "name": self.name}

    @staticmethod
    def from_json(d: dict) -> "CanonEntry":
        return CanonEntry(id=d["id"], name=d["name"])


@dataclass
class InterpretationBundle:
    interpretation_id: str
    source_document: str
    source_version: str
    jurisdiction: str
    effective_date: str
    sections: list
    evidence_spans: list
    clauses: list
    dispositions: list
    semantic_expression: Expr
    domain: Domain
    premises: list = field(default_factory=list)
    quantities: list = field(default_factory=list)
    units: dict = field(default_factory=dict)
    modality: str = ""
    grounding_rules: list = field(default_factory=list)
    opaque_predicates: list = field(default_factory=list)
    definitions: list = field(default_factory=list)
    dependencies: list = field(default_factory=list)
    interpretive_canons: list = field(default_factory=list)
    authority_graph: object = None    # AuthorityGraph | None
    competing_interpretations: list = field(default_factory=list)
    provenance: list = field(default_factory=list)
    review_status: str = "declared"
    verification_scope: str = "local-condition"
    schema_version: str = SCHEMA_VERSION
    # The source_hash the loaded JSON stated, when the bundle
    # came from JSON. The validator compares it against the
    # hash recomputed from the carried texts, so a bundle
    # whose sections were edited after hashing fails.
    stated_source_hash: str = ""

    # -- derived views ------------------------------------------------
    def section(self, section_id: str) -> BundleSection:
        for s in self.sections:
            if s.id == section_id:
                return s
        raise KeyError(section_id)

    def primary_section(self) -> BundleSection:
        for s in self.sections:
            if s.role == "primary":
                return s
        return self.sections[0]

    def source_hash(self) -> str:
        payload = [{"id": s.id, "text": s.text}
                   for s in self.sections]
        return sha256_text(json.dumps(payload, sort_keys=True))

    def exception_ids(self) -> list:
        return [d.id for d in self.dependencies
                if d.kind == "exception"]

    def cross_reference_ids(self) -> list:
        return [d.id for d in self.dependencies
                if d.kind != "exception"]

    def unresolved_dependency_ids(self) -> list:
        return [d.id for d in self.dependencies
                if d.status == "unresolved"]

    def assumption_premises(self) -> list:
        return [p for p in self.premises
                if p.kind == "user-supplied assumption"]

    # -- serialization --------------------------------------------------
    def to_json(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "interpretation_id": self.interpretation_id,
            "source_document": self.source_document,
            "source_version": self.source_version,
            "jurisdiction": self.jurisdiction,
            "effective_date": self.effective_date,
            "source_hash": self.source_hash(),
            "sections": [s.to_json() for s in self.sections],
            "evidence_spans": [s.to_json()
                               for s in self.evidence_spans],
            "clauses": [c.to_json() for c in self.clauses],
            "dispositions": [d.to_json()
                             for d in self.dispositions],
            "semantic_expression":
                self.semantic_expression.to_json(),
            "quantities": [q.to_json() for q in self.quantities],
            "units": dict(self.units),
            "domain": self.domain.to_json(),
            "modality": self.modality,
            "premises": [p.to_json() for p in self.premises],
            "assumptions": [p.to_json()
                            for p in self.assumption_premises()],
            "grounding_rules": list(self.grounding_rules),
            "opaque_predicates": list(self.opaque_predicates),
            "definitions": [b.to_json()
                            for b in self.definitions],
            "dependencies": [d.to_json()
                             for d in self.dependencies],
            "exceptions": self.exception_ids(),
            "cross_references": self.cross_reference_ids(),
            "interpretive_canons": [c.to_json()
                                    for c in
                                    self.interpretive_canons],
            "authority_graph": (self.authority_graph.to_json()
                                if self.authority_graph
                                else None),
            "competing_interpretations":
                [r.to_json()
                 for r in self.competing_interpretations],
            "unresolved_dependencies":
                self.unresolved_dependency_ids(),
            "provenance": [dict(link)
                           for link in self.provenance],
            "review_status": self.review_status,
            "verification_scope": self.verification_scope,
        }

    @staticmethod
    def from_json(d: dict) -> "InterpretationBundle":
        return InterpretationBundle(
            interpretation_id=d["interpretation_id"],
            source_document=d["source_document"],
            source_version=d["source_version"],
            jurisdiction=d["jurisdiction"],
            effective_date=d["effective_date"],
            sections=[BundleSection.from_json(s)
                      for s in d["sections"]],
            evidence_spans=[EvidenceSpan.from_json(s)
                            for s in d["evidence_spans"]],
            clauses=[SourceClause.from_json(c)
                     for c in d["clauses"]],
            dispositions=[ClauseDisposition.from_json(x)
                          for x in d["dispositions"]],
            semantic_expression=Expr.from_json(
                d["semantic_expression"]),
            domain=Domain.from_json(d["domain"]),
            premises=[Premise.from_json(p)
                      for p in d.get("premises", [])],
            quantities=[Quantity.from_json(q)
                        for q in d.get("quantities", [])],
            units=dict(d.get("units", {})),
            modality=d.get("modality", ""),
            grounding_rules=list(d.get("grounding_rules", [])),
            opaque_predicates=list(
                d.get("opaque_predicates", [])),
            definitions=[DefinitionBinding.from_json(b)
                         for b in d.get("definitions", [])],
            dependencies=[Dependency.from_json(x)
                          for x in d.get("dependencies", [])],
            interpretive_canons=[CanonEntry.from_json(c)
                                 for c in d.get(
                                     "interpretive_canons", [])],
            authority_graph=(AuthorityGraph.from_json(
                d["authority_graph"])
                if d.get("authority_graph") else None),
            competing_interpretations=[
                CompetingReading.from_json(r)
                for r in d.get("competing_interpretations", [])],
            provenance=[dict(link)
                        for link in d.get("provenance", [])],
            review_status=d.get("review_status", "declared"),
            verification_scope=d.get("verification_scope",
                                     "local-condition"),
            schema_version=d.get("schema_version",
                                 SCHEMA_VERSION),
            stated_source_hash=d.get("source_hash", ""))


def bundle_hash(bundle: InterpretationBundle) -> str:
    """SHA-256 of the bundle's canonical JSON. Two bundles
    with the same hash carry the same interpretation."""
    return sha256_text(json.dumps(bundle.to_json(),
                                  sort_keys=True))


def validate_bundle(bundle: InterpretationBundle) -> list:
    """Structural validation of one bundle. Returns a list of
    problems; an empty list means the bundle is well formed.
    Coverage, dependency and completeness judgements live in
    their own modules; this validator checks the schema, the
    kinds, the hashes and the references between items."""
    problems = []
    d = bundle.to_json()
    for name in REQUIRED_FIELDS:
        if name not in d:
            problems.append(f"missing required field: {name}")
    if bundle.schema_version != SCHEMA_VERSION:
        problems.append(
            f"unknown schema version: {bundle.schema_version!r}")
    if not bundle.interpretation_id:
        problems.append("interpretation_id is empty")
    if not bundle.sections:
        problems.append("the bundle carries no source sections")
        return problems
    if bundle.stated_source_hash and \
            bundle.stated_source_hash != bundle.source_hash():
        problems.append("source_hash does not match the "
                        "carried section texts")
    section_ids = [s.id for s in bundle.sections]
    if len(section_ids) != len(set(section_ids)):
        problems.append("duplicate section ids")
    sections = {s.id: s for s in bundle.sections}

    span_ids = set()
    for span in bundle.evidence_spans:
        if span.id in span_ids:
            problems.append(f"duplicate evidence span id: "
                            f"{span.id}")
        span_ids.add(span.id)
        if span.kind not in PREMISE_KINDS:
            problems.append(
                f"evidence span {span.id} carries unknown "
                f"kind {span.kind!r}")
        section = sections.get(span.section_id)
        if section is None:
            problems.append(
                f"evidence span {span.id} names unknown "
                f"section {span.section_id!r}")
        else:
            for p in validate_spans(section.text, [
                    {"start": span.start, "end": span.end,
                     "text": span.text}]):
                problems.append(f"evidence span {span.id}: {p}")

    clause_ids = set()
    for clause in bundle.clauses:
        if clause.id in clause_ids:
            problems.append(f"duplicate clause id: {clause.id}")
        clause_ids.add(clause.id)
        section = sections.get(clause.section_id)
        if section is None:
            problems.append(
                f"clause {clause.id} names unknown section "
                f"{clause.section_id!r}")
        else:
            for p in validate_spans(section.text, [
                    {"start": clause.start, "end": clause.end,
                     "text": clause.text}]):
                problems.append(f"clause {clause.id}: {p}")

    premise_ids = set()
    for premise in bundle.premises:
        if premise.id in premise_ids:
            problems.append(f"duplicate premise id: "
                            f"{premise.id}")
        premise_ids.add(premise.id)
        if not premise.kind:
            problems.append(
                f"premise {premise.id} carries no kind")
        elif premise.kind not in PREMISE_KINDS:
            problems.append(
                f"premise {premise.id} carries unknown kind "
                f"{premise.kind!r}")
    for q in bundle.quantities:
        if q.unit != bundle.units.get(q.name):
            problems.append(
                f"quantity {q.name} unit {q.unit!r} disagrees "
                f"with the units map")
        try:
            Fraction(q.value)
        except (ValueError, ZeroDivisionError):
            problems.append(
                f"quantity {q.name} value {q.value!r} is not "
                "an exact rational")

    for disp in bundle.dispositions:
        if disp.disposition not in DISPOSITIONS:
            problems.append(
                f"disposition for clause {disp.clause_id} "
                f"carries unknown disposition "
                f"{disp.disposition!r}")
        if disp.clause_id not in clause_ids:
            problems.append(
                f"disposition names unknown clause "
                f"{disp.clause_id}")
        for sid in disp.span_ids:
            if sid not in span_ids:
                problems.append(
                    f"disposition for clause {disp.clause_id} "
                    f"names unknown span {sid}")

    dep_ids = set()
    for dep in bundle.dependencies:
        if dep.id in dep_ids:
            problems.append(f"duplicate dependency id: "
                            f"{dep.id}")
        dep_ids.add(dep.id)
        if dep.kind not in DEPENDENCY_KINDS:
            problems.append(
                f"dependency {dep.id} carries unknown kind "
                f"{dep.kind!r}")
        if dep.reference_form not in REFERENCE_FORMS:
            problems.append(
                f"dependency {dep.id} carries unknown "
                f"reference form {dep.reference_form!r}")
        if dep.status not in ("resolved", "unresolved"):
            problems.append(
                f"dependency {dep.id} carries unknown status "
                f"{dep.status!r}")
        if dep.status == "resolved":
            defect = target_text_defect(bundle, dep)
            if defect is not None:
                problems.append(
                    f"dependency {dep.id} declares resolved "
                    f"but {defect}")
    for name, ids in (("exceptions", d["exceptions"]),
                      ("cross_references",
                       d["cross_references"]),
                      ("unresolved_dependencies",
                       d["unresolved_dependencies"])):
        for i in ids:
            if i not in dep_ids:
                problems.append(f"{name} names unknown "
                                f"dependency {i}")

    for reading in bundle.competing_interpretations:
        if reading.origin_kind not in PREMISE_KINDS:
            problems.append(
                f"competing reading {reading.id} carries "
                f"unknown origin kind "
                f"{reading.origin_kind!r}")

    expr_vars = bundle.semantic_expression.variables()
    for var in sorted(expr_vars):
        if var not in bundle.domain.variables:
            problems.append(
                f"expression variable {var} has no declared "
                "domain")
    if bundle.verification_scope not in SCOPES:
        problems.append(
            f"unknown verification scope: "
            f"{bundle.verification_scope!r}")
    return problems


def validate_bundle_data(d: dict) -> list:
    """Validation of a bundle as raw JSON data, before any
    object is built. This layer catches what object
    construction would silently repair: a required field
    absent from the file, a premise entry with no kind, an
    assumptions field that disagrees with the premises."""
    problems = []
    if not isinstance(d, dict):
        return ["bundle data is not a JSON object"]
    for name in REQUIRED_FIELDS:
        if name not in d:
            problems.append(f"missing required field: {name}")
    premises = d.get("premises", [])
    for p in premises:
        if not p.get("kind"):
            problems.append(
                f"premise {p.get('id', '?')} carries no kind")
    derived = [p.get("id") for p in premises
               if p.get("kind") == "user-supplied assumption"]
    stated = [p.get("id") for p in d.get("assumptions", [])]
    if stated != derived:
        problems.append("the assumptions field does not match "
                        "the premises of kind user-supplied "
                        "assumption")
    for s in d.get("evidence_spans", []):
        if not s.get("kind"):
            problems.append(
                f"evidence span {s.get('id', '?')} carries "
                "no kind")
    return problems
