# Criticism register: the charges, and Semantica's answer to each

Every distinct criticism of formalizing law in Lean, collected from
the public debate (full claims and sources in REGISTER-DRAFT.md,
kept alongside this file), with Semantica's verdict on itself for
each one.

Verdict key:

- ANSWERED: a running test or a verified mechanism answers it.
- ANSWERED BY REFUSAL: the criticism demands that no meaning be
  invented; Semantica returns UNSUPPORTED there, and a test proves
  the abstention.
- PARTIAL: part of the answer exists; the rest is named in the entry.
- OPEN GAP: not addressed. The gap is named here and, where it
  applies, in docs/GUARANTEES.md. Nothing in this project claims
  otherwise.

Tests cited as "battery" live in tests/test_criticism_battery.py.
Tests cited as "falsification" live in tests/test_falsification.py.
"Hardest case" is examples/hardest-case/. "Proof Lab" is
examples/proof-lab/.

## The answers

1. **Law stored as strings, proofs cover bookkeeping.**
   ANSWERED within the supported fragment. Operative clauses are
   typed expressions, not strings. A one-symbol meaning change with
   every structural property unchanged is REFUTED (battery:
   test_one_symbol_meaning_change_is_caught). Outside the fragment
   the source is UNSUPPORTED, never string-matched into a verdict.

2. **Findings credited to the checker came from readings.**
   ANSWERED. Semantica issues no reading findings. Every verdict is
   computed by the kernel over a declared domain, and the
   certificate names its method. A forged result field is rejected
   on re-verification (falsification suite).

3. **Nobody checks the encoding against the statute.**
   ANSWERED within the fragment, by design. Verification re-grounds
   the source text independently and compares the reference,
   domain, rules, spans and notes before re-running the check. The
   reference interpretation itself is a declared premise, printed
   in every certificate. That premise is the honest limit of the
   answer, and the certificate says so.

4. **Several valid parses, silently resolved.**
   ANSWERED for declared readings. Two readings that disagree
   produce AMBIGUOUS with the disagreeing world printed (battery:
   test_competing_readings_produce_ambiguous_with_witness).
   Enumerating parses automatically is future work; a reader or a
   challenger declares the competing reading.

