# TC423 Report: the Lean v4.23.0 toolchain route

Branch: `steward/toolchain-423-route`, from Phase 3 tip `080f558`.
Clone: `~/workspace/semantica-tc423`. Local commits only.

Question: Lean Canadian Law pins Lean v4.23.0. Semantica's
exporter and root package pin v4.36.0. Phase 3 marked the
v4.23.0 consumer route `not_yet_verified` and the workspace
bridge refused it. Can a v4.23.0 consumer be checked?

Answer: yes, for the Nat/Int/Bool fragment. The blocker is
closed at the toolchain level and narrowed at the fragment
level. Details per route below.

Installed toolchains in this environment (elan):
`leanprover/lean4:v4.23.0`, `leanprover/lean4:v4.32.0`,
`leanprover/lean4:v4.36.0`.

## Route A: build the exporter unchanged under v4.23.0

Result: fail. `lake build semantica_export` with the export
directory's lean-toolchain set to v4.23.0 gives 25 errors.
Every error traces to one cause: Lean's core `Rat`.

Verified facts:

- v4.36.0 ships `Init/Data/Rat` (the core rational type).
- v4.23.0 has no `Init/Data/Rat`. Its only `Rat` is
  `Std/Internal/Rat.lean` (the LRAT checker's rational), a
  different type with no `OfNat` or division instances in
  scope by default.

Verbatim key errors (unchanged exporter, v4.23.0):

- `Main.lean:404:11: Unknown constant Rat`
- `Main.lean:103:25: Unknown constant Rat.ofInt`
- `Main.lean:98:29: Type mismatch: n has type Nat but is
  expected to have type Rat`
- `Main.lean:57:51: failed to synthesize OfNat Rat 1`
- `Main.lean:49:68: failed to synthesize HAdd Rat Rat Rat`
- `Main.lean:68:14: Invalid field notation` (on `val.num` /
  `val.den`, four occurrences at lines 68 and 69)
- The remaining errors are universe-level cascades in `Lin`
  and `lowerProp` (lines 39 to 55, 134 to 144, 411) caused by
  the unresolved `Rat`.

Grouped by cause: Rat missing (all 25). Lean API changes
unrelated to Rat: none found. Other: none.

A second probe states the consumer side of the same fact.
This file:

```
def probeRat : Rat := 1
def probeHalf (x : Rat) : Prop := x >= 1/2
```

fails on v4.23.0 with `failed to synthesize OfNat Rat 1` and
is accepted on v4.36.0. A v4.23.0 consumer cannot write
core-Rat literals at all.

## Route B: port the exporter to both toolchains

Result: pass.

Change: `lean/export/Main.lean` no longer uses Lean's core
`Rat`. It carries its own exact rational type, `QRat`:

- Representation: `num : Int`, `den : Nat`, normalized by
  `QRat.mk'` (sign into the numerator, reduced by the gcd,
  zero denominator maps to 0; division by zero is guarded by
  callers exactly as before).
- Instances: `Add`, `Sub`, `Neg`, `Mul`, `Div`, `HPow` by
  `Nat`, `OfNat`, `NatCast`, `IntCast`, `LT`, `LE` with
  decidable comparisons, `BEq`, `DecidableEq`.
- `ratLit?` was rewritten from pattern matching on `Rat`
  constants to name-based matching. It still recognizes a
  consumer's v4.36.0 `Rat.ofInt` and `OfScientific` literals
  by name and converts them to `QRat`. Behavior on v4.36.0
  is unchanged: same SIR output for the same declarations.
- `paramKind` still reports a consumer `Rat` parameter as
  kind `rat`, matched by name.

Builds, same source:

- v4.23.0: `lake build semantica_export` succeeds, 4 jobs,
  0 errors.
- v4.36.0: `lake build semantica_export` succeeds, 5 jobs,
  0 errors.
- Existing exporter and bridge tests pass on v4.36.0 (see
  test counts below). No behavior change found.

Bridge change: oleans are toolchain-specific, so a v4.36.0
exporter cannot read a v4.23.0 consumer's modules.
`semantica/workspace.py` now builds a per-toolchain exporter
variant from the same source under `.exporter-build/<version>/`
with its lean-toolchain set to the consumer's toolchain, and
uses the in-tree build when the consumer toolchain matches
the exporter's pin. No toolchain is ever substituted
silently: an untested toolchain still returns explicit
`unsupported`.

Environment note: the first v4.23.0 link attempt failed with
a clang bus error because `/tmp` is a 512M tmpfs and was at
100%. Builds were moved to a TMPDIR on the home filesystem
and the link then succeeded. The bus error was disk space,
not a code or toolchain problem.

## Route C: end-to-end proof on v4.23.0

Result: pass.

Fixture: `tests/fixtures/consumer_project_423`, the Phase 3
two-module consumer (Consumer.Rules imports Consumer.Basic,
custom namespace, no Mathlib) pinned to v4.23.0, plus one
outside-fragment declaration. Tests:
`tests/test_workspace_bridge_423.py`, 6 tests, all pass.

- `Consumer.Rules.eligible` resolves inside the consumer's
  own v4.23.0 Lake build. SIR: `age >= 18`, params
  `[{name: age, kind: int}]`, lean_version `4.23.0`.
- Through the SDK: VERIFIED against "A person must be at
  least 18 years old."
- Wrong interpretation `age > 18`: REFUTED, counterexample
  `{"age": 18}`.
- `Consumer.Rules.anyAge` (unbounded quantifier): explicit
  `unsupported` status, no verdict.
- Missing declaration: `operational_error`, never REFUTED.

Rational literals on v4.23.0: a consumer cannot express
core-Rat literals there at all (Route A probe). They fail at
the consumer's own build and never reach the bridge, so no
wrong verdict is possible from that path. What the exporter
refuses inside its fragment, it refuses explicitly, as the
`anyAge` result shows.

## Route D: real consumer, Lean Canadian Law

Result: the toolchain route works on the real project. The
fragment does not cover CaLaw's evaluators yet.

Method: a disposable copy of `~/workspace/lean-canadian-law`
(excluding `src-data` and `.lake`) under `.tc423-build/`.
The original checkout was not modified. In the copy,
`lake build CaLaw.Rules` succeeds under v4.23.0 (2 jobs,
15s). The bridge then resolved declarations in module
`CaLaw.Rules` with `build=False`:

- `CaLaw.Rules.amountLe` -> `unsupported`, reason:
  "constant Decidable.rec is outside the fragment"
- `CaLaw.Rules.amountEq` -> `unsupported`, reason:
  "structure projection outside the fragment"

Both answers are explicit refusals, not verdicts and not
toolchain errors. The v4.23.0 exporter variant loaded the
real CaLaw module with no olean or toolchain mismatch.

Why these refuse: CaLaw encodes rules as data ASTs over its
own types (`Amount` is a numerator/denominator structure,
conditions are `Cond` data). Evaluating them goes through
`Decidable` instances and structure projections outside the
exporter's Nat/Int/Bool fragment. That is the known
adapter gap, not a toolchain gap. Closing it is route B
(proof-carrying adapters) work in the consumer, which is
Phase 4 and Part II territory. There is no simple Nat/Prop
declaration in CaLaw.Rules to use instead: a grep for Nat
parameter Prop/Bool definitions in `CaLaw/Rules.lean`,
`CaLaw/Basic.lean`, and `CaLaw/Rules/*.lean` finds none.

## Route E: fallback, CaLaw copy under v4.36.0

Not run. Routes B and C succeeded, so the condition for E
(a decision about upgrading CaLaw's toolchain) does not
arise. No upgrade of Lean Canadian Law is proposed.

## What works on v4.23.0, and what stays unsupported

Works, tested:

- Exporter builds and runs.
- Workspace bridge end to end on a real two-module consumer.
- VERIFIED and REFUTED with counterexample through the SDK.
- Explicit UNSUPPORTED for outside-fragment declarations.
- Real CaLaw module loads and resolves through the bridge.

Stays unsupported on v4.23.0, with reasons:

- Core-Rat consumer declarations: cannot be written on
  v4.23.0 (no core Rat, no OfNat instance). Fail at the
  consumer's own build.
- Consumer-owned rational and condition types (CaLaw
  `Amount`, `Cond`): outside the exporter fragment until a
  route B adapter covers them.
- The Semantica root Lake package still pins v4.36.0. Only
  the exporter and the consumer route are claimed on
  v4.23.0.

## Matrix updates

`semantica/toolchains.json` and
`docs/TOOLCHAIN_COMPATIBILITY.md` now claim v4.23.0 as
tested for: the exporter (per-toolchain variant build) and
consumer projects, Nat/Int/Bool fragment only, with the Rat
limit named.

## Test counts

- Affected suites: `tests/test_workspace_bridge_423.py` plus
  `tests/test_workspace_bridge.py`: 13 passed. The bridge and
  elaboration suites (`test_lean_bridge.py`,
  `test_elaboration_bridge.py`) pass unchanged on v4.36.0.
- First full run after the port: 365 passed, 4 failed. All 4
  failures were tests encoding the old claim set
  (`tests/test_toolchains.py`, 3 tests asserting v4.23.0 was
  `not_yet_verified` and that only v4.36.0 was tested, plus
  the README test-count sync at 363). Those tests were
  updated to the new claim set, with the honesty test kept:
  the v4.23.0 consumer row must name the Rat limit and the
  Nat/Int/Bool fragment in its evidence.
- Full suite after the claim-set update: 369 passed
  (363 Phase 3 baseline + 6 new v4.23.0 tests), 0 failed.

## Recommendation

Adopt Route B as the toolchain route. Cost: one exporter
source change (QRat, about 90 added lines) and a
per-toolchain exporter build cache in the bridge. No
consumer changes. No CaLaw upgrade. The remaining work for
Part II is the adapter gap on CaLaw's own types, which was
always Phase 4 / Part II work and is not a toolchain
problem.

## Blocker status

The Part II toolchain blocker is closed. The exact
remaining gap for the Canadian Law pilots is fragment
coverage of CaLaw's `Amount` and `Cond` evaluators, to be
closed by route B proof-carrying adapters owned by the
consumer, not by any toolchain change.
