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


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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

    def sections(self) -> list:
        return [self.primary, *self.siblings]

    def section(self, section_id: str) -> ContextSection:
        for s in self.sections():
            if s.id == section_id:
                return s
        raise KeyError(section_id)

    def hashes(self) -> dict:
        """section id -> sha256 of its verbatim text."""
        return {s.id: _hash(s.text) for s in self.sections()}

    def to_json(self) -> dict:
        return {
            "primary": self.primary.to_json(),
            "siblings": [s.to_json() for s in self.siblings],
            "exclusions_declared": sorted(self.exclusions_declared),
            "context_hashes": self.hashes(),
        }

    @staticmethod
    def from_json(d: dict) -> "StatutoryContext":
        return StatutoryContext(
            primary=ContextSection.from_json(d["primary"]),
            siblings=[ContextSection.from_json(s)
                      for s in d["siblings"]],
            exclusions_declared=frozenset(
                d.get("exclusions_declared", [])),
            pinned_hashes=dict(d.get("context_hashes", {})))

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
