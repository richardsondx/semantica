# Guarantees and invariants

## The programme guarantees

The research programme that opened on 2026-12-12 tracks six
guarantees. The machine-readable register is docs/guarantees.json.
docs/RESEARCH_REGISTER.md holds the evidence entries behind it.

- G1. No demonstrated false verification remains unresolved.
  Status: PARTIALLY_ESTABLISHED overall. The Nat subtraction case
  is INDEPENDENTLY_TESTED as resolved (register entry G1.1).
- G2. Every supported Lean translation carries an independently
  checked equivalence proof. Status: INDEPENDENTLY_TESTED for
  standalone Lean modules (G2.1). UNESTABLISHED for sibling
  project imports (G2.2). The Lean model of the kernel decision
  procedure is PROVED inside its integer fragment (G2.4a). The
  Python kernel's fidelity to that model is
  PARTIALLY_ESTABLISHED (G2.4b).
- G3. Every interpretation exposes its assumptions, supporting
  evidence, trusted rules, scope and unresolved dependencies.
  Status: INDEPENDENTLY_TESTED for certificate contents (G3.1).
  PARTIALLY_ESTABLISHED for dependency resolution (G3.2) and for
  authority and time (G3.3).
- G4. Every benchmark distinguishes successful verification,
  refutation, ambiguity, inconsistency, insufficient evidence,
  unsupported input, abstention and implementation failure.
  Status: INDEPENDENTLY_TESTED for the verdict vocabulary and
  for benchmark accounting (G4.1, G4.2). PARTIALLY_ESTABLISHED
  for abstention and implementation failure as distinct outcomes
  (G4.3).
- G5. Every generalization claim rests on genuinely unseen
  evaluation material. Status: INDEPENDENTLY_TESTED for corpus
  labelling (G5.1). PARTIALLY_ESTABLISHED for blind evaluation
  infrastructure (G5.2). UNESTABLISHED for measured accuracy on
  unseen legislation (G5.3).
- G6. Every interpretation that rests on contestable
  choices exposes its sensitivity to those choices.
  Status: INDEPENDENTLY_TESTED for premise sensitivity
  (G6.1), disagreement witnesses (G6.2), canon sensitivity
  (G6.3) and precedent sensitivity (G6.4), each inside its
  declared scope. PARTIALLY_ESTABLISHED for temporal
  sensitivity (G6.5): two worked bundles carry declared
  dates, and no worked bundle declares an amendment or a
  versioned dependency.

One register entry holds PROVED: G2.4a, the soundness of the
Lean model of the kernel decision procedure, inside the integer
fragment the model states. That status needs a machine-checked
theorem that states exactly the claim, and verified_sound,
refuted_valid and inconsistent_iff in lean/SemanticaKernel.lean
do that for the model. The per-declaration equivalence theorems
that Lean checks on the bridge path are theorems about
individual declarations. They are recorded under G2.1.

The sections below predate the programme. They describe the
design properties of the kernel and the 15 invariants, with the
coverage the project claimed for them before the register
existed. They are kept unchanged as the historical record.

## Theorems the design targets

Notation: E is the formalized evidence, A the explicit semantic
assumptions, C a certificate, φ a semantic claim, D the declared domain,
S the reference interpretation, F the candidate formalization.

1. **Kernel soundness.** Verify(E, A, C, φ) ⇒ E ∪ A ⊨ φ, where ⊨ is
   agreement over every admissible world in D. In v0 this holds by
   exhaustive enumeration: the kernel checks every world itself, so a
   VERIFIED result is a direct record of that check, and verification
   re-runs it.
2. **Translation preservation.** VERIFIED ⇒ ∀ w ∈ D admissible,
   ⟦S⟧(w) = ⟦F⟧(w). This is the same enumeration.
3. **Counterexample validity.** A REFUTED certificate carries a world w
   with ⟦S⟧(w) ≠ ⟦F⟧(w). Verification re-evaluates both sides at w and
   rejects a certificate whose counterexample does not distinguish them.
