# Phase 1 Baseline — Semantica Universal Integration Layer

Recorded 2026-12-13, branch `steward/universal-phase1-audit`, clone of
`~/workspace/semantica` (local). No files in the source repo were touched.

## Starting point

- Starting commit: `7f2e804` — "Priority links, definition scope, the bundle
  validator, and Copthorne audited"
- Repository: richardsondx/semantica (local clone)

## Lean toolchains found

| Location | Toolchain |
| --- | --- |
| Repo root | No `lean-toolchain`, no root `lakefile.lean` or `lakefile.toml` |
| `lean/export/lean-toolchain` | `leanprover/lean4:v4.36.0` |
| `lean/LawLib/` | No `lean-toolchain`, no `lakefile.lean`, no `lakefile.toml` (12 loose `.lean` files) |
| `lean/SemanticaKernel.lean` | No toolchain file of its own; standalone file under `lean/` |
| `~/workspace/lean-canadian-law/lean-toolchain` | `leanprover/lean4:v4.23.0` |
| CI (`.github/workflows/ci.yml`) | Installs `leanprover/lean4:v4.23.0` via elan |
| `tools/lean_bridge.py:129` | Hardcodes `_EXPORT_TOOLCHAIN = "leanprover/lean4:v4.36.0"` |

Toolchains installed locally (elan): v4.23.0, v4.32.0, v4.36.0.

The toolchain split in the review is real: the exporter path pins v4.36.0,
Canadian Law and CI pin v4.23.0, and nothing at the repo root reconciles them.

## Python and dependencies

- Python: 3.12.3 (system); CI matrix tests 3.10, 3.11, 3.12
- `pyproject.toml`: package `semantica`, version `0.1.0`,
  `requires-python = ">=3.10"`, build backend setuptools>=68
- Runtime dependencies: none (`dependencies = []`)
- Optional `smt`: `z3-solver>=4.12`, `cvc5>=1.0`
- Optional `dev`: `z3-solver>=4.12`, `cvc5>=1.0`, `hypothesis>=6`
- CLI entry point: `semantica = "semantica.cli:main"`
- Package discovery: `[tool.setuptools.packages.find] include = ["semantica*"]`
  only. `tools/`, `lean/`, `rules/`, `examples/` are outside the installed
  package (see GAP_REGISTER gap 9).
- Test config: `[tool.pytest.ini_options] testpaths = ["tests"]`

## Test baseline

Command (matches CI in `.github/workflows/ci.yml`, plus local venv for the
dev extras):

```
python -m pytest -q
```

Environment: Python 3.12.3 venv with pytest 9.2.0, z3-solver, cvc5,
hypothesis installed; Lean v4.23.0/v4.36.0 toolchains present via elan.

Result, verbatim:

```
316 passed in 447.64s (0:07:27)
```

- Passed: 316
- Failed: 0
- Pre-existing failures: none at this commit, in this environment.
- Failures introduced by Phase 1: none. Phase 1 adds documents only.

## Lean build check

- LawLib: `lake build` in `lean/LawLib/` fails immediately:
  `error: [root]: no configuration file with a supported extension:
  .../lean/LawLib/lakefile.lean .../lean/LawLib/lakefile.toml`.
  LawLib is not a Lake package at this commit, so there is nothing to build.
  This is direct evidence for gap 1, not a test failure.
- Exporter (`lean/export/`): has `lakefile.lean` and builds on demand through
  `tools/lean_bridge.py` (`_ensure_exporter`); the Python suite's Lean bridge
  tests passed, which exercised it.
- Full standalone Lean build of `lean/SemanticaKernel.lean`: not run as a
  separate step; it has no Lake project. Recorded as not run, reason: no
  package or toolchain file defines how it is meant to be built.

## Two load-bearing claims from the review, checked

### (a) lean_bridge.py temp copy and LawLib special case: PARTIALLY TRUE

- TRUE, temp copy: `tools/lean_bridge.py:178-196`,
  `check_lean_model_elaborated` copies the target file and every sibling
  `.lean` file into a `tempfile.TemporaryDirectory()`, writes a generated
  `lakefile.lean` and `lean-toolchain` there, runs `lake build`, and sets
  `LEAN_PATH` to the temp project's build lib (`tools/lean_bridge.py:204`).
  The host project's own Lake workspace is never used.
- DIFFERENT from the review: the module name is derived from the target
  file's stem (`tools/lean_bridge.py:175-177`), not a fixed `Subject.lean`.
  No file or module named `Subject` exists in `tools/`, `semantica/`, or
  `lean/export/` at this commit.
- FALSE at this commit: there is no LawLib special case in
  `tools/lean_bridge.py`. The only LawLib mention in the Python tree is a
  comment in `semantica/agency.py:7`. A file importing LawLib or Mathlib
  would fail in the temp project, because only sibling files are copied and
  no dependencies are declared in the generated lakefile.
- Also FALSE at this commit: `tools/verify_lean_certificate.py` does not
  exist. Independent certificate verification lives in the package itself:
  `semantica/certificate.py:461` `verify_certificate`, exposed as
  `semantica verify` (`semantica/cli.py:144,345`).

### (b) semantica/__init__.py exposes little beyond version: TRUE

`semantica/__init__.py` is 5 lines total: a 3-line docstring and
`__version__ = "0.1.0"` (line 5). No public names are exported.

## Spec-versus-repo divergence found during the audit

The review spec names files that do not exist at commit `7f2e804`:

- Missing Python modules: `semantica/bundle.py`, `semantica/provenance.py`,
  `semantica/completeness.py`, `semantica/dependencies.py`,
  `semantica/sensitivity.py`, `semantica/lean_certificate.py`,
  `semantica/sir_lean.py`, `semantica/rulepacks.py`
- Missing tool: `tools/verify_lean_certificate.py`
- Missing docs: `docs/JURISDICTIONS.md`, `docs/TRUST_BOUNDARY.md`,
  `docs/SUPPORT_MATRIX.md`, `docs/KNOWN_LIMITATIONS.md`
  (present: `docs/GUARANTEES.md`, `docs/SCOPE.md`, `docs/RESEARCH.md`,
  `docs/BENCHMARK_METHOD.md`)
- Missing: `lean/LawLib/lakefile.lean` (the review says LawLib has its own
  Lake configuration; it has none)

Where the spec assumed those components, the audit maps the function to
what actually exists: interpretation and provenance live inside
`semantica/grounding.py`, `semantica/certificate.py`, and
`semantica/readings.py`; rule data lives as YAML/JSON under `rules/`, not
in a `rulepacks.py`. Later phases must plan against the real tree.
