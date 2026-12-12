"""Multi-provision statutory context bundles.

Grounding reads one provision at a time. Some questions are
only decidable against the surrounding statute: an exclusion
list in a sibling section, a construction directive in an
interpretation act. A StatutoryContext bundles those sections
as declared data: every section carries its verbatim text and
its source URI, every section is hashed, and the hashes ride
inside any certificate built with the context, so offline
verification re-validates each sibling span against the text
the certificate itself carries. Nothing here interprets
anything; the bundle is premises, named and pinned.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from .sir import Expr


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _expr_hash(expr) -> str:
    return hashlib.sha256(json.dumps(
        expr.to_json(), sort_keys=True).encode("utf-8")).hexdigest()


@dataclass
class ContextSection:
    id: str            # e.g. "esa-s40-3"
    text: str          # verbatim statutory text
    uri: str           # official source
    role: str          # primary | exclusions | remedial_directive | sibling

    def to_json(self) -> dict:
        return {"id": self.id, "text": self.text, "uri": self.uri,
                "role": self.role, "sha256": _hash(self.text)}

    @staticmethod
    def from_json(d: dict) -> "ContextSection":
        return ContextSection(id=d["id"], text=d["text"],
                              uri=d["uri"], role=d["role"])


@dataclass
class StatutoryContext:
    """A primary provision plus the sibling sections a reading
    of it depends on. exclusions_declared is the set of enum
    labels the exclusion sections name as not covered; it is
    derived from the sibling texts by the caller's declared
    mapping and recorded here as data, never guessed."""
    primary: ContextSection
    siblings: list = field(default_factory=list)
    exclusions_declared: frozenset = frozenset()
    pinned_hashes: dict = field(default_factory=dict)
    # Declared scope predicates over the case domain, used by
    # the canons: the protected scope (the coverage class the
    # statute protects), the excluded scope (what the sibling
    # exclusions carve out), and the scheme scope (the scope
    # the Act's scheme assigns the disputed term). Each is an
    # Expr, serialized with the bundle and hashed like a
    # section.
    protected_scope: object = None    # Expr | None
    excluded_scope: object = None     # Expr | None
    scheme_scope: object = None       # Expr | None
    # What kind of document this bundle belongs to:
    # "statute" for a StatutoryContext, "contract" for a
    # DocumentContext. The guarantees do not depend on it;
    # it records what the primary text is.
    kind: str = "statute"
    # Declared definition bindings (semantica.definitions
    # .DefinitionBinding): terms the document defines, each
    # with its applicability scope. Serialized with the
    # bundle and hashed like a section, so a tampered
    # definition fails validation.
    definitions: list = field(default_factory=list)

    def sections(self) -> list:
        return [self.primary, *self.siblings]

    def section(self, section_id: str) -> ContextSection:
        for s in self.sections():
            if s.id == section_id:
                return s
        raise KeyError(section_id)

    def _scopes(self) -> dict:
        return {"protected": self.protected_scope,
                "excluded": self.excluded_scope,
                "scheme": self.scheme_scope}

    def hashes(self) -> dict:
        """section id -> sha256 of its verbatim text, plus
        scope:<name> -> sha256 of each declared scope
        predicate's canonical JSON."""
        out = {s.id: _hash(s.text) for s in self.sections()}
        for name, expr in self._scopes().items():
            if expr is not None:
                out[f"scope:{name}"] = _expr_hash(expr)
        for b in self.definitions:
            key = (f"definition:{b.term}@{b.scope}"
                   f":{b.scope_id}")
            out[key] = _hash(b.canonical())
        return out

    def to_json(self) -> dict:
        return {
            "kind": self.kind,
            "primary": self.primary.to_json(),
            "siblings": [s.to_json() for s in self.siblings],
            "exclusions_declared": sorted(self.exclusions_declared),
            "scopes": {name: (expr.to_json() if expr is not None
                              else None)
                       for name, expr in self._scopes().items()},
            "definitions": [b.to_json()
                            for b in self.definitions],
            "context_hashes": self.hashes(),
        }

    @staticmethod
    def from_json(d: dict) -> "StatutoryContext":
        from .definitions import DefinitionBinding
        scopes = d.get("scopes", {})
        def _expr(name):
            raw = scopes.get(name)
            return Expr.from_json(raw) if raw is not None else None
        return StatutoryContext(
            primary=ContextSection.from_json(d["primary"]),
            siblings=[ContextSection.from_json(s)
                      for s in d["siblings"]],
            exclusions_declared=frozenset(
                d.get("exclusions_declared", [])),
            pinned_hashes=dict(d.get("context_hashes", {})),
            protected_scope=_expr("protected"),
            excluded_scope=_expr("excluded"),
            scheme_scope=_expr("scheme"),
            kind=d.get("kind", "statute"),
            definitions=[DefinitionBinding.from_json(b)
                         for b in d.get("definitions", [])])

    def validation_problems(self) -> list:
        """Recompute every hash from the carried texts and
        compare with the hashes pinned alongside them (in a
        certificate, the pinned map sits inside the integrity
        hash). A tampered sibling, one word changed, fails
        here."""
        problems = []
        if not self.pinned_hashes:
            return problems
        current = self.hashes()
        for sid, pinned in self.pinned_hashes.items():
            if current.get(sid) != pinned:
                problems.append(
                    f"context section {sid} text does not match "
                    "its pinned hash")
        for sid in current:
            if sid not in self.pinned_hashes:
                problems.append(
                    f"context section {sid} carries no pinned hash")
        return problems


def context_from_json(d: dict) -> StatutoryContext:
    return StatutoryContext.from_json(d)


@dataclass
class DocumentContext(StatutoryContext):
    """A context bundle for a non-statutory document: a
    contract clause as the primary section, the surrounding
    circumstances (the factual matrix) as siblings, and the
    same scope predicates and hash guarantees as a statutory
    bundle. Interpretation of private agreements runs on the
    same machinery; only the kind differs."""

    kind: str = "contract"

    @staticmethod
    def from_json(d: dict) -> "DocumentContext":
        base = StatutoryContext.from_json(d)
        return DocumentContext(
            primary=base.primary, siblings=base.siblings,
            exclusions_declared=base.exclusions_declared,
            pinned_hashes=base.pinned_hashes,
            protected_scope=base.protected_scope,
            excluded_scope=base.excluded_scope,
            scheme_scope=base.scheme_scope, kind="contract",
            definitions=base.definitions)
