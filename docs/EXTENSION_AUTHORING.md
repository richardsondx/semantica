# Extension Authoring Guide

Version 0.2 checks required methods at registration. Register dependencies first, pinned as `id@version`. A backend must supply exactly one matching payload. Evidence is untrusted. See the [provider example](INTEGRITY.md).

Protocol: `semantica-extension/1`. The interfaces live in
`semantica/extensions.py` and ship in the installed package.

An extension supplies data, interpretations, evidence, or proof
artifacts to Semantica. The trusted kernel and certificate code
decide every verdict. An extension has no way to issue a verdict,
and this guide shows the exact shapes an extension returns.

## The eight interfaces

Each interface is a Python protocol class. A class implements an
interface by providing the listed methods with the listed
signatures. Registration checks the descriptor. Method shapes are
checked when Semantica collects the output.

| Interface | Method | Returns |
| --- | --- | --- |
| `SourceProvider` | `fetch(source_id, revision)` | `SourceDocument` |
| `GroundingProvider` | `propose(source)` | `GroundingProposal` |
| `SemanticTypeAdapter` | `declaration()`, `encode(value)` | `AdapterDeclaration`, `Expr` |
| `InterpretationPolicy` | `principles()`, plus `policy_id` and `version` attributes | list of principles |
| `AuthorityProvider` | `authorities_for(source_id)` | list of authority records |
| `DependencyResolver` | `resolve(reference)` | dict with a resolution level |
| `VerificationBackend` | `run(obligation)` | `BackendEvidence` |
| `Reporter` | `render(result)` | string |

## The data types an extension returns

`SourceDocument` is a frozen dataclass with these fields:
`source_id`, `revision`, `text`, `sha256`, and the optional fields
`language`, `effective_from`, and `effective_until`. A source
provider pins a revision and a content hash for every document it
supplies. Verification runs against local snapshots, so a provider
must be able to return the same revision again later.

`GroundingProposal` carries a candidate expression in the field
`expr`, plus `evidence_spans`, `assumptions`, `unresolved`,
`provenance`, and `provider_id`. The type has no verdict field.
Passing a verdict keyword to its constructor raises
`ExtensionError`. Semantica collects proposals through
`collect_grounding_proposal`, which accepts only a
`GroundingProposal` instance.

`AdapterDeclaration` states what a type adapter claims:
`adapter_id`, `preserved`, `omitted`, `restrictions`, and
`proof_reference`. Route B bindings carry the full adapter
declaration. See docs/BINDINGS.md for the binding fields.

`BackendEvidence` has exactly one kind: `proof`,
`counterexample`, or `operational_failure`. It carries the matching
payload in `proof`, `counterexample`, or `failure`, plus
`backend_id`. Semantica collects backend output through
`collect_backend_evidence`. A backend that returns a verdict
string, or a dict with a verdict under a `state`, `verdict`, or
`result` key, is rejected at collection time.

`DependencyResolver.resolve` returns a dict that names one
resolution level: `identified`, `retrieved`, `meaning_declared`,
`formally_linked`, `independently_verified`, or `unresolved`.
Retrieval alone stays at the `retrieved` level. Only
`independently_verified` counts as verified.

## Registration

Registration is explicit. A project creates an
`ExtensionRegistry`, builds an `ExtensionDescriptor`, and calls
`register` once per extension. Semantica has no global registry,
performs no auto-discovery, and runs no extension at import time.

A descriptor carries `id`, `version`, `protocol_version`,
`capabilities`, and the optional fields `dependencies`,
`fingerprint`, and `config_schema`. The `protocol_version` must
equal `semantica-extension/1`. Each capability must come from this
list: `source`, `grounding`, `type_adapter`,
`interpretation_policy`, `authority`, `dependency_resolution`,
`verification_backend`, `reporter`. A duplicate id inside one
registry raises `ExtensionError`.

## A minimal working example

This example registers a source provider and a grounding provider
for a makerspace domain. It follows the shape the conformance
consumers and the Consumer D challenge used. The grounding
provider proposes a declared SIR reference for a training-hours
rule.

```python
import hashlib

from semantica.extensions import (
    ExtensionDescriptor, ExtensionRegistry, GroundingProposal,
    SourceDocument, collect_grounding_proposal)
from semantica.parser import parse_model_text

SOURCE_TEXT = ("A member must complete at least 12 hours of "
               "laser safety training.")


class MakerspaceSourceProvider:
    """SourceProvider: fetch(source_id, revision) -> SourceDocument."""

    def fetch(self, source_id, revision):
        return SourceDocument(
            source_id=source_id,
            revision=revision,
            text=SOURCE_TEXT,
            sha256=hashlib.sha256(
                SOURCE_TEXT.encode("utf-8")).hexdigest(),
            language="en")


class MakerspaceGroundingProvider:
    """GroundingProvider: propose(source) -> GroundingProposal."""

    def propose(self, source):
        return GroundingProposal(
            expr=parse_model_text("hours >= 12"),
            evidence_spans=[SOURCE_TEXT],
            assumptions=[],
            unresolved=[],
            provenance="makerspace training policy, declared SIR",
            provider_id="makerspace-grounding")


registry = ExtensionRegistry()
registry.register(
    ExtensionDescriptor(
        id="makerspace-source-provider", version="1",
        protocol_version="semantica-extension/1",
        capabilities=("source",)),
    MakerspaceSourceProvider())
registry.register(
    ExtensionDescriptor(
        id="makerspace-grounding", version="1",
        protocol_version="semantica-extension/1",
        capabilities=("grounding",)),
    MakerspaceGroundingProvider())

provider = registry.get("makerspace-source-provider")
document = provider.fetch("laser-training", "1")
grounding = registry.get("makerspace-grounding")
proposal = collect_grounding_proposal(grounding, document)
# proposal.expr is a candidate interpretation. The trusted kernel
# decides whether any formalization matches it.
```

## Rules for extension authors

- Declare every capability the extension uses, and only those.
- Pin source revisions and content hashes. A later run must be
  able to replay against the same source.
- State adapter limits inside `AdapterDeclaration`: what the
  adapter preserves, what it omits, and where it applies.
- Return `operational_failure` evidence when a backend cannot
  run. An operational failure is a run problem. Semantica records
  it apart from every semantic state.
- Publish the extension from your own repository, under your own
  name. A domain extension needs no change to Semantica. If the
  protocol cannot express your domain, file the gap as an issue
  with a minimal example.
