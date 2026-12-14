# Phase 1 Gap Register — Semantica Universal Integration Layer

The 12 gaps from the review, re-grounded in the actual tree at `7f2e804`.
Severity: Critical blocks the invariant (no downstream project may require a
Semantica modification for its own domain logic); High blocks adoption;
Medium degrades it. Phase numbers refer to the mission in
`~/workspace/semantica-universal-mission/MISSION.md`, Part I.

## Gap 1 — Native Lake integration

- Current state: No root `lakefile.lean`, no root `lean-toolchain`, no
  importable `Semantica` Lean library. LawLib has no lakefile at all and
  `lake build` in `lean/LawLib/` errors with "no configuration file"
  (BASELINE.md). The exporter is an exe package (`semantica_export`), not a
  library. Nothing in the repo can be written as `import Semantica`.
- Severity: Critical.
- Proposed fix: Root Lake package exposing `Semantica.Core`,
  `Semantica.Lean`, `Semantica.Evidence`, `Semantica.Verification`,
  `Semantica.Adapters`; LawLib becomes an optional separate package.
- Owner phase: Phase 2 (native Lean integration).
- Acceptance test: A fresh external Lake project adds Semantica as a
  dependency and `import Semantica` builds, without importing LawLib.

## Gap 2 — Lean project and dependency resolution (workspace-aware bridge)

- Current state: `tools/lean_bridge.py:178-196` copies the target and its
  sibling files into a temp dir with a generated dependency-free lakefile;
  `LEAN_PATH` points at the temp build (`:204`); module name is derived
  from the file stem (`:175-177`). Imports of Mathlib, LawLib, or any
  non-sibling module cannot resolve. Host lockfile, namespaces, and
  transitive dependencies are ignored.
- Severity: Critical.
- Proposed fix: Workspace-aware bridge on the exporter's existing
  `--module` mode (`lean/export/Main.lean:460`): resolve the declaration
  inside the consumer's own Lake workspace and record workspace revision,
  module, fully qualified name, toolchain, and lockfile.
- Owner phase: Phase 2.
- Acceptance test: Check a declaration in a project importing Mathlib and
  a local multi-file library, with no file copying; the certificate names
  the same declaration the consumer builds.

## Gap 3 — Public SDK and extension interfaces

- Current state: `semantica/__init__.py` is 5 lines, version only.
  Consumers must import internals (`semantica.kernel`, `semantica.parser`,
  `semantica.sir`) whose stability nothing promises. The CLI is the only
  other surface.
- Severity: Critical.
- Proposed fix: PROPOSED `semantica.api` with a small stable surface
  (open project, discover declarations, register binding, verify, replay,
  report), typed results, stable errors, JSON Schemas, versioned protocol.
- Owner phase: Phase 3 (public SDK and extension protocol).
- Acceptance test: The documented quickstart example runs against an
  installed wheel using only `semantica.api` imports.

## Gap 4 — Domain and language plugin system

- Current state: No plugin system exists. Grounding rules are a dict
  literal in `grounding.py:51` tried in hardcoded order
  (`grounding.py:462-509`); French is a hardcoded special case
  (`grounding.py:453`); phrase maps are Python literal modules inside the
  core package; readings load from one hardcoded directory
  (`readings.py:25-27`). The spec's `rulepacks.py` does not exist; rule
  data under `rules/` is read only from repo-relative paths.
- Severity: Critical (this gap is the invariant itself).
- Proposed fix: Extension protocol with explicit project-config
  registration: SourceProvider, GroundingProvider, SemanticTypeAdapter,
  InterpretationPolicy, AuthorityProvider, DependencyResolver,
  VerificationBackend, Reporter. Plugins propose interpretations,
  evidence, and proof artifacts; only the trusted core issues VERIFIED.
- Owner phase: Phase 3.
- Acceptance test: Consumer D, the unseen extension challenge: an agent
  with only public docs integrates a new domain with zero Semantica diff.

## Gap 5 — Interpretation-to-Lean binding

- Current state: No binding concept exists. The bridge takes a source
  text and calls `interpret_source(source)` directly
  (`lean_bridge.py:110,233`); the reference interpretation always comes
  from the built-in grounding. No semantic annotation, no external
  registration manifest, no declaration registry, no stable semantic IDs.
- Severity: Critical.
- Proposed fix: Versioned binding protocol (fields in
  ARCHITECTURE_SPEC.md): external manifest as the default, optional
  `@[semantic]`-style Lean annotation for hand-written projects, both
  feeding one registry. Annotations register; they never certify.
- Owner phase: Phase 2 (registration mechanism) with Phase 3 (protocol).
- Acceptance test: A generated project registers 3 declarations by
  manifest alone, edits no generated file, and `check --all` finds them.

## Gap 6 — Unified certificate protocol

- Current state: One certificate format in `certificate.py`, strong on
  source hashing and independent re-verification (`certificate.py:461`),
  but it records no Lean declaration identity, workspace revision,
  toolchain, lockfile, adapter, or verification route; bilingual and
  temporal records are bolted-on record types (`certificate.py:404,428`).
  The spec's `lean_certificate.py` and `tools/verify_lean_certificate.py`
  do not exist.
- Severity: Critical.
- Proposed fix: Versioned certificate envelope referencing the existing
  bundle and certificate hashes, adding declaration identity, dependency
  fingerprints, route, adapter, toolchain, and the 13 independent
  dimensions (ARCHITECTURE_SPEC.md). Backward-compatible migration for
  existing certificates.
- Owner phase: Phase 4 (unified verification protocol).
- Acceptance test: Altering the source, the declaration, or a transitive
  dependency each makes replay report the certificate stale or invalid,
  with the changed dimension named.

