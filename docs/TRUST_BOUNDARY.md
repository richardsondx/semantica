# Trust boundary

This document names each component that a verdict depends on
and states how much trust that component carries. It reflects
the Prompt 2 branch, steward/prompt2-proof-carrying-translation.
The guarantee register in docs/guarantees.json cites this
document.

## Inside the trusted path

- The Lean toolchain, version 4.36.0 through elan. Lean checks
  every proof on the bridge path. Certificates and results
  record the Lean version and the toolchain. A wrong toolchain
  would void the checks.
- The Lean kernel checker. A proof counts because the Lean
  kernel accepts its proof term. The axiom gate adds a second
  condition: a proof may use only propext, Classical.choice,
  and Quot.sound. A proof that uses sorryAx or any other axiom
  is rejected.
- The proof statement generation. Two implementations of one
  written specification exist. The bridge generates the proof
  script in semantica/sir_lean.py. The independent verifier
  generates the same script in
  tools/verify_lean_certificate.py and requires byte equality
  with the recorded script. The verifier compiles only its own
  regenerated script. A wording error in the shared
  specification would pass both implementations. A third
  implementation, or a proved generator, would remove this
  trust.
- The transcription rules between SIR and the typed Lean
  language. The rules are written in the docstring of
  semantica/sir_lean.py. The bridge implements them in one way.
  The verifier implements them in a second way, with its own
  type inference and its own serializer. The two results must
  agree exactly. A rule that both implementations share and
  both get wrong would pass. The rules stay small and written
  down so a reader can check them directly.
- The serialization of SIR as JSON, and of declarations as
  #print text. Fingerprints are SHA-256 digests of the #print
  text of the elaborated declaration and of each dependency.
  Trust sits in two places: SHA-256 collision resistance, and
  the stability of #print rendering inside the pinned
  toolchain.
- The grounding rules. A certificate names the rules it used.
  The bridge and the verifier share the grounding code, so a
  grounding error is a shared premise of both. The rules are
  premises of the result. A reader can challenge a rule without
  challenging the kernel. The kernel never upgrades a rule into
  a fact.
- The Python kernel and the SIR evaluator. The kernel decides
  by exhaustive enumeration over the declared domain. A Lean
  model of the decision procedure, lean/SemanticaKernel.lean,
  carries proved soundness theorems. The model now covers exact
  rational terms, all six modality modes, and deontic force
  inside a claim. The typed SIR lives in the same file, and the
  embedding theorems TEval_ofTerm and evalP_ofExpr prove its
  evaluator agrees with the model evaluator. No
  machine-checked proof about the Python code itself exists.
  The link between the Python code and the model rests on the
  differential campaigns in
  tests/test_python_lean_differential.py. Differential testing
  gives evidence. It gives no proof. Register entries G2.4a
  and G2.4b record the two statuses.

## Checked proposers

- The Lean exporter. It proposes a translation of a
  declaration. Lean then checks an equivalence proof between
  the original declaration and the typed form of the extracted
  expression. A positive verdict also requires a proof from the
  typed form to the grounded reference condition. The exporter
  can propose a wrong translation. The proofs exist to catch
  exactly that event, and the Nat subtraction case proves they
  do. The independent verifier re-runs the exporter for one
  narrow purpose: recomputing the payload SIR and the
  fingerprints. It gates the exporter's own axioms the same
  way. The equivalence claim never rests on the exporter.
- The SMT backend. It cross-checks the kernel. The kernel
  result stands on enumeration. The SMT result is a second
  opinion with its own solver trust.

## Independent of the proposer

- Certificate replay on the bridge path. Replay reconstructs
  the proof obligations from the original module, the symbol
  and the source. It never executes a supplied proof string.
  For lean-condition/2 evidence it also checks the Lean
  certificate for consistency and compares the fresh axiom
  report with the recorded one.
- The independent Lean certificate verifier,
  tools/verify_lean_certificate.py. It checks a Lean
  certificate with no bridge code in the checking path. It
  re-grounds the source. It recomputes the kernel verdict. It
  recompiles the module and re-runs the exporter. It
  re-derives the typed SIR with its own transcription. It
  regenerates the proof script and compiles that script. It
  rejects sorryAx, unapproved axioms, changed proof
  statements, mismatched declarations, changed dependencies,
  altered binders, changed domains, and missing proof
  obligations. tests/test_lean_certificate.py carries the
  tamper battery.
- Certificate verification on the kernel path. Verification
  re-runs the kernel on the declared inputs. It ignores the
  certificate author. The created_by field sits outside the
  integrity hash.

## Isolation

- Compiling a Lean module executes Lean code. The bridge and
  the verifier compile modules in a fresh temporary directory.
  Both treat the module as trusted caller input. A module from
  an untrusted source belongs in an operating-system sandbox
  before any tool in this repository compiles it. No tool here
  provides that sandbox.

## Outside the trusted path

- LLMs and human authors. They propose interpretations,
  readings and candidate formalizations. Their agreement with
  each other carries no weight in any verdict. Every verdict
  comes from the deterministic paths above.
- Source texts. A source enters a check through its hash and
  its evidence spans. The system trusts that the supplied text
  is the text the reader means to check. Authenticating a
  source against an official publication is a human step.

## Known crossings

- The bridge supports one project import as a special case:
  `import LawLib`, the layout merged with PR #1. General
  sibling project imports stay refused. A module that needs
  them receives a conservative refusal. Register entry G2.2
  records the gap.
- The standard CLI parses Lean-style expressions with SIR
  semantics. Its results are kernel results over a declared
  domain. They are not Lean results. Register entry G2.3
  records the distinction.
