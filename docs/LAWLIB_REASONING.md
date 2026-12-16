# Optional LawLib reasoning profiles

The eleven v1 checker bindings cover nine families. They answer questions about
supplied finite models. A successful binding verifies the Lean equivalence
between the stated proposition and the checker's positive answer. It says
nothing about the truth of a particular input, the fidelity of a translation
from prose, or the validity of a law across all semantics.

## Quick start

Run these commands from the Semantica checkout with its Python dependencies
installed and the pinned Lean toolchain available through elan.

```sh
(cd lean/LawLib && lake build LawLib.Reasoning)
(cd lean/LawLib && lake env lean ../../conformance/lawlib/P0.lean)
python conformance/lawlib/check.py
```

The legacy `import LawLib` is unchanged. Import just the profile you use,
or `LawLib.Reasoning` for all of them. Inside the Lake project try this example.

```lean
import LawLib.Deontic.KD
open LawLib.Deontic

def reportDue : KD.Query :=
  ⟨⟨[0,1], fun _ v => v == 1⟩, 0, (· == 1)⟩

example : KD.check reportDue && KD.violated reportDue := by decide
```

The actual world is 0. Both worlds point to the ideal world 1. The report
exists in the ideal world alone. The duty is in force and remains unsatisfied.
With both outcomes accessible, permission survives while obligation disappears.
The legacy propositional `Must` and `May` cannot make this distinction.

## Integration contract

Each namespace below exports `Query`, `holds`, `check` and `correct`. For the
two ranked profiles the positive result is `some true`. For the rest it is
`true`. A Boolean check is a *positive acceptance predicate*. Branch on
validity first to distinguish invalid input from a negative result. For a
ranked model validate with `Ranked.valid` before interpreting `none` as an
empty selection. Use `Defeasible.resolve` and `Temporal.phase` for detailed
outcomes. Do not interpret operational failures as negative answers.

[Profile manifest](../conformance/lawlib/profiles.json) ·
[Replay adapter](../conformance/lawlib/replay.py) ·
[Steward evidence and migration](LAWLIB_STEWARD.md)

```sh
python conformance/lawlib/replay.py --project /tmp/lawlib-example
semantica verify /tmp/lawlib-example/semantic/envelopes/deontic.kd.json --project /tmp/lawlib-example
```

Choose a new directory. The generator builds a standalone Lake project with
the opt-in umbrella as its default target. It pins a synthetic source record
including profile version, scope and fixture digest. It emits public route C
bindings and v2 envelopes, replays them in that trusted project and checks
rejection of altered scope and source. Retain the workspace for replay.
Use only trusted Lean workspaces. The checker runs code from the project.
Do not reuse an old envelope for a changed profile. Regenerate it.

There is no new SIR lowering, grammar, SMT export or kernel verdict. Any future
Z3 or cvc5 translation needs a preservation argument and differential tests.
The examples use Lean directly. No optional module imports a consumer.

## M1 — Norms, exceptions and time

[Executable policy and countermodels](../conformance/lawlib/P0.lean)

* **Deontic.KD** uses serial finite accessibility. Obligation quantifies
  universally over successors, weak permission existentially. Prohibition
  negates weak permission. Seriality gives duty implies permission. Indexing
  predicates by world allows nesting. No actual-world reflexivity is assumed.
