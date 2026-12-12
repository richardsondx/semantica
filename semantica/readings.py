"""The competing-readings registry: declared data, not code.

A source whose meaning is genuinely contested gets an entry
in rules/readings/*.json: the exact source text, the finite
domain its readings range over, the readings themselves as
model texts, and which of them is the literal reading (the
one the bare text grounds to). The compositional pipeline
grounds a registered source to its literal reading; the
competing readings enter only as declared competing
interpretations, or through declared context, canons, or
precedent. Adding a case to the registry is adding a data
file; no code changes.
"""
from __future__ import annotations

import json
from pathlib import Path

from .parser import parse_model_text
from .sir import Domain

_CACHE = None


def _registry_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "rules" \
        / "readings"


def load_readings() -> dict:
    """source text -> {"domain": Domain, "readings":
    {name: Expr}, "literal": name, "file": file name}."""
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    out = {}
    for path in sorted(_registry_dir().glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out[data["source"]] = {
            "domain": Domain.from_json(data["domain"]),
            "readings": {name: parse_model_text(text)
                         for name, text
                         in data["readings"].items()},
            "literal": data["literal"],
            "file": path.name,
        }
    _CACHE = out
    return out