4. **Ambiguity soundness.** A claim is never certified unambiguous when
   a declared admissible interpretation contradicts it: competing
   interpretations that disagree produce AMBIGUOUS with the disagreeing
   world as witness.
5. **Kernel independence.** Acceptance is independent of the agent that
   generated the certificate. `created_by` is excluded from the
   integrity hash and ignored by verification; a regression test asserts
   two authors produce byte-identical certificate IDs.
6. **Consistency and non-vacuity.** If the declared assumptions admit
   no world, the state is INCONSISTENT and nothing is certified.

These are design properties of a small kernel, argued from its
construction and guarded by the test suite. They are not yet machine-
checked proofs about the kernel. Formally verifying the kernel itself
in Lean is on the research roadmap (docs/RESEARCH.md), and this document
does not claim it has been done.

## The 15 invariants

1. No hidden assumptions — every assumption is a declared field.
2. No silent omissions — the reference interpretation carries an
   evidence span for the clause it rests on; a missing span is
   INSUFFICIENT.
3. No invented meaning — every interpretation names its grounding rule
   and source span; spans are validated against the source text.
4. No silent additions — a candidate that uses an undeclared variable
   is UNSUPPORTED.
5. No silent strengthening — a stronger candidate disagrees with the
   reference somewhere in the domain and is REFUTED with that world.
6. No silent weakening — same check, opposite direction.
7. Preservation of exceptions — exceptions are part of the reference
   expression (G2); deleting one yields a counterexample.
8. Preservation of modality — enforced since the upgrade round. SIR
   has first-class modal operators (must, may, must_not). Grounding
   records the source's modality (G1 sources are obligations), the
   kernel compares deontic force as structure, and certificates pin
   the modality and re-derive it at verification. A permission model
   of an obligation source, or a bare condition standing in for a
   modal claim, is REFUTED on force even when the contents agree.
   Sources carrying permission or negation in their own text are
   still refused at grounding rather than silently translated.
9. Preservation of scope — scope is part of the declared domain and
   assumptions, printed by `semantica explain`.
10. Preservation of quantifiers — not modelled in v0. The fragment has
    no quantifier syntax; the universal claim in a certificate is the
    kernel's own check over the declared domain, which is a property of
    the verification, not a translation of a quantifier in the source.
    Recorded as a gap.
11. Preservation of authority — modelled for declared structures
    since the Rizzo extension: a certificate may carry a statutory
    context bundle (sibling sections with pinned hashes) and an
    authority chain (a precedent graph snapshot, a query date, and
    the resolution), and verification re-validates the hashes and
    replays the resolution. Outside a declared bundle or graph,
    authority is still not modelled. A partial guarantee, with the
    scope stated.
12. Preservation of ambiguity — competing interpretations produce
    AMBIGUOUS, never a silent choice.
13. Preservation of time — not yet modelled in v0. Recorded as a gap.
14. No circular verification — the reference comes from grounding rules
    applied to the source, never from the candidate; verification
    re-derives the result from declared inputs only.
15. No trust in AI consensus — agreement between models appears nowhere
    in the kernel. Only enumeration decides.

Coverage, stated plainly after the first independent audit
(docs/judge-report-gemini-4-neon.md) and the fixes it produced:

- Enforced by the kernel in v0, with regression tests: 1, 3, 4, 5, 6,
  9, 14, 15, and 2 and 7 within the supported fragment. Grounding
  matches whole clauses only: a source that contains anything beyond
  one supported clause shape is refused as UNSUPPORTED, so the
  grounding layer cannot silently drop a clause, ignore a negation, or
  read a partial meaning. The pass-2 audit's eleven attempted
  partial-reading sources are permanent regression tests.
- Partially enforced: 12 (ambiguity is
  preserved across the interpretations actually supplied with a check;
  the kernel cannot preserve an ambiguity nobody declared), 13 (time:
  validity windows are checkable with check_equivalence_at, but
  certificates carry no validity window and amendment versioning is
  not modelled).
- Open gaps, recorded rather than claimed: 10 (quantifiers), 11
  (authority).