* **Deontic.Best** uses `Ranked` with natural ranks, lower preferred. All tied
  best antecedent worlds must satisfy the consequence. `triggered` additionally
  requires an actual antecedent. The Chisholm and Forrester fixtures exercise
  conditional duties. This is a chosen finite best-worlds semantics, with no
  claim of completeness for a named dyadic calculus. See the
  [deontic logic survey](https://plato.stanford.edu/entries/logic-deontic/).
  Position records pair holder, counterparty, action and relation. Duality
  pairs duty/claim, liberty/no-right, power/liability and immunity/disability.
  Exercise adds a duty only under an explicit power without a matching immunity.
  An explicit liberty may be left unexercised. No general institutional
  transition system or default rule for the legal meaning of “may” is assumed.
* **Defeasible** lives in `LawLib.Reasoning.Defeasible` so the existing
  list API can coexist. Use natural atom IDs in dependency order.
  Premises must have lower IDs than the head. Compute strict closure using
  facts and strict rules only. Then evaluate defaults stratum by stratum.
  Strict conclusions take precedence. An applicable default must defeat
  every opposing rule by a nonempty priority path. A defeater can block
  support but cannot produce it. Edges point from stronger to weaker.
  Duplicate rule IDs, dangling edges, cycles and contradictory strict facts
  invalidate the query. Missing support differs from unresolved opposition.
  `invariant` proves order independence for a fixed applicable pool.
  `explain` shows the successful and unsuccessful default candidates at the
  queried stratum, including opposing rules, separately from the final status.
  It does not reconstruct a strict derivation. Path enumeration can grow
  exponentially. Keep graphs small. Sparse atom IDs are supported.
* **Temporal** uses discrete observations, half-open effective windows and
  inclusive due dates. `next` is strong, `always` is vacuous on the empty
  trace, `eventually` needs a witness and `untilStrong` needs the right
  operand on an aligned step. Use equally long traces. `continuous` tests
  the first n observations. A filing is visible only from its recorded time.
  A duty can survive repeal by explicit policy. Otherwise repeal on or
  before the due date expires an unfulfilled duty. A later observation
  preserves a recorded breach for the same filing history. Business-day
  arithmetic and retroactive amendments stay with the consumer.
* **Composition** uses `atDay` to apply half-open windows to named rules and
  remove incident priority edges. Freeze the selected rules at activation
  for duties that survive repeal. The report example resolves exemptions and emergency priorities before
  instantiating the day-30 report. A breach starts a separate corrective
  record on day 31 due on day 35. The primary history survives a cure.
  `grantDecision` distinguishes silence, opposition and express derogation.
  The examples are synthetic, with no jurisdictional precedence assumed.

## M2 — Worlds, agents and interventions

[Executable models](../conformance/lawlib/P1.lean)

* **Modal** supports finite K, T, S4, S5 and KD45. Frame predicates check
  reflexivity, transitivity, Euclideanness and seriality where required.
  Edges are restricted to the listed carrier. Theorems cover distribution,
  T and 4. A dead-end K frame refutes T and an asymmetric preorder refutes 5.
* **Epistemic** checks S5 knowledge or KD45 belief for the agents in the
  model. Nest event predicates to query an agent's knowledge of another's.
  Knowledge is factive. Belief can be false. A public announcement restricts
  the carrier. Revalidate the resulting model, especially seriality for
  belief. A removed actual world invalidates the new query.
* **Causal** evaluates deterministic Boolean equations. Equation i can
  access only indices below i through Fin i, making cycles unrepresentable.
  Fix the exogenous context in the equation closures. The query checks
  distinct in-range indices and flips one actual value. Solutions are
  unique, and the intervention sets the chosen value. Agent records are
  externally declared. Overdetermination may eliminate but-for dependence.
  There is no inference of blame. Evaluation can recompute shared ancestors.
* **Counterfactual.Closest** and **Counterfactual.Structural** share the
  `LawLib.Counterfactual` module. The first quantifies over all closest
  antecedent worlds, with ranks relative to a fixed evaluation point.
  The second sets a Boolean cause to the supplied value and checks the
  predicted effect. Fixing the actual value preserves the solution.
  The umbrella example separates the two readings. See the
  [counterfactuals survey](https://plato.stanford.edu/entries/counterfactuals/).

## M3 — Regions and uncertainty

[Executable boundary and probability tests](../conformance/lawlib/P2.lean)

* **Spatial** represents closed, nondegenerate axis-aligned rectangles with
  signed integer numerators over one positive scale. Check compatibility
  before binary relations. Points use the same coordinates as their region.
  Containment is equivalent to corner inclusion and is transitive.
  Disjointness is symmetric. Touching includes a shared edge or corner.
  Overlap means intersecting interiors, including containment. No projection
  conversion, arbitrary polygons or geodetic calculation is performed.
* **Probabilistic** represents a finite distribution with natural weights
  over a common positive denominator. Validate that weights sum to it.
  Repeated samples contribute repeated mass. Probability and conditioning
  return exact, potentially unreduced pairs. Zero conditioning mass returns
  none. Independence and thresholds use cross multiplication. Normalization,
  complement and disjoint additivity are proved. The generic space accepts
  spatial points, while the bound threshold query uses natural labels.
  The location fixture assigns mass 2/4 to a boundary, so switching from
  closed membership to interior reduces probability from 3/4 to 1/4.
  No estimation, continuous distributions or floating point is involved.
