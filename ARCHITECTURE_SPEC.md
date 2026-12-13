# Architecture Spec — Semantica Universal Integration Layer (PROPOSED)

Status: Phase 1 design document. Every API, command, package name, and
schema in this document is PROPOSED. None of it exists at commit `7f2e804`
except where a section explicitly says "exists today". Do not cite this
spec as implemented behavior.

Invariant: no downstream project requires a modification to Semantica to
introduce its own domain-specific semantic logic. A defect in the
verification engine is an upstream fix; a new domain requirement is an
extension.

## Six layers

```
External projects        Lean Canadian Law · Mathlib projects · contracts · science
Semantica SDK            Lean API · Python API · CLI · CI            (PROPOSED)
Lean Bridge              Workspace discovery, declaration export, proof generation
Domain Plugins           Readers, grounding, type adapters, authority (extensions)
Evidence Layer           Sources, provenance, interpretations, dependencies
Verification Backends    Lean proofs, finite enumeration, SMT
Semantica Core           Typed semantics, formal claims, verification
                         protocol, certificate validation
```

Rules:

- The core contains no jurisdiction, language, or domain logic. Extensions
  depend on the core; the core never depends on an extension.
- LawLib is optional. A physics project never imports Canadian statutory
  interpretation machinery.
- The CLI is a consumer of the public SDK, not a separate implementation.

## Package table (all PROPOSED)

| Package | Responsibility | Exists today? |
| --- | --- | --- |
| `Semantica.Core` (Lean) + `semantica` core modules | Typed SIR, formal claims, kernel decision procedure, non-vacuity, certificate validation | Partially: `sir.py`, `kernel.py`, `lean/SemanticaKernel.lean`, unpackaged |
| `Semantica.Lean` (Lean) + workspace bridge | Declaration registration and discovery, workspace-aware export, proof identity, replay | Partially: `lean/export/` exe and the temp-project bridge |
| `Semantica.Evidence` | Versioned sources, spans, interpretation bundles, provenance, dependency graphs, review records | Partially: `certificate.py`, `context.py`, `readings.py`, `definitions.py` |
| `Semantica.Verification` | The three routes, backend protocol, verdict computation | Partially: enumeration kernel, SMT backend, proofcheck |
| `Semantica.Adapters` | Adapter interfaces and proof-carrying adapter machinery | No |
| `semantica.api` (Python SDK) | Stable public Python surface | No |
| `LawLib` (Lean, optional) | Reusable legal primitives | Files exist; not a package |
| Canadian reference pack | Canadian statutes, canons, authorities, bilingual readings, as an ordinary extension consuming the public protocol | No: today this logic lives inside the core package (`grounding.py`, phrase maps, `rules/`) |

Target layout (PROPOSED, migrate gradually, keep one repository):

```
semantica/
├── lakefile.lean            (PROPOSED)
├── lean-toolchain           (PROPOSED)
├── Semantica/  Core/ Lean/ Evidence/ Verification/ Adapters/
├── semantica/  api/ core/ workspace/ plugins/ certificates/ cli/
├── packages/LawLib/
├── plugins/canadian-law/
├── schemas/  conformance/  integrations/  research/  benchmarks/
```

## Extension protocol (all interfaces PROPOSED)

| Interface | Supplies | Must never do |
| --- | --- | --- |
| `SourceProvider` | Versioned source documents, IDs, hashes, language, revisions, effective dates, evidence spans; local snapshots for offline replay | Require live access at verification time |
| `GroundingProvider` | Candidate interpretations with evidence, declared assumptions, unresolved questions, own provenance | Issue a verdict |
| `SemanticTypeAdapter` | Encoding of project types into semantic representations, preserved properties, omitted information, domain restrictions, preservation proof | Claim preservation it does not prove |
| `InterpretationPolicy` | Named, versioned interpretation principles, applicability, priority and conflict handling | Silently resolve competing readings |
| `AuthorityProvider` | Authority material and relationships for its domain | Assume a legal hierarchy in the core |
| `DependencyResolver` | Resolution of semantic references to pinned versioned artifacts, with resolution level | Count retrieval as semantic resolution |
| `VerificationBackend` | Proof evidence, a counterexample, or an operational failure for an explicit obligation | Bypass the trusted verifier |
| `Reporter` | Application-specific views of result artifacts | Alter a certificate or upgrade a status |

Trust rule, non-negotiable: a plugin proposes; the trusted verification
path disposes. No extension return value can manufacture a VERIFIED
result. Extensions are registered explicitly in project configuration
with a unique ID, version, protocol compatibility declaration, declared
capabilities, dependency requirements, artifact fingerprint, and
configuration schema. No implicit global registries, no automatic
execution of unknown extensions, no name collisions between extensions
in one workspace.

## Three verification routes (PROPOSED as one protocol)

- Route A, automatic extraction: the workspace bridge exports a
  supported Lean declaration into SIR through genuine elaboration; the
  formal relationship between declaration and export is generated and
  verified. Unsupported constructs are refused and named, never
  approximated. Exists today in restricted form (temp-project bridge).
- Route B, proof-carrying adapters: the consumer supplies a typed
  mapping from its native types to a supported representation plus a
  Lean proof of preservation. The obligation names the actual downstream
  declaration and the actual reference representation; a proof about a
  wrapper does not count. Lossy mappings certify only the preserved
  property.