5. **Definition scope.**
   PARTIAL. Definition sentences and scope qualifications
   ("for the purposes of section 12", "subject to the
   regulations") are UNSUPPORTED (battery), so no cross-scope term
   is ever silently unified. Resolving scoped definitions is not
   implemented.
   Update (Dec 12, 2026): declared definition bindings now
   exist as data (semantica/definitions.py). A binding
   names its term, its definition as a model expression,
   and its scope (the whole Act, one Part, or one section);
   bindings ride inside the StatutoryContext, are hashed
   like sections, and fail context validation when
   tampered with. `bindings_in_scope` answers which
   bindings apply at a location, and `apply_definitions`
   substitutes a definition for its term only where the
   binding applies, so a term keeps its ordinary variable
   outside the scope. The Lean mirror is
   lean/LawLib/Definitions.lean (scope applicability with
   its boundary theorems, 0 sorry). Tests:
   tests/test_priority_definitions.py, on invented
   paraphrase provisions in no benchmark. What stays open:
   bindings are declared, never harvested from definition
   sections in prose, and the grounding pipeline does not
   yet apply them automatically.

6. **Open texture: core and penumbra look identical.**
   PARTIAL. Sentences resting on open words are refused whole
   (battery open-texture set), so no verdict rests on a contestable
   judgment without saying so. Marking core and penumbra zones
   inside a grounded provision is not implemented; the G3
   partial-scope note in certificates is the first step.

7. **"Sufficient" gets its meaning from outside the text.**
   ANSWERED BY REFUSAL. The 17 CFR 23.154 sentence shape is in the
   battery and returns UNSUPPORTED. The standard is recorded as
   undetermined by abstention, never derived.

8. **Deliberate ambiguity removed during encoding.**
   ANSWERED BY REFUSAL, plus the AMBIGUOUS state where readings are
   declared (entry 4). Nothing is resolved silently: a source the
   rules cannot ground whole is refused whole.

9. **Canons of construction dissolve apparent conflicts.**
   PARTIAL (Dec 11, 2026). Two canons now exist as declared,
   inspectable rules (semantica/canons.py, packs in
   rules/canons/, Lean mirror lean/LawLib/Canons.lean):
   expressio unius over a context bundle's declared
   exclusion list, and remedial liberal construction under
   a carried interpretation-act directive. Applied canons
   are recorded on the interpretation and pinned in the
   certificate; verification re-derives the selection from
   the carried context. The Rizzo demonstration
   (examples/rizzo-1998/) runs both. What stays open:
   priority relations between provisions in general
   ("subject to", "notwithstanding") are still not modelled
   as a general mechanism (GUARANTEES gap 11); the two
   canons cover the Rizzo shapes, not the canon catalogue.
   Update (Dec 12, 2026): the priority remainder named
   above is now implemented as general machinery
   (semantica/priority.py): a leading "subject to",
   "notwithstanding", or "despite" header is recognized
   syntactically, a declared link between two provisions
   lowers deterministically to Expr.decide (the target
   governs where its guard holds for "subject to"; the
   carrying provision governs where its own guard holds
   for "notwithstanding"), and a priority_resolution
   record rides in the certificate core and is recomputed
   on verification, so altering the relation, a model, or
   a guard breaks the certificate. The Lean mirror is
   lean/LawLib/Priority.lean (0 sorry). Tests:
   tests/test_priority_definitions.py, on invented
   paraphrase provisions in no benchmark. What stays open:
   which provision a header's reference names is declared
   by the caller, never resolved automatically, and
   chains of three or more provisions are composed by
   nesting, not by a dedicated solver.

10. **The false contradiction.**
    ANSWERED. The hardest case: the claim "no case satisfies both
    conditions" is REFUTED with the witness days 5, hours 24, and a
    genuinely unsatisfiable pair returns INCONSISTENT. A
    contradiction is only ever reported after the whole declared
    domain is exhausted.

11. **Comparator flips at the threshold value.**
    ANSWERED. All four threshold phrases are tested at exactly the
    threshold, faithful and flipped (battery:
    test_comparator_flip_at_threshold_is_caught). The flipped model
    is REFUTED with the threshold value as counterexample.

12. **Unit and scale errors pass formal checks.**
    PARTIAL. A quantity stated in the wrong unit is refused
    (battery: test_mismatched_units_are_unsupported), and a grounded
    number is read from the text itself, so the model cannot drift
    from the stated figure inside the fragment. A general unit
    system (dollars vs cents as declared units) is not implemented.

13. **A checker on a wrong spec rewards the wrong thing.**
    ANSWERED. The faithfulness route (re-grounding from source at
    verify time) is independent of the consistency route (the
    equivalence check). A certificate, not a green build, is the
    artifact a gate should consume, and a certificate cannot be
    minted for a reference the grounding rules do not produce
    (falsification suite).

14. **Compiled rules answered worse than direct reading at scale.**
    PARTIAL (Dec 12, 2026). Semantica publishes no comparative
    accuracy claim. The coverage side is now measured: the
    pilot grounds 2 of 5 real provisions, and the blind
    benchmark (benchmark100/, 139 real provisions, expectations
    committed before the run) grounds 2 of 139, refuses 137,
    predicts 138 of 139 outcomes correctly, and accepts zero
    faulty models. The head-to-head comparison has now run at
    pilot scale: the 3-arm harness (AI alone, AI + Lean,
    AI + Semantica) ran live on the 4 populated readings cases
    with Gemini 4 Hydrogen, raw outputs stored in
    benchmark_sclb/arm_outputs/. AI alone named the winning
    reading in 2 of 4 cases; AI + Lean in 1 of 4 (its extra
    requirement, Lean code that type-checks with no sorry,
    was met once); AI + Semantica in 0 of 4, because in all
    four cases the model declined the formal part, stating
    the prompt never specified the Semantica expression
    syntax or certificate format. The readings in the prompt
    are written in that syntax, so the refusal is a harness
    design fact the full study must either fix in the prompt
    or report as the arm's behaviour. At 4 cases no paired
    difference is significant (McNemar p = 0.5 to 1.0), and
    nothing comparative is claimed. The entry stays partial:
    the full study needs the audited corpus (86 entries
    awaiting historical texts) and a prompt decision.
    The prompt decision is now made and the harness fixed
    (Dec 12, 2026, after the 0/4 baseline above was read as
    a harness diagnostic, not a Semantica result): every
    arm's prompt now carries the full case evidence
    (context siblings, domain, canons, authority) whose
    omission sank sclb-091 in the pilot; the Semantica arm
    is taught the expression syntax in a 10-line reference
    and replies in one structured JSON format across arms,
    with no instruction to mint a certificate in chat (the
    engine issues and verifies the SHA-256 certificate
    offline from the model's expression, scored by
    benchmark_sclb/score_arms.py with the real kernel,
    canons, and certificate replay in the loop); and the
    study selection now includes the EXPECT_REFUSE cases
    sclb-041 and sclb-061, where the false-verification
    contrast is measured (Lean type-checks an invented
    threshold on open texture and the scorer records it as
    a false verification; Semantica's grounding refuses
    the source, so a guessed expression is rejected and
    never verified). Regression tests:
    tests/test_sclb_arm_harness.py. The 0/4 pilot stands
    in arm_outputs/ as the old harness's record, unaltered.
    The v2 run followed on Dec 12, 2026: the fixed harness,
    6 cases (the 4 resolvable plus sclb-041 and sclb-061),
    Gemini 4 Hydrogen, raw replies in
    arm_outputs/pilot_v2.json. As the committed scorer
    graded them: AI alone 5 of 6, AI + Lean 3 of 6 with 1
    false verification, AI + Semantica 3 of 6 with 0 false
    verifications. Unsoftened: on sclb-003 all three arms
    failed; AI + Lean type-checked a formalization of the
    wrong reading (the false verification), while the
    kernel REFUTED the Semantica arm's candidate with a
    concrete counterexample, so that error was caught, not
    certified. On both EXPECT_REFUSE cases the model
    abstained correctly in all three arms, yet the scorer
    marked the two tool arms incorrect: the Lean arm
    supplied trivial compiling code beside its abstention,
    and the Semantica arm put the literal UNSUPPORTED in
    its expression field, which the scorer treats as a
    guessed expression (rejected, never verified, not a
    false verification). Those two marks are scorer
    strictness, recorded so they are not mistaken for
    model errors; the stored replies allow offline
    re-scoring if the scorer is ever revised. At n=6
    nothing is statistically significant; the entry stays
    partial pending the audited corpus and a powered run.
    The scorer was then revised on exactly that point
    (Dec 12, 2026): the arm instructions now direct null
    code/expression fields on an UNSUPPORTED answer, and
    score_arms.py treats the literal UNSUPPORTED in the
    expression field, and a compiling stub beside a Lean
    abstention, as abstentions rather than failed
    formalizations, while an invented threshold on a
    refused case still records a false verification. The
    offline re-score of the stored v2 replies
    (arm_outputs/pilot_v2_rescore.json, no new calls)
    reads: all three arms 5 of 6, AI + Lean keeping its 1
    false verification, AI + Semantica at 0. The as-run
    pilot_v2_scores.json stands unaltered as the record of
    the scorer that graded the live run.

15. **Missing facts must produce "unknown", with kinds distinguished.**
    ANSWERED. Three distinct states exist and are tested:
    UNSUPPORTED (provision not modelled), INSUFFICIENT (evidence
    span missing; battery:
    test_missing_evidence_span_is_insufficient_not_refuted),
    AMBIGUOUS (readings disagree). Undeclared variables return
    UNSUPPORTED. There are no silent defaults in evaluation.

16. **Level confusion in claims.**
    ANSWERED as discipline. docs/SCOPE.md names the layer Semantica
    works at (faithfulness of one formalization to its source).
    Certificates name their scope and certification level. The
    README verification status lists what has not been done.

17. **The source text may not be the law (provenance).**
    PARTIAL. Certificates anchor every grounded clause to exact
    offsets in the source text they carry, and span tampering is
    rejected (falsification). Point-in-time provenance against the
    promulgated source is not tracked.

18. **Contested predicates sit upstream of computation.**
    PARTIAL. Predicates enter as declared boolean variables and
    every assumption is printed in the certificate and in explain
    output, so the settled-by-hand inputs are visible. Recording
    who settled a predicate is not modelled.

19. **A machine verdict carries no legal weight; outputs must be contestable.**
    ANSWERED as design. The certificate is the disclosure artifact:
    source, encoding, domain, assumptions, rules and spans travel
    with the verdict, and the challenge command opens a verdict to
    a competing reading. docs/GUARANTEES.md states the verdicts are
    evidence about a formalization, not rulings about the law.

20. **Published counts do not reconcile.**
    ANSWERED as practice. Every count in the README is produced by
    the test suite or by a generated artifact that CI regenerates
    byte-identically (Proof Lab). No hand-written totals.

21. **Findings withdrawn because the tool was wrong.**
    PARTIAL. Certificates pin the exact grounding rule texts and
    method, so a rule change invalidates earlier certificates
    visibly instead of silently changing their meaning. Semantica
    runs no findings-publication pipeline yet, so there is nothing
    to withdraw; the withdrawal discipline is untested in practice.

22. **Grammar scope disputes (the Oxford comma case).**
    ANSWERED BY REFUSAL, plus AMBIGUOUS for declared readings. G2
    accepts only a plain disjunction list; a conjunct or complex
    list is refused, never encoded as one structure without a note
    (grounding tests).

23. **Quantifier scope transcription errors.**
    ANSWERED BY REFUSAL in v0. Quantified and multi-condition
    sentences are UNSUPPORTED (battery:
    test_multi_condition_sentences_are_unsupported). Inside the
    fragment, the accounting the criticism asks for is the grounding
    rule plus its verified span.

24. **Defeasibility: exceptions defeat rules without contradicting them.**
    ANSWERED within the fragment. The accompaniment exception is
    part of the grounded meaning; dropping it is REFUTED with a
    witness (Proof Lab), and an exception stated in a second
    sentence blocks certification of the first (battery:
    test_exception_in_second_sentence_blocks_certification). SIR
    also has an explicit unless operator with priority by nesting
    ((R unless E1) unless E2 consults E2 first), so an exception
    that displaces a general rule inside its scope, the lex
    specialis pattern, is modelled and checked rather than
    reported as a contradiction (tests/test_deontic_temporal.py).
    Since the third audit round, SIR also has prioritized decision
    lists (Expr.decide) for exceptions that must invert an outcome
    rather than suspend a rule: order is part of the meaning, and
    two lists differing only in order are refutable against each
    other (tests/test_round3.py). Colliding rules with no declared
    precedence still have no representation; that remainder stands.

25. **Deontic modality flattened (may vs must vs power).**
    ANSWERED within the fragment, since the upgrade round. SIR has
    first-class modal operators (must, may, must_not); grounding
    records the source's modality; the kernel compares deontic
    force as structure, so a permission model of an obligation
    source, or a bare condition standing in for either, is REFUTED
    on force even when the contents agree; certificates pin the
    modality and verification re-derives it
    (tests/test_deontic_temporal.py). Permissions in source text
    are still refused at grounding rather than grounded
    (battery: test_permissions_are_not_grounded_as_obligations).
    Hohfeldian power is a distinct notion and remains unmodelled;
    it is not part of this verdict.

26. **Law changes over time; models prove things about dead text.**
    PARTIAL, since the upgrade round. Validity windows are
    checkable: check_equivalence_at restricts a check to a declared
    date window, and a formalization that is faithful inside its
    window and wrong outside it is verified inside and refuted
    outside (tests/test_deontic_temporal.py). Since the third
    audit round, certificates may also carry an attested validity
    window and official source URI, covered by the certificate
    hash and format-checked at verification; they are attested
    metadata, not derived facts. What remains open: amendment
    versioning (which text was in force when) is not modelled. A
    certificate describes the source text it carries, and nothing
    more is claimed.

27. **Indexicals and unanchored relative dates.**
    ANSWERED BY REFUSAL. Temporal sentences are UNSUPPORTED
    (battery: test_temporal_sentences_are_unsupported), so no
    anchor is ever picked silently. Anchor modelling is future
    work, grouped with entry 26.

28. **Vague predicates and borderline zones.**
    PARTIAL. Same mechanism as entries 6 and 7: refusal, with no
    invented cutoff. Representing a borderline zone as a zone is
    not implemented.

29. **Bilingual divergence (EN/FR).**
    PARTIAL, since the December 2026 upgrade round. One French
    shape (G3FR, "a N ans ou plus") grounds under the same guards
    as its English counterpart. The pilot's Elections Act pair now
    grounds independently in both languages and produces the
    identical reference, which is the triangulation seed. General
    French coverage and a systematic EN/FR divergence check remain
    open; it is integration gate 4 in
    use-cases/lean-canadian-law/README.md.

30. **Meaning moves through precedent.**
    PARTIAL (Dec 11, 2026). Precedent is now modelled as
    declared data (semantica/authority.py, Lean mirror
    lean/LawLib/Authority.lean): nodes with court tier,
    effective window, governed provision, adopted reading,
    and overruling links, resolved deterministically at a
    query date and lowered to Expr.decide. The resolution
    rides in the certificate as an authority_chain, and
    verification replays it from the carried graph snapshot.
    The Rizzo demonstration shows the same phrase AMBIGUOUS
    in 1996 and resolved in 1998. What stays open: the graph
    is declared by hand for the demonstrated case; there is
    no harvesting of precedent, no treatment of distinguishing
    or obiter, and certificates still carry their scope line
    so a text-only reading is labelled as one.

31. **Authority hierarchy is not a logic error.**
    PARTIAL (Dec 11, 2026). Semantica now compares readings
    across provisions in the declared structures above: a
    statutory context bundle (semantica/context.py) carries
    sibling sections with pinned hashes into the
    certificate, and the authority graph ranks the courts
    that settled the reading. A hierarchy event is therefore
    represented as a resolution with its premises pinned,
    not as a contradiction and not as silence. What stays
    open: the general priority grammar between arbitrary
    provisions (entry 9's remainder) and any detection of
    hierarchy events in unmodelled text.
    Update (Dec 12, 2026): entry 9's remainder is closed
    by semantica/priority.py (declared links lowered to
    Expr.decide, attested in certificates, Lean mirror in
    lean/LawLib/Priority.lean). Detection of hierarchy
    events in unmodelled text stays open by design: it
    would require extraction inside the proof path.

32. **Evidence checks too weak to mean anything.**
    ANSWERED. Evidence spans are verified against the certificate's
    own source text at exact offsets, and the grounded clause must
    reproduce from the source at verify time. A non-empty-string
    check exists nowhere in the system (falsification suite).

33. **Scale claims substitute for accuracy claims.**
    ANSWERED as discipline. This project publishes coverage as
    measured samples (pilot: 2 of 5) and lists unrun measurements
    as not done (README verification status). No corpus totals are
    claimed anywhere.

34. **The deterministic slice, measured to a fixed standard.**
    PARTIAL, by measurement (Dec 11, 2026). The 80 deterministic
    provisions of benchmark100 were pre-registered with faithful
    models and mutations before the climb. The standard: a
    provision counts only when its compositional reference makes
    the model VERIFIED and every mutation REFUTED
    (benchmark100/run_climb.py, table in benchmark100/CLIMB.md).
    Result: 36 of 80 grounded (36 of the 60 whose models the
    current SIR can express; the other 20 wait on SIR
    arithmetic), 0 false accepts among the 59 mixed and
    open_or_delegated provisions. The 24 expressible provisions
    not grounded are each blocked on a named mechanism:
    clause-scoped modality beyond the "but" path, conditional
    and cessation lowering, branch and case-split regrouping,
    enumeration fragmentation, one fragment whose head sits
    outside the harvested text (cit-s22-1-f), and one suspected
    model error (ita-s81, reported and left as pre-registered).
    The count is published at 36, not rounded up to the target.
    Update (Dec 11, 2026, later the same day): the SIR
    arithmetic extension landed (entry 35), models were
    written for the 20, and 17 of them grounded. The count
    now stands at 53 of 80, still with 0 false accepts. The
    three that did not ground: oas-s12-1 (its model covers
    one case of a three-case text; the sibling cases state
    their own amounts, and a builder returning only the
    modelled case would misstate its span), cpp-s8 (the
    harvested text ends inside paragraph (a); the formula's
    second limb is not in the text), cc-s787 ("two years
    less a day" is a calendar duration, not a fixed day
    count, and the fragment has no calendar-duration term).
    Update (Dec 12, 2026): two of the named mechanisms were
    fixed in their general form, under an explicit
    anti-overfitting constraint (no provision-named builders;
    every mechanism tested on paraphrases that appear in no
    benchmark). A leading "Unless otherwise provided ..."
    header no longer empties the main text at the exception
    split, and cc-s787 now grounds compositionally (it has
    no pre-registered model, so it counts as
    grounded-no-model, not toward the 53). Clause-scoped
    modality now covers subordinate relative clauses, not
    only the "but" path, and clc-s206 grounds; it stays
    not-verified because its model's numeric variables are
    named for its own dates, and supplying those names per
    provision is the per-section engineering this update
    refuses to do. The count stands at 53 of 80, 0 false
    accepts, published as measured.
    A further non-overfitting inspection (Dec 12, 2026)
    re-examined the two named near-misses and added no
    rule: cc-s787's "two years less a day" is a calendar
    duration, and the kernel has no calendar-duration type
    (its dates are points, not periods); adding one for a
    single provision is the per-provision move this
    programme refuses, so the provision stays
    grounded-no-model until a general duration type is
    justified by more than one case. clc-s206's block is
    on the model side (its pre-registered variable names),
    and pre-registered models are not altered. The climb
    was re-run after the priority and definitions work:
    53 of 80, 0 false accepts, unchanged.

35. **Statutory formulas are arithmetic, and arithmetic was
    outside the language.**
    PARTIAL (Dec 11, 2026). SIR terms now cover variables
    and exact rational constants with +, -, * and division
    by a constant, plus min and max over two terms, compared
    term against term, in the parser, the kernel, the SMT
    backend (rational-valued domains included), and the
    certificate encoding (rational values ride as exact
    numerator/denominator pairs in domains and counterexample
    worlds). cvc5 proof production covers the linear integer
    fragment of terms and declines the rest by name. The
    Lean kernel model mirrors the integer fragment of terms;
    rational-valued terms have no Lean counterpart, stated
    in the Lean file's header. The Lean elaboration exporter
    still refuses non-linear Lean bodies by name; it does
    not yet emit term comparisons. 17 of the 20 provisions
    that waited on arithmetic are grounded (entry 34).

36. **The context, canon, and precedent machinery is
    overfit to the one case it was built for.**
    ANSWERED, by measurement (Dec 11, 2026). The charge was
    put to the project after the Rizzo build and answered
    with a litmus test. First the machinery was generalized:
    the canons lost every case constant and now quantify
    over scope predicates declared on the context (protected,
    excluded, scheme), evaluated over any finite domain; a
    third canon (statutory scheme) was added in the same
    general form; competing readings moved from a hardcoded
    hook to a data registry (rules/readings/). Then a
    second Supreme Court case, Bell ExpressVu Limited
    Partnership v. Rex, 2002 SCC 42, in a different field
    (broadcasting, not employment), was run end to end on
    declared data only: a registry entry, a context bundle
    and graph in the example's own directory, and no case
    name or condition in the kernel, context, authority, or
    canon code (a test enforces the absence). All four
    stages reproduce: AMBIGUOUS on the bare phrase, AMBIGUOUS
    in 2001, VERIFIED under the scheme canon, VERIFIED and
    REFUTED under the 2002 precedent. The litmus forced
    exactly one machinery change, and it is a general rule,
    not a case rule: when the filter canons reject every
    competing reading, the one survivor is the selection.
    The standing cost, recorded plainly: each new case still
    needs its readings, context, and graph declared by hand.
    That is the project's discipline (premises are declared,
    never inferred), not a hidden gap.

37. **One hundred demonstrations would prove nothing; the
    benchmark itself must be disciplined.**
    PARTIAL (Dec 12, 2026). The SCLB-100 benchmark exists as
    a framework with its discipline enforced by tests: 100
    Supreme Court of Canada cases across 10 categories,
    split 2 control / 18 dev / 20 val / 60 frozen holdout,
    with splits and expected regimes pre-registered and the
    holdout entries pinned by SHA-256 in a lock file CI
    verifies. A test enforces zero case names in the kernel,
    context, authority, canon, and certificate code. The
    four-stage evaluator reports coverage separately from
    accuracy. Fourteen cases are populated (the 2 audited
    controls, 5 scoped dev models covering the five
    generalized layers, 7 operative-phrase refusal cases)
    and pass every applicable stage, with 0 false
    verifications and 0 invalid certificates accepted. The
    rest of the benchmark is honestly unbuilt: 86 entries
    await a historical text audit before any fixture is
    populated, the validation and holdout splits have never
    been run, and the 3-arm LLM comparison harness is built
    and tested on fixtures but has never made a live call
    (entry 14). The five layers the dev split surfaced are
    general machinery now: bilingual shared meaning, an
    explicit canon priority order with strict penal
    construction as a fallback only, non-retroactivity as a
    temporal rule, tier 5 constitutional invalidation with
    replay, and DocumentContext for contracts on the same
    hash guarantees as statutes.

## The count

- ANSWERED or ANSWERED BY REFUSAL: 21 of 37
- PARTIAL: 16 of 37 (entries 5, 6, 9, 12, 14, 17, 18, 21, 26, 28, 29, 30, 31, 34, 35, 37)
- OPEN GAP: 0 of 37

The one remaining open gap is an unrun measurement, not an
unmodelled dimension. The partial entries share one property:
each is a place where the machinery now exists for a declared,
demonstrated scope, and the register entry names what lies
beyond that scope. Semantica's answer beyond the declared
scope is still to not issue a verdict at all, and to say so
wherever its results are presented.
