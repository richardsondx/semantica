"""Statutory definition bindings with declared scope.

Acts define terms once ("In this Act, 'vehicle' means ...")
and use them everywhere. A binding only has force inside
its declared applicability boundary: the whole Act, one
Part, or one section. This module keeps bindings as
declared data with an explicit scope, answers which
bindings apply at a given location, and substitutes a
binding's definition for its term inside an expression,
only where the binding applies. Nothing is harvested from
prose; a binding exists because it was declared, and its
canonical form is hashed into the carrying context, so a
tampered definition fails context validation like a
tampered section.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass

from .sir import Expr

SCOPES = ("act", "part", "section")


@dataclass(frozen=True)
class DefinitionBinding:
    """One declared definition: the term, its definition as
    a model expression, and the scope it binds in. scope_id
    names the Part or section for part/section scope and is
    empty for act scope."""
    term: str
    definition: str
    scope: str = "act"
    scope_id: str = ""

    def __post_init__(self):
        if self.scope not in SCOPES:
            raise ValueError(
                f"unknown definition scope: {self.scope!r}")
        if self.scope != "act" and not self.scope_id:
            raise ValueError(
                "a part/section binding needs its scope_id")

    def applies_at(self, part_id: str = "",
                   section_id: str = "") -> bool:
        if self.scope == "act":
            return True
        if self.scope == "part":
            return part_id == self.scope_id
        return section_id == self.scope_id

    def canonical(self) -> str:
        return json.dumps(
            {"term": self.term, "definition": self.definition,
             "scope": self.scope, "scope_id": self.scope_id},
            sort_keys=True)

    def to_json(self) -> dict:
        return {"term": self.term,
                "definition": self.definition,
                "scope": self.scope, "scope_id": self.scope_id}

    @staticmethod
    def from_json(d: dict) -> "DefinitionBinding":
        return DefinitionBinding(
            term=d["term"], definition=d["definition"],
            scope=d.get("scope", "act"),
            scope_id=d.get("scope_id", ""))


def bindings_in_scope(bindings, part_id: str = "",
                      section_id: str = "") -> list:
    """The declared bindings that apply at a location."""
    return [b for b in bindings
            if b.applies_at(part_id, section_id)]


def apply_definitions(expr: Expr, bindings) -> Expr:
    """Substitute each binding's definition for its term.

    A term occurrence is a variable node named by the
    binding's term. The definition text is parsed once per
    binding and deep-copied at each substitution site, so
    the result shares no structure with the parsed form.
    Bindings apply in declaration order; a definition may
    itself use a term an earlier binding defines."""
    from .parser import parse_model_text
    parsed = [(b.term, parse_model_text(b.definition))
              for b in bindings]
    out = expr
    for term, definition in parsed:
        out = _substitute(out, term, definition)
    return out


def _substitute(expr: Expr, term: str, definition: Expr) -> Expr:
    if expr.kind == "var" and expr.var == term:
        return copy.deepcopy(definition)
    if not expr.args:
        return expr
    return Expr(kind=expr.kind, var=expr.var, op=expr.op,
                value=expr.value,
                args=[_substitute(a, term, definition)
                      for a in expr.args])