- Route C, native Lean semantic proofs: the consumer states the
  reference interpretation as a Lean proposition connecting it to the
  existing declaration and supplies a proof. The verifier independently
  constructs the exact expected theorem statement; arbitrary theorem
  names, arbitrary propositions, and proofs of `True` are rejected.
  This route covers definitions beyond the SIR fragment.

All routes preserve the line between formal correspondence and
natural-language correctness. Formal equivalence never claims the
interpretation is the legally or scientifically correct one.

## Binding protocol (PROPOSED)

A binding links an existing declaration to an intended interpretation.
Fields:

- Stable semantic identifier
- Project identifier and revision
- Lean module and fully qualified declaration
- Source identifiers and revisions, with content hashes
- Interpretation bundle identifier
- Formal reference representation
- Explicit mapping from source concepts to formal variables
- Domain and assumptions
- Adapter identifier (route B) or native theorem identity (route C)
- Verification route (A, B, or C)
- Applicable dependencies
- Expected verification scope

Relationships may be one-to-one, one-to-many, or many-to-one between
source fragments and declarations. Two registration mechanisms produce
the same registry: an external manifest (default; the only route for
generated projects, which must not need edits) and an optional Lean
annotation (PROPOSED syntax `@[semantic "<id>"]`). Registration is
metadata, never evidence of correctness.

## Certificate envelope (PROPOSED)

Versioned envelope referencing existing artifact hashes rather than
replacing existing formats. Fields:

- Schema and protocol versions
- Engine revision
- Lean toolchain (exact)
- Consumer project revision
- Formal declaration identity and fingerprint
- Transitive dependency fingerprints
- Source artifact hashes
- Interpretation bundle hash
- Declared assumptions and domain restrictions
- Grounding provider and adapter identities and versions
- Verification backend and route
- Proof artifacts and axiom report
- Counterexample, when the verdict is REFUTED
- Scope of the verified claim
- Remaining trust obligations

13 independent verification dimensions, each reported separately and
never collapsed into one unconditional label:

1. Source integrity
2. Source evidence integrity
3. Interpretation provenance
4. Declared source coverage
5. Formal declaration identity
6. Adapter or translation correctness
7. Formal correspondence
8. Domain restrictions and assumptions
9. Non-vacuity
10. Dependency closure
11. Competing interpretation status
12. Independent review status
13. Verification freshness

States: VERIFIED, REFUTED, AMBIGUOUS, INCONSISTENT, INSUFFICIENT,
UNSUPPORTED (the six that exist today, `kernel.py:29-30`), plus
not-checked, stale, and operational-error tracked as separate
non-verdict states. An execution failure is never a semantic conclusion.
Finite-domain results and universally quantified Lean proofs are
distinguished in the envelope.

Integrity rules carried over and extended: existing axiom restrictions
stay (no `sorry`, no `sorryAx`, no unauthorized custom axioms);
the verifier independently establishes that the checked proof proves
the intended statement; offline replay requires the complete pinned
input set, and a hash alone is reported as insufficient for replay when
contents are absent.

## Toolchain compatibility plan (PROPOSED)

- Publish a machine-readable compatibility matrix (PROPOSED file:
  `schemas/toolchain-compatibility.json`).
- Build the Lean backend with the host project's toolchain; never force
  a global version.
- Initial tested rows: Lean v4.23.0 (Canadian Law, current CI) and
  v4.36.0 (current exporter). Add rows only when automated tests pass.
- Version-specific backend builds where one build cannot serve both.
- Unsupported toolchains fail explicitly with the supported set named.
- Certificates record the toolchain; replay under a different toolchain
  reports a mismatch dimension, never an inherited VERIFIED.

## Packaging plan (PROPOSED)

- One repository, one Python package `semantica`, one Lean package
  `Semantica`, one versioned protocol; Python, Lean, and protocol
  versions released together and pinned by consumers.
- Package all runtime resources (`rules/` data or its successor layout)
  inside the distribution and resolve them through package resource
  APIs; remove every checkout-relative path (`readings.py:25-27`,
  `lean_bridge.py:125` are the known offenders).
- Benchmarks, research datasets, and demo sites are optional downloads.
- CI builds the wheel and sdist and runs the quickstart and the test
  suite against the installed artifacts in a directory outside the
  checkout.
- Document install, upgrade, rollback, and version pinning for both
  `pip install semantica` and the pinned Lake dependency route.

## Incremental verification (PROPOSED)

Content-addressed cache keyed on hashes of source, interpretation,
declaration, transitive dependencies, adapter versions, policy, engine
version, and toolchain. A change invalidates only dependent
certificates. Support batch, targeted, and changed-only runs,
deterministic ordering, resource limits, and resumable runs. Cache hits
never skip integrity checks.

## Security model (PROPOSED)

Lean compilation and executable extensions run code. Untrusted projects
are built in isolation: restricted filesystem, no ambient credentials,
restricted network, resource limits, timeouts reported as operational
errors. Only explicitly approved extensions load. Adversarial tests
must cover certificate forgery, altered proof statements, unauthorized
axioms, modified dependencies, misleading adapters, invalid assumptions,
and malicious extension output.

## Migration constraints

- All 316 baseline tests keep passing; existing guarantees in
  `docs/GUARANTEES.md` keep their original scope.
- Existing certificate formats remain verifiable, or ship an explicit
  migration.
- Canadian reference behavior keeps working, re-expressed as an
  ordinary extension; if a Canadian behavior cannot be expressed
  through the public protocol, that is a protocol defect to fix in the
  protocol, not a special case in the core.
- No phase may widen a claim to make an integration pass.
