> Historical 0.1 record. Version 0.2 supersedes the earlier proof, cache and registry guarantees. See [migration and current limits](docs/INTEGRITY.md). No new protocol freeze is claimed.

# Protocol Freeze — Semantica Universal Integration

## Addendum, merge onto current main

On Dec 13, 2026 the universal integration branch was merged
with current main (`dd7d1e3b11fdce95d6d339b035be3ead8ce166e9`,
the Prompts 1 to 7 programme) on branch
`steward/universal-merge`. Three files conflicted: `.gitignore`
(both sides' entries kept), `README.md` (the universal frame
kept, current main's factual updates and sections folded in),
and `lean/export/Main.lean` (the programme track's comparison
dispatch and axiom reporting kept; the exporter's v4.23.0
portability restored where the merged code had lost it: `Rat`
matched by name in `paramKind`, and the axioms substring test
written with `splitOn`). One universal test expectation moved
with main: Nat parameters now report kind `nat`, as the typed
proof path on main expects, and the workspace bridge passes
that kind through unchanged.

Full suite on the merged tree: **2021 passed, 0 failed**
(collected total 2021, README synced). Root Lake package
builds. Freeze spot checks rerun on the merged tree: the SDK
forgery test, the extension protocol tests, the route B and C
tests, and the CLI doctor all pass. Protocol versions are
unchanged. The freeze holds on the merged tree.

## Addendum, defect fix: route B/C verdict classification

The Part II consumer (Lean Canadian Law) found a defect,
recorded in its `semantic/reports/protocol-gaps.md` as gap 1:
routes B and C (`semantica/leanproof.py`, protocol
`semantica-leanproof/1`) returned `REFUTED` when a binding's
Lean module did not exist at all. The underlying failure is an
import / object-file-not-found error, which is operational, not
semantic; the workspace bridge returns `operational_error` for
the identical input. An execution failure must never become a
semantic verdict.

The fix (commit `9ac44cc`): the shared route B/C checker now
classifies consumer build failures, module import and
object-file load failures, and unresolved theorem or
declaration names as `operational_error` (state left
`INSUFFICIENT`, the reason naming the failure). A genuine proof
mismatch on a declaration that was found and elaborated still
returns `REFUTED`; the existing false-preservation regression
test pins that. Five regression tests cover the missing-module
route B case, the missing-module route C case, a missing
declaration in an existing module, and the classifier itself.
Full suite at the fix commit: **415 passed, 0 failed** (410 at
the freeze, plus the 5 new tests).

This addendum AMENDS the freeze: the new freeze tip is commit
`9ac44cc` (this file is committed directly on top of it and
changes no code). Protocol versions are unchanged; the change
is a verdict-classification correction, not a protocol change
and not a domain change. Consumer D's blind-challenge result
stands: it never hit this path (its bindings all named modules
that exist), and its zero-diff pass is unaffected. The gap is
closed upstream as a defect fix; the consumer repo was not
touched by this fix.

## Addendum, Phase 7 documentation pass

After this freeze record was written, a documentation pass
changed README.md, PACKAGING.md, and FREEZE.md, and added
docs/EXTENSION_AUTHORING.md and docs/BINDINGS.md. The pass closed
the documentation gaps the Consumer D blind challenge reported.
It changed no protocol, no schema, and no code behavior. The
frozen protocol versions below stand as written.

**Freeze commit:** `37958a6363e633c8c4aeea4e0fc415fd2b0782e1`
(branch `steward/universal-phase1-audit`; this file is committed
directly on top of the freeze commit and changes no code.)

The freeze point is the tip after Phase 6: the two Phase 5
findings fixed, and the v4.23.0 toolchain track merged.

## What the freeze contains

Phase 6 commits on top of the Phase 5 tip (`b06fc5a`):

- `c3d04c7` fix(project): non-verified envelopes never count as
  fresh in check --changed (Phase 5 finding 1)
- `8f7be1a` fix(export): LE.le and LT.lt are not structure
  projections; export ≤ and < symmetrically (Phase 5 finding 2)
- `d4ebe00` merge: v4.23.0 toolchain track (QRat exporter port,
  per-toolchain exporter variants)
- `bc02f6e` docs(readme): sync automated test count to 410
- `37958a6` docs(conformance): record both Phase 5 findings
  fixed in Phase 6

Full suite at the freeze commit: **410 passed, 0 failed**
(410 collected; Phase 5 baseline was 397 passed, 1 skipped).

## Frozen protocol versions

- SDK: `semantica-sdk/1`
- Extension protocol: `semantica-extension/1`
- Binding protocol: `semantica-binding/1`
- Certificate envelope: `semantica-certificate-envelope/1`
- Toolchain matrix: `semantica-toolchains/1`
- Workspace bridge: `semantica-workspace/1`
- Cross-project registry: `semantica-registry/1`

## Tested toolchain set

- `leanprover/lean4:v4.36.0`: tested for the Semantica root
  package, the exporter, and consumer projects.
- `leanprover/lean4:v4.23.0`: tested for consumer projects for
  the Nat/Int/Bool fragment, with the Rat limit named in
  `semantica/toolchains.json` (v4.23.0 has no core `Rat` for
  consumer literals; the exporter carries its own `QRat` and
  builds under both toolchains, and the bridge builds a
  per-toolchain exporter variant because oleans are
  toolchain-specific).
- Every other toolchain: the bridge returns explicit
  `unsupported`, naming the toolchain and the tested set. It
  never substitutes a toolchain silently.

## Conformance results at the freeze

From CONFORMANCE.md (Phase 5, re-verified by the Phase 6 full
suite run):

- Consumer A (legal, lease): 22/22 items passed
- Consumer B (Mathlib, real dependency): 11/11 items passed
- Consumer C (science, dosing spec): 12/12 items passed
- Installed-package smoke (wheel, clean venv, outside the
  checkout): all 8 checks passed
- Reusable GitHub Action: YAML validated, steps dry-run on
  Consumer A
- Both Phase 5 findings (non-verified envelopes counted as
  fresh; the `≤`/`≥` exporter asymmetry) are fixed with
  regression tests, recorded in CONFORMANCE.md

## The freeze rule

From this commit:

- Consumer D (the blind unseen extension challenge) and Part II
  (the Lean Canadian Law integration) may use ONLY the public
  surfaces: the SDK (`semantica.api`), the binding protocol and
  its schema, the extension protocol, the workspace bridge, the
  registry, the certificate envelope, and the CLI. No imports of
  Semantica internals beyond the public API.
- Any core change a downstream integration demands VOIDS this
  freeze for that integration and is recorded as a conformance
  failure, with the exact gap named. It is never absorbed
  silently as a compatibility patch.
- Protocol changes after this commit require a new protocol
  version and a new freeze record. The versions above do not
  change in place.
