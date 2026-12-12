# Trust boundary

This document names each component that a verdict depends on and
states how much trust that component carries. It reflects commit
f5065ddb8199f2e3713e6c7d0bbec742d58ad72e. The guarantee register
in docs/guarantees.json cites this document.

## Inside the trusted path

- The Lean toolchain, version 4.36.0 through elan. Lean checks
  every proof obligation on the bridge path. A wrong toolchain
  would void those checks, so certificates and results record
  the toolchain context through the module digest and the proof
  evidence.
- The proof statement generator in the bridge. It writes the
  equivalence claim that Lean then checks. Lean proves the
  statement it is given. A generator that stated a weaker claim
  would produce a valid proof of the wrong claim. This component
  is trusted today. docs/VERIFICATION.md names it as trusted.
- The mapping between SIR values and Lean values. The bridge
  translates typed values in both directions. Tests exercise it
  across Nat, Int, Bool and comparisons. It remains a trusted
  component until typed SIR exists as data inside Lean with a
  proved correspondence to its evaluator.
- The grounding rules. A certificate names the rules it used.
  The rules are premises of the result. A reader can challenge
  a rule without challenging the kernel. The kernel never
  upgrades a rule into a fact.
- The Python kernel and the SIR evaluator. The kernel decides
  by exhaustive enumeration over the declared domain. A Lean
  model of the decision procedure, lean/SemanticaKernel.lean,
  carries proved soundness theorems for its integer fragment.
  No machine-checked proof about the Python code itself
  exists, and exact rational terms sit outside the model.
  Register entries G2.4a and G2.4b record the two statuses.

## Checked proposers

- The Lean exporter. It proposes a translation of a declaration.
  The bridge then requires Lean to check an equivalence between
  the original declaration and the extracted expression. A
  positive verdict also requires a direct proof from the
  original declaration to the grounded reference condition. The
  exporter can propose a wrong translation. The checks exist to
  catch exactly that event, and the Nat subtraction case proves
  they do.
- The SMT backend. It cross-checks the kernel. The cross-check
  tool compared 96 model pairs at f5065dd and found 0
  disagreements. A disagreement would surface as a failed
  cross-check. The kernel result stands on enumeration, and the
  SMT result is a second opinion with its own solver trust.

## Independent of the proposer

- Certificate replay on the bridge path. Replay reconstructs
  the proof obligations from the original module, the symbol
  and the source. It never calls the exporter. It checks the
  module digest and the embedded certificate. It never executes
  a supplied proof string.
- Certificate verification on the kernel path. Verification
  re-runs the kernel on the declared inputs. It ignores the
  certificate author. The created_by field sits outside the
  integrity hash.

## Outside the trusted path

- LLMs and human authors. They propose interpretations,
  readings and candidate formalizations. Their agreement with
  each other carries no weight in any verdict. Every verdict
  comes from the deterministic paths above.
- Source texts. A source enters a check through its hash and
  its evidence spans. The system trusts that the supplied text
  is the text the reader means to check. Authenticating a
  source against an official publication is a human step.
- Lean compilation itself. Compiling a module can run code.
  The bridge accepts trusted standalone modules only. An
  untrusted module belongs in an isolated review environment,
  as docs/ADVERSARIAL_REVIEW.md instructs.

## Known crossings

- The strengthened bridge refuses sibling project imports.
  A module that needs them receives a conservative refusal.
  Register entry G2.2 records the gap.
- The standard CLI parses Lean-style expressions with SIR
  semantics. Its results are kernel results over a declared
  domain. They are not Lean results. Register entry G2.3
  records the distinction.
