# Phase 1 Module Audit — Semantica at 7f2e804

Classification key: core / lean-integration / evidence / verification-backend /
public-sdk / domain-extension / research.

Evidence is `file:line` at commit `7f2e804`. "Spec-named, missing" rows record
components the review assumed exist but do not; see BASELINE.md.

## Python package `semantica/`

| Module | Class | Findings |
| --- | --- | --- |
| `sir.py` (435 lines) | core | Typed SIR: `Expr`, `Domain`, exact `Fraction` arithmetic. Refuses unknown operators/modalities and unbound variables (`sir.py:60,112,146`). Date domains capped at 4000 days (`sir.py:421`). No repo paths, no domain assumptions. Cleanest core candidate. |
| `kernel.py` (417) | core + verification-backend | Pure equivalence/ambiguity checks over finite domains. Six states defined at `kernel.py:29-30`: VERIFIED, REFUTED, AMBIGUOUS, INCONSISTENT, INSUFFICIENT, UNSUPPORTED. Imports `Interpretation` from `grounding` (`kernel.py:26`): the core decision procedure depends on the grounding layer's type, a coupling the target architecture should invert. |
| `grounding.py` (509) | domain-extension (acting as core) | Hardcoded English grounding rules G1-G4 plus French G3 (`_ground_g3fr`, `grounding.py:453`); rule registry is a module-level dict literal `RULES` (`grounding.py:51`). `interpret_source` tries rules in a fixed hardcoded order (`grounding.py:462-509`). No registration interface: adding a language or domain means editing this file. This is the single biggest invariant violation. |
| `compositional.py` (1117) | domain-extension (acting as core) | Largest module. Imports phrase maps as module constants (`compositional.py:43-50`) and the readings registry (`compositional.py:343`). Contains Canadian statute-specific pattern comments and cases (e.g. `compositional.py:907`). Grounding behavior is compiled in, not plugged in. |
| `phrase_maps.py` + `phrase_maps_extra_a/b/c.py`, `phrase_maps_extra_d1/d2/d3.py` (1698 lines total) | domain-extension | Declared phrase-to-predicate data as Python literals, heavily Canadian-statute-specific (EI, FDA section references at `phrase_maps_extra_d3.py:171-179`). Data in form, but shipped as code inside the core package, so it cannot be versioned or replaced by a downstream project. |
| `readings.py` (48) | evidence | Competing-readings registry loader. Hardcoded repo-relative path: `_registry_dir()` returns `Path(__file__).parent.parent / "rules" / "readings"` (`readings.py:25-27`), outside the installed package. Global mutable cache `_CACHE` (`readings.py:22`). Breaks under `pip install` (gap 9). |
| `canons.py` (331) | domain-extension | Canons of construction (legal interpretation principles) as declared rules; canon packs live in `rules/canons/*.yaml` (bilingual-shared-meaning, expressio-unius, strict-penal-construction, etc.), referenced at `canons.py:18`. Legal-domain logic inside the core package. |
| `authority.py` (220) | evidence + domain-extension | `AuthorityGraph`: court tiers, precedent windows. The tier model is common-law specific; the mission requires authority to be domain-supplied, not assumed hierarchical-legal. |
| `priority.py` (107) | domain-extension | "Subject to / notwithstanding / despite" header parsing: statutory drafting conventions compiled into the package. |
| `definitions.py` (106) | evidence | Statutory definition bindings with Act/Part/section scope. The scope model is legislation-shaped. |
| `context.py` (192) | evidence | `StatutoryContext` bundles: verbatim sections, URIs, hashes that ride into certificates. Good evidence infrastructure, legislation-shaped naming and assumptions. |
| `agency.py` (62), `rizzo.py` (83) | domain-extension / research | One case baked into the package: Rizzo & Rizzo Shoes (SCC 1998) vocabulary and data. `agency.py:7` cross-references `lean/LawLib/Agency.lean` by repo-relative path in a comment. Reference-case data should be an extension or fixture, not package code. |
| `certificate.py` (793) | evidence + verification-backend | The only certificate system. `build_certificate` (`certificate.py:317`) hashes the source (`certificate.py:347`), pins grounding provenance, and `verify_certificate` (`certificate.py:461`) re-runs grounding and re-checks independently, including bilingual records (`certificate.py:404`) and temporal records (`certificate.py:428`). No Lean declaration identity, no workspace/toolchain/lockfile fields, no adapter identity: the envelope the mission specifies does not exist yet. Certificate production calls `interpret_source` directly, so certificates are coupled to the built-in grounding. |
| `parser.py` (373) | core | Parses candidate expressions and Lean-style `def ... :=` text. Textual, fragment-limited by design. |
| `smt.py` (241) | verification-backend | SMT backend (z3/cvc5) for large domains. Imports kernel internals including private `_split_modal` (`smt.py:22`): backend reaches into core privates, no backend interface. |
| `proofcheck.py` (219) | verification-backend | Second-solver cross-check for SMT VERIFIED verdicts; requires cvc5 agreement before VERIFIED stands. Sound design, hardcoded two-solver policy, no pluggable backend protocol. |
| `cli.py` (362) | public-sdk (de facto) | Commands: demo, init, interpret, check, explain, verify, challenge (`cli.py:303-357`). `init` only writes a demo source/model pair (`cli.py:275-296`); no project discovery, no `--changed`, no binding registry. This CLI plus direct module imports are the entire public surface. |
| `__init__.py` (5) | public-sdk | Only `__version__ = "0.1.0"` (`__init__.py:5`). No stable API. See BASELINE claim (b). |

## Spec-named Python modules: missing