## Gap 7 — Custom Lean type adapters

- Current state: No adapter concept. SIR supports its own types only;
  the Lean kernel mirror covers the integer fragment and explicitly has
  no division (`lean/SemanticaKernel.lean` header). A project type like
  a `Taxpayer` structure or an inductive `ResidencyStatus` has no route
  in except rewriting it in SIR.
- Severity: High.
- Proposed fix: Proof-carrying SemanticTypeAdapters: an adapter declares
  its encoding, preserved properties, omitted information, and domain
  restrictions, with a Lean proof of preservation checked by the trusted
  path. Partial encodings certify only what they preserve.
- Owner phase: Phase 3 (interface) and Phase 4 (routes B and C).
- Acceptance test: A consumer integrates a custom structure and a custom
  inductive type with no Semantica core change; a deliberately unsound
  adapter is rejected.

## Gap 8 — Toolchain compatibility

- Current state: Exporter pins v4.36.0 in its toolchain file,
  `lean_bridge.py:129`, and a hardcoded elan path (`:157-159`). CI and
  Lean Canadian Law pin v4.23.0. No compatibility matrix exists, and the
  bridge silently forces v4.36.0 on every consumer file.
- Severity: Critical for the Canadian Law integration; High generally.
- Proposed fix: Build the Lean backend with the host project's toolchain;
  publish a machine-readable compatibility matrix; initially test v4.23.0
  and v4.36.0; unsupported toolchains fail explicitly; certificates record
  the exact toolchain and do not transfer status across versions.
- Owner phase: Phase 2.
- Acceptance test: The same binding verifies under both pinned
  toolchains in CI, and a certificate issued under one is marked
  toolchain-mismatched, not verified, under the other.

## Gap 9 — Portable distribution and packaging

- Current state: `pyproject.toml` packages only `semantica*`; runtime
  data lives in `rules/` and is loaded by repo-relative path
  (`readings.py:25-27`); the Lean bridge and exporter live in `tools/`
  and `lean/` and are located relative to the checkout
  (`lean_bridge.py:125`). An installed wheel does not have checkout
  capabilities. No wheel or sdist test exists in CI.
- Severity: High.
- Proposed fix: Package all runtime resources, resolve them through
  package resource APIs, keep research data optional, and test the built
  wheel and sdist in a clean directory outside the checkout in CI.
- Owner phase: Phase 3 (packaging workstream).
- Acceptance test: In a clean environment with no checkout, the installed
  package runs the full quickstart, including readings and the Lean
  bridge, with identical results.

## Gap 10 — Incremental verification and caching

- Current state: Certificates pin source and span hashes, a good seed,
  but there is no project-level dependency graph, no content-addressed
  cache, and no changed-only checking. The CLI has no `--changed` mode.
- Severity: High at Canadian Law scale (hundreds of thousands of
  sections); Medium for small projects.
- Proposed fix: Content-addressed verification cache keyed on hashes of
  source, interpretation, declaration, transitive dependencies, adapter
  versions, policy, engine, and toolchain; targeted and transitive
  invalidation; `check --changed`.
- Owner phase: Phase 5 workstream after the Canadian Law pilot design
  (Part I incremental-verification item).
- Acceptance test: Changing one statutory threshold invalidates only its
  dependent certificates; changing a shared evaluator invalidates all of
  its dependents; unrelated certificates are reused and cache hits still
  pass integrity checks.

## Gap 11 — Cross-project semantic dependencies

- Current state: Dependencies exist inside one project only:
  `definitions.py` bindings, `priority.py` edges, `context.py` bundles.
  No portable semantic identifier scheme, no versioned cross-repo
  resolution, no distinction between "reference retrieved" and "semantic
  effect formalized" across repositories.
- Severity: Medium now, High for the registry vision.
- Proposed fix: Published identifier specification (URN-style, versioned
  artifacts), a DependencyResolver protocol with explicit resolution
  levels: identified, retrieved, meaning declared, formally linked,
  independently verified, unresolved.
- Owner phase: Later Part I phase (cross-repository registry, P2 in the
  review roadmap).
- Acceptance test: A consumer resolves a dependency hosted in a second
  repository at a pinned version; a version bump marks dependent
  certificates stale.

## Gap 12 — CI and developer experience

- Current state: CLI has demo, init, interpret, check, explain, verify,
  challenge (`cli.py:303-357`) with JSON-friendly output, a good base.
  But `init` scaffolds only a demo pair (`cli.py:275-296`); there is no
  `doctor`, `discover`, `check --changed`, `report`, no reusable GitHub
  Action for consumers, and no extension conformance suite. Semantica's
  own CI (`.github/workflows/ci.yml`, `verify-certificates.yml`) tests
  only Semantica itself.
- Severity: High.
- Proposed fix: Project workflow commands on the public SDK, a reusable
  pinned GitHub Action, and the four-consumer conformance suite
  (law, Mathlib, science, unseen extension).
- Owner phase: Final Part I phase (developer experience) plus the
  conformance gate before any Part II work.
- Acceptance test: A new user goes from install to a first verified
  check on their own existing declaration in under 5 minutes following
  only the quickstart; the conformance suite passes with zero upstream
  diff.

## Ranking by evidence strength

1. Gap 4, plugin system: the invariant fails today in the most direct
   way; new domains require editing `grounding.py` and the phrase maps.
2. Gap 2, workspace bridge: proven by the temp-copy code path; blocks
   every real multi-file project.
3. Gap 1, Lake integration: proven by the LawLib `lake build` error and
   the missing root package.
4. Gap 8, toolchain: three hardcoded v4.36.0 pins against the reference
   consumer's v4.23.0.
5. Gap 3, public SDK: a 5-line `__init__.py` is the whole stability
   promise today.
