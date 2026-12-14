"""Cross-project semantic registry (Gap 11, Phase 5).

A semantic dependency that lives in another project is named by a
URN-style identifier:

    urn:semantica:<project>:<semantic-id>@<revision>

A consumer resolves a URN against a LOCAL PINNED SNAPSHOT of the
provider project: a directory with a ``snapshot.json`` manifest and
one artifact file per published semantic id. No network access is
involved and no live provider is consulted at verification time.

Resolution is a ladder, and the rungs are kept distinct:

- ``identified``: the URN parses and names an entry in the snapshot
  manifest. Nothing has been read yet.
- ``retrieved``: the artifact file exists in the snapshot and its
  SHA-256 matches the manifest. Retrieval alone is NOT semantic
  resolution: ``verified`` is False at this rung.
- ``meaning_declared``: the artifact declares a reference
  representation (the provider's declared meaning).
- ``formally_linked``: the artifact names the provider's Lean
  module and declaration, so the meaning is tied to a formal
  declaration identity.
- ``independently_verified``: the artifact carries a certificate
  envelope whose exact Lean statement and binding were rechecked
  using a separately supplied trusted project.
  Only this rung sets ``verified`` to True.
- ``unresolved``: the URN does not parse, names no snapshot entry,
  or its artifact fails its hash check.

A snapshot whose revision differs from the revision pinned in the
URN makes the dependency STALE: resolution reports the pinned and
current revisions and never silently substitutes the newer one.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

REGISTRY_PROTOCOL = "semantica-registry/1"
URN_PREFIX = "urn:semantica:"

RESOLUTION_LEVELS = (
    "unresolved", "identified", "retrieved", "meaning_declared",
    "formally_linked", "independently_verified",
)

_URN_RE = re.compile(
    r"^urn:semantica:(?P<project>[A-Za-z0-9][A-Za-z0-9._-]*):"
    r"(?P<semantic_id>[A-Za-z0-9][A-Za-z0-9._-]*)@"
    r"(?P<revision>[A-Za-z0-9][A-Za-z0-9._-]*)$")


class RegistryError(ValueError):
    """A URN or snapshot violates the registry protocol."""


def make_urn(project: str, semantic_id: str, revision: str) -> str:
    urn = f"{URN_PREFIX}{project}:{semantic_id}@{revision}"
    if not _URN_RE.match(urn):
        raise RegistryError(f"cannot form a valid semantic URN from "
                            f"project={project!r} id={semantic_id!r} "
                            f"revision={revision!r}")
    return urn


def parse_urn(urn: str) -> dict:
    """Parse a semantic URN. Raises RegistryError when malformed."""
    if not isinstance(urn, str):
        raise RegistryError(f"semantic URN must be a string, got "
                            f"{type(urn).__name__}")
    m = _URN_RE.match(urn)
    if not m:
        raise RegistryError(
            f"malformed semantic URN {urn!r}; expected "
            "urn:semantica:<project>:<semantic-id>@<revision>")
    return {"project": m.group("project"),
            "semantic_id": m.group("semantic_id"),
            "revision": m.group("revision")}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_snapshot(snapshot_dir) -> dict:
    """Load and validate a pinned snapshot manifest."""
    root = Path(snapshot_dir)
    manifest_path = root / "snapshot.json"
    if not manifest_path.exists():
        raise RegistryError(f"no snapshot manifest at {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise RegistryError("snapshot manifest must be an object")
    if manifest.get("protocol") != REGISTRY_PROTOCOL:
        raise RegistryError(
            f"snapshot protocol is {manifest.get('protocol')!r}, "
            f"expected {REGISTRY_PROTOCOL!r}")
    for key in ("project", "revision", "artifacts"):
        if key not in manifest:
            raise RegistryError(f"snapshot manifest is missing {key!r}")
    ids = set()
    if not isinstance(manifest["artifacts"], list):
        raise RegistryError("expected an artifact list")
    for entry in manifest["artifacts"]:
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str)
                                                  for k in ("semantic_id", "file", "sha256")):
            raise RegistryError("malformed snapshot entry")
        sid = entry["semantic_id"]
        make_urn(manifest["project"], sid, manifest["revision"])
        if sid in ids or entry["file"] != sid + ".json":
            raise RegistryError("ambiguous artifact identity")
        ids.add(sid)
    return manifest


def write_snapshot(snapshot_dir, *, project: str, revision: str,
                   artifacts: list) -> dict:
    """Write a pinned snapshot. ``artifacts`` is a list of dicts
    with semantic_id, artifact (a JSON-able object written as
    <semantic_id>.json), and optional lean_module / declaration.
    Returns the manifest. Providers publish snapshots; consumers
    only read them."""
    root = Path(snapshot_dir)
    root.mkdir(parents=True, exist_ok=True)
    entries = []
    for artifact in artifacts:
        semantic_id = artifact["semantic_id"]
        make_urn(project, semantic_id, revision)
        if any(entry["semantic_id"] == semantic_id for entry in entries):
            raise RegistryError("duplicate snapshot identity")
        payload = artifact["artifact"]
        path = root / (semantic_id + ".json")
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False)
                        + "\n", encoding="utf-8")
        entries.append({
            "semantic_id": semantic_id,
            "file": path.name,
            "sha256": _sha256_file(path),
            "lean_module": artifact.get("lean_module"),
            "declaration": artifact.get("declaration"),
        })
    manifest = {"protocol": REGISTRY_PROTOCOL, "project": project,
                "revision": revision, "artifacts": entries}
    (root / "snapshot.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    return manifest


def resolve_dependency(urn: str, snapshot_dir, *, trusted_project=None, trusted_dependencies=None) -> dict:
    """Resolve one URN against a local pinned snapshot.

    Returns a dict with the achieved ``level`` (one of
    RESOLUTION_LEVELS), ``verified`` (True only at the
    independently_verified rung), the pinned and snapshot
    revisions, a ``stale`` flag, and ``reasons``. Retrieval alone
    never sets ``verified``.
    """
    from .project import replay_binding
    result = {"urn": urn, "level": "unresolved", "verified": False,
              "stale": False, "pinned_revision": None,
              "snapshot_revision": None, "reasons": []}
    try:
        parsed = parse_urn(urn)
    except RegistryError as exc:
        result["reasons"].append(str(exc))
        return result
    result["pinned_revision"] = parsed["revision"]
    root = Path(snapshot_dir)
    try:
        manifest = load_snapshot(root)
    except (RegistryError, json.JSONDecodeError) as exc:
        result["reasons"].append(f"snapshot cannot be loaded: {exc}")
        return result
    result["snapshot_revision"] = manifest["revision"]
    if manifest["project"] != parsed["project"]:
        result["reasons"].append(
            f"snapshot is for project {manifest['project']!r}, the "
            f"URN names {parsed['project']!r}")
        return result
    if manifest["revision"] != parsed["revision"]:
        result["stale"] = True
        result["reasons"].append(
            f"stale: URN pins revision {parsed['revision']!r} but "
            f"the snapshot is revision {manifest['revision']!r}; "
            "the newer revision is not substituted")
        return result
    entry = next((a for a in manifest["artifacts"]
                  if a["semantic_id"] == parsed["semantic_id"]), None)
    if entry is None:
        result["reasons"].append(
            f"no artifact for semantic id {parsed['semantic_id']!r} "
            f"in snapshot {parsed['project']}@{manifest['revision']}")
        return result
    result["level"] = "identified"
    result["reasons"].append("URN names an entry in the pinned snapshot")
    artifact_path = root / entry["file"]
    if not artifact_path.is_file() or artifact_path.is_symlink():
        result["reasons"].append(f"artifact file missing: {entry['file']}")
        return result
    if _sha256_file(artifact_path) != entry["sha256"]:
        result["level"] = "unresolved"
        result["reasons"].append(
            "artifact hash does not match the snapshot manifest; "
            "the artifact is not trusted as retrieved")
        return result
    result["level"] = "retrieved"
    result["reasons"].append(
        "artifact retrieved from the local snapshot and its hash "
        "matches; retrieval alone is not semantic resolution")
    try:
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        result["reasons"].append(f"artifact is not valid JSON: {exc}")
        return result
    if not isinstance(artifact, dict) or not artifact.get("reference_representation"):
        result["reasons"].append(
            "artifact declares no reference representation; its "
            "meaning is not declared")
        return result
    result["level"] = "meaning_declared"
    result["reasons"].append("artifact declares a reference representation")
    if not (entry.get("lean_module") and entry.get("declaration")):
        result["reasons"].append(
            "artifact is not tied to a Lean module and declaration; "
            "it is not formally linked")
        return result
    result["level"] = "formally_linked"
    result["reasons"].append(
        f"artifact is formally linked to {entry['lean_module']} "
        f"declaration {entry['declaration']}")
    envelope = artifact.get("envelope")
    if not isinstance(envelope, dict) or envelope.get("state") != "VERIFIED":
        result["reasons"].append("a positive proof record is required")
        return result
    binding = envelope.get("binding")
    subject = {"semantic_id": parsed["semantic_id"], "project_id": parsed["project"],
               "project_revision": parsed["revision"], "lean_module": entry["lean_module"],
               "declaration": entry["declaration"],
               "reference_representation": artifact["reference_representation"]}
    if not isinstance(binding, dict) or any(binding.get(k) != v for k, v in subject.items()):
        result["reasons"].append("snapshot subject does not match proof binding")
        return result
    if trusted_project is None:
        result["reasons"].append("independent proof replay needs an explicit trusted project")
        return result
    ok, problems = replay_binding(trusted_project, envelope,
                                  trusted_dependencies=trusted_dependencies)
    if not ok:
        result["reasons"].append(
            "certificate envelope does not replay: " + "; ".join(problems))
        return result
    result["level"] = "independently_verified"
    result["verified"] = True
    result["verified_statement"] = envelope["scope"]
    result["envelope_id"] = envelope["envelope_id"]
    result["reasons"].append(
        "certificate envelope replays cleanly; the dependency is "
        "independently verified at its declared scope")
    return result


def check_dependency_freshness(urn: str, snapshot_dir) -> dict:
    """Staleness check for one URN against a snapshot directory:
    fresh only when the snapshot project and revision match the
    URN's pin and the named artifact's hash still matches."""
    result = resolve_dependency(urn, snapshot_dir)
    if result["stale"]:
        return {"status": "stale",
                "changed": ["snapshot_revision"],
                "pinned_revision": result["pinned_revision"],
                "snapshot_revision": result["snapshot_revision"]}
    if result["level"] == "unresolved":
        return {"status": "stale", "changed": ["unresolved"],
                "pinned_revision": result["pinned_revision"],
                "snapshot_revision": result["snapshot_revision"]}
    return {"status": "fresh", "changed": [],
            "pinned_revision": result["pinned_revision"],
            "snapshot_revision": result["snapshot_revision"]}


class SnapshotResolver:
    """A DependencyResolver (semantica.extensions protocol) backed
    by one local pinned snapshot directory."""

    def __init__(self, snapshot_dir, *, trusted_project=None):
        self.snapshot_dir = Path(snapshot_dir)
        self.trusted_project = trusted_project

    def resolve(self, reference: str) -> dict:
        return resolve_dependency(reference, self.snapshot_dir, trusted_project=self.trusted_project)


__all__ = [
    "REGISTRY_PROTOCOL", "URN_PREFIX", "RESOLUTION_LEVELS",
    "RegistryError", "make_urn", "parse_urn", "load_snapshot",
    "write_snapshot", "resolve_dependency",
    "check_dependency_freshness", "SnapshotResolver",
]