`bundle.py`, `provenance.py`, `completeness.py`, `dependencies.py`,
`sensitivity.py`, `lean_certificate.py`, `sir_lean.py`, `rulepacks.py` do not
exist. Their functions are distributed as follows: interpretation bundles and
provenance inside `grounding.py` + `certificate.py` + `context.py`; dependency
tracking inside `definitions.py` + `priority.py` + certificate pins; rule
packs as data under `rules/` (YAML canons, JSON readings,
`rules/arith-formulas.yaml`, `rules/case-splits.yaml`).

## Tools

| File | Class | Findings |
| --- | --- | --- |
| `tools/lean_bridge.py` (245) | lean-integration | Two paths: textual slicing (`check_lean_model`) and elaboration (`check_lean_model_elaborated`). Elaboration path copies target plus sibling `.lean` files into a temp dir with a generated lakefile (`lean_bridge.py:178-196`), forces toolchain v4.36.0 (`lean_bridge.py:129`, `:157-159` hardcodes the elan toolchain directory path), sets `LEAN_PATH` to the temp build (`:204`), invokes the exporter with `--module` (`:206`). No host workspace, no dependency resolution, no fully qualified declaration identity beyond a stem-derived module name (`:175-177`). Mutates `sys.path` with the repo root (`:35`). |
| `tools/verify_lean_certificate.py` | missing | Does not exist. Verification is `semantica/certificate.py:461` via the CLI. |
| `tools/smt_crosscheck.py` | verification-backend (tooling) | Standalone SMT-vs-kernel cross-check run in CI. Also `sys.path`-relative (`:24`). |

## Lean tree

| Component | Class | Findings |
| --- | --- | --- |
| `lean/SemanticaKernel.lean` (343) | core | Lean mirror of the Python kernel's decision procedure over the integer fragment, with soundness theorems. Header states the known divergence plainly: Python terms are exact rationals, the mirror has no division constructor. No Lake package, no toolchain file: nothing defines how it is built or imported. |
| `lean/export/` (`Main.lean`, `lakefile.lean`, `lean-toolchain` v4.36.0) | lean-integration | Real elaboration exporter; `--module <Module> <definition>` mode at `Main.lean:460-462` uses `Lean.importModules`. This is the seed of the workspace-aware bridge, but today the bridge only ever points it at a synthetic temp project. Package name is `semantica_export`, an exe, not an importable library. |
| `lean/LawLib/` (12 files) | domain-extension | Canadian legal primitives (CA, Canons, Deontic, Money, Priority, Bilingual, Agency, Authority, Defeasible, Definitions, Invalidation, Time). No `lakefile.lean`, no `lean-toolchain`, no imports between files beyond Init (e.g. `CA.lean` header: "No imports beyond Init"). Not buildable or consumable as a package at this commit. Optional in the target architecture; currently it is not even separable, because it cannot be built at all. |

## Packaging and docs

| File | Class | Findings |
| --- | --- | --- |
| `pyproject.toml` | public-sdk / packaging | Version 0.1.0, zero runtime deps, packages limited to `semantica*`. Runtime resources outside the package: `rules/` (read at runtime by `readings.py`), `tools/`, `lean/`, `examples/`. A wheel install cannot reproduce checkout behavior (gap 9). |
| `docs/GUARANTEES.md` | evidence (spec) | Guarantee register exists and is honest: 6 design theorems plus 15 invariants, explicitly "not yet machine-checked proofs about the kernel". Phase 1 baseline for the guarantee-preservation requirement. |
| `docs/JURISDICTIONS.md` | missing | Does not exist. There is no extension guide at all at this commit. |
| `docs/TRUST_BOUNDARY.md` | missing | Trust discussion is spread across `docs/GUARANTEES.md`, `docs/SCOPE.md`, and module docstrings. No single trust boundary document. |
| `docs/SUPPORT_MATRIX.md` | missing | Support limits are stated per-module (SIR fragment, kernel header, exporter UNSUPPORTED behavior), not in one matrix. |
| `docs/KNOWN_LIMITATIONS.md` | missing | `docs/SCOPE.md` and `docs/RESEARCH.md` carry parts of this. |

## Cross-cutting findings

- Hardcoded repo-relative paths: `readings.py:25-27` (runtime data outside
  the package), `lean_bridge.py:35,125` (repo root and exporter dir),
  `smt_crosscheck.py:24`, hardcoded elan toolchain path
  `lean_bridge.py:157-159`.
- Global registries and state: `grounding.RULES` dict literal
  (`grounding.py:51`), `_THRESHOLD_MAP` and `_CLAUSES` in `grounding.py`,
  phrase-map module constants imported by `compositional.py:43-50`,
  `readings._CACHE` global (`readings.py:22`). None accepts registration.
- Canadian and language assumptions in the core package: French grounding
  rule (`grounding.py:453`), bilingual records (`certificate.py:404`),
  Canadian canons packs (`rules/canons/`), Rizzo case modules, EI/FDA
  phrase maps. English is the default path; French is a special case in
  code, not a language plugin.
- Toolchain assumptions: exporter pinned to v4.36.0 in three places
  (toolchain file, `lean_bridge.py:129`, elan path `:157-159`); CI and
  Canadian Law on v4.23.0; no compatibility matrix anywhere.
- Circular and upward dependencies: `kernel.py:26` depends on `grounding`
  (core on domain layer); `certificate.py:22-23` depends on `grounding` and
  `kernel`; `smt.py:22` imports a private kernel function; `cli.py` imports
  across all layers. No layering is enforced.
- What is genuinely reusable as-is: `sir.py`, the decision core of
  `kernel.py`, `parser.py`, the hash and replay discipline of
  `certificate.py`, and the exporter in `lean/export/`.
