# Criticism register: formalizing law in Lean (draft)

Every distinct criticism or weakness raised against formalizing law in
Lean and against the recent wave of projects (Lexifina lean-us-law,
lean-canadian-law, and similar), collected in one place. Each entry
gives the claim in plain words, who made it and where, a concrete
example when the source gives one, and what a system would have to do
to answer it.

This register does not evaluate Semantica. It is the list of charges.
The mapping from charges to answers happens separately.

Source note: x.com is blocked to direct fetching from this
environment. The three X threads below are cited by their URLs, with
wording taken from the project record's summaries of those threads.
All other entries come from pages read directly during this pass:
Bommarito's post and demo description, the OpenClassActions analysis,
Hacker News discussion of the Lexifina posts, the Legalis-RS account,
the LegalLean paper, and secondary coverage of Lexifina's counts.

## 1. The law is stored as strings, not encoded as meaning

- Claim: In the flagship projects, each rule is a record whose actor,
  action, conditions, exceptions, timing, amount and scope are plain
  text strings. The Lean proofs then cover bookkeeping: entries attach
  to provisions, cited targets exist, subdivision indices line up.
  You could rewrite a dollar cap or invert an exception inside a
  record and Lean would still build green, because the operative
  content was never inside the logic.
- Source: Maaz (@mmaaz_98), X thread,
  https://x.com/mmaaz_98/status/2130481716825579639 ; Michael
  Bommarito, "what it would mean to compile the law",
  https://michaelbommarito.com/blog/compiling-the-law/ (on
  `UsLaw/Kernel/Norm.lean` at Lexifina's pinned commit).
- Example: Bommarito: a `Norm` record assigns a category, while the
  actor, action, conditions, exceptions, timing, amount and scope are
  all `String` or `List String`.
- What answering it requires: the operative clauses themselves must
  be encoded as typed logic (quantities, comparators, conditions,
  exceptions), with strings kept only as quoted evidence, and the
  checker must be able to fail when the logic changes while the
  strings stay the same.

## 2. The headline findings came from readings, and the checker is credited for them

- Claim: The semantic findings (contradictions, conflicting rules,
  circular definitions) were produced by LLM or human reading passes.
  The proof checker only verified structural facts and, for reading
  findings, that a quoted evidence snippet is non-empty. Presenting
  the totals as found by formal verification misstates where the
  evidence came from.
- Source: Maaz, X thread above; Bommarito, post above (on
  `UsLaw/Kernel/Fault.lean` and `results/logical.csv`); Legalis-RS,
  "Law Is Not Source Code",
  https://kitasanio.medium.com/law-is-not-source-code-and-thats-exactly-why-it-needs-a-compiler
- Example: In Lexifina's pinned results file, 1,514 of 1,516 logic
  faults are tagged `reading`, 2 are tagged `mechanical`, and zero
  are tagged `proved`.
- What answering it requires: every finding carries its evidence
  class (proved by the kernel, mechanical check, official note,
  reading), and only kernel-checked results are described as proved.

## 3. Nobody checks that the encoding says what the statute says

- Claim: The translation from legal text to formal statement is the
  step where meaning is won or lost, and it is the step with no
  checker. A proof about the encoding is a proof about the encoder's
  reading, not about the law.
- Source: Hacker News discussion of "Formally detecting logical
  errors in US law", https://news.ycombinator.com/item?id=50802410
  ("How did they translate the law into lean? ... how did they
  validate that the lean encoding is correct?"); the same objection
  was put to lean-canadian-law directly in December 2026 ("who's
  checking the lean statement actually says what the statute says?").
- Example: The HN commenter reports the same wall in a Japanese law
  formalization project: translation validation, not proving, is the
  biggest issue.
- What answering it requires: an independent faithfulness check of
  each encoding against its source text, separate from the proof
  check, with the source quoted and every condition, exception,
  number and date accounted for.

## 4. One sentence can carry several valid parses, and the encoder silently picks one

- Claim: Legal sentences often support more than one grammatical
  reading. A formalization has to choose one before it can be
  written down. If the choice is silent, the model presents one
  contested reading as the law.
- Source: Hacker News discussion above ("What about multiple valid
  parses of the same sentence?"); OpenClassActions, "Can Software
  Find Logical Errors in US Federal Law?",
  https://openclassactions.com/blog/software-logical-errors-us-federal-law-lean.php
- Example: In Facebook, Inc. v. Duguid (2021), the US Supreme Court
  had to decide whether "using a random or sequential number
  generator" in the TCPA modifies both "store" and "produce" or only
  "produce". Courts split for years before the ruling.
- What answering it requires: competing parses are represented as
  competing interpretations, and a claim that depends on the choice
  is reported as ambiguous, with the disagreeing case shown, instead
  of being settled by the encoder.

## 5. Definition scope is unclear: the same term is not the same term everywhere

- Claim: Statutes define terms for a chapter, a part, or one section.
  Two provisions using one word may be using two different defined
  terms. A checker that treats the word as one global term invents
  conflicts and misses real ones.
- Source: Hacker News discussion above ("unclear scope of
  definitions (are these two things the same, or different?)");
  OpenClassActions, post above.
- Example: OpenClassActions: a definition can apply in one chapter
  and not another, so two rules that look contradictory side by side
  may never collide in a real case.
- What answering it requires: every defined term carries its scope,
  definition resolution respects scope, and cross-scope mismatches
  are not reported as contradictions.

## 6. Open texture: core words have a settled centre and an unsettled edge

- Claim: Following Hart's analysis in The Concept of Law, legal
  concepts have a core of settled meaning and a penumbra of
  uncertainty. A formalization that does not distinguish the two
  zones misrepresents where its own confidence ends: a verdict that
  rests on a contestable judgment looks identical to one that rests
  on arithmetic.
- Source: LegalLean paper, "Verified Legal Reasoning: From Natural
  Language to Formal Proof",
  https://legal-lean.aguilar-pelaez.co.uk/paper.html ; Clint Ehrlich,
  X thread, https://x.com/ClintEhrlich/status/2131207029532639680
- Example: LegalLean: when a compliance system returns
  "non-compliant", the user cannot tell whether the verdict rests on
  a verifiable ground (a payment was not made) or a contestable one
  (a property may not be a "qualified residence").
- What answering it requires: open-texture predicates are marked as
  undetermined at the point of encoding, verdicts state which zone
  each step rests on, and the system abstains on the penumbra instead
  of assigning it a Boolean.

## 7. Some key terms get their meaning from outside the text entirely

- Claim: Words like "sufficient" in a regulation point at industry
  practice, regulator judgment and case-by-case facts. The written
  text does not contain the standard, so no amount of text processing
  can extract it.
- Source: Ben Sovocool, quoted in Clint Ehrlich's X thread above.
- Example: 17 CFR 23.154(c) gives a lookup table for initial margin,
  which is easy to formalize. The alternative method in 23.154(b)
  requires risk factors "sufficient to measure all material price
  risks". Sovocool: sufficiency is external to the written text, and
  it is where all the action in the regulation is.
- What answering it requires: such terms are treated as inputs to be
  determined by the named institution or practice, recorded as
  undetermined in any output, never derived by the checker.

## 8. Ambiguity is often deliberate, and removing it changes the law

- Claim: Drafters use open words on purpose, so a statute can absorb
  situations they did not foresee. Pinning "reasonable", "unfair" or
  "material" to one formal meaning does not describe the law more
  precisely; it produces a different law.
- Source: OpenClassActions, post above; Legalis-RS, post above
  ("Ambiguity Is Not a Bug, It Is the Design").
- Example: OpenClassActions: words like "reasonable", "unfair" or
  "material" leave room for courts and agencies to apply a statute to
  situations its drafters did not foresee.
- What answering it requires: the system preserves deliberate
  ambiguity as a reported state, flags it for human decision, and
  never resolves it silently during encoding.

## 9. Apparent conflicts are dissolved by canons of construction

- Claim: Courts hold standing rules for apparent conflicts: a
  specific provision controls over a general one, a later statute
  controls over an earlier one. Two rules that cannot both be true
  under flat logic may both be law, with a priority rule deciding
  which governs a case.
- Source: OpenClassActions, post above.
- Example: OpenClassActions: "Long-standing canons of interpretation
  say that a specific provision controls over a general one, that a
  later statute controls over an earlier one."
- What answering it requires: priority relations (specificity,
  later enactment, authority level) are part of the model, and a
  conflict is only reported after the applicable priority rules fail
  to dissolve it.

## 10. The false contradiction: overlapping floors are consistent

- Claim: A reported semantic contradiction in the flagship project
  was not a contradiction. Two waiting periods, 24 hours and 5 days
  (120 hours), were flagged as conflicting, but waiting 144 hours
  satisfies both. The error was in the reading, and it was published
  as a defect in the law.
- Source: Maaz, X thread above; Bommarito, post above (21 CFR
  520.441(d)(4)(iii)(C), promulgated at 88 FR 16543).
- Example: Bommarito: "two overlapping floors stay logically
  consistent unless another rule compels you to act during the gap."
  A solver separates this case (satisfiable) from a genuinely
  impossible interval such as 26 CFR 1.6038-2(a)(3), which requires a
  date both on or after December 31, 1982 and before December 31,
  1963 (unsatisfiable).
- What answering it requires: before anything is called a
  contradiction, a solver must either produce a satisfying witness
  (which refutes the claim) or prove unsatisfiability over the whole
  domain (which supports it).

## 11. Boundary and comparator flips change outcomes at exactly one point

- Claim: The same figure appears in one section with different
  comparators. Copying the figure without its exact comparator
  produces code that is wrong at exactly the threshold value, the
  case most likely to be litigated.
- Source: Bommarito, post above.
- Example: 18 U.S.C. 1030 uses $5,000 three ways: "not more than
  $5,000" (at most), "exceeds $5,000" (strictly greater), and
  "aggregating at least $5,000" (at least). At exactly $5,000 the
  loss clause fires and the value clause does not. In Axeyum's own
  testing, a decision table that used at-least where the statute
  says exceeds moved a first offence from a 1-year to a 5-year
  maximum at exactly $5,000.
- What answering it requires: comparators are lifted exactly from
  the text, and every threshold rule is tested at the threshold
  value itself, on both sides.

## 12. Unit and scale errors pass every formal check

- Claim: An encoding can be internally consistent, pass an LLM
  review pass, and agree across two execution engines, while a
  quantity is off by a factor of 100 because dollars and cents were
  mixed. Formal checks validate the model against itself, not
  against the statute's numbers.
- Source: Bommarito, post above.
- Example: A Title 5 retirement definition (5 U.S.C. 8461, referring
  to 8331(1)) sets a pay threshold of "not less than $3,000" in each
  of three consecutive years. The model encoded 300,000 while
  describing inputs as cents. A boundary test feeding exactly $3,000
  for 1955, 1956 and 1957 returned false and exposed the bug.
- What answering it requires: quantities carry declared units, and
  boundary tests are generated from the statute's own stated numbers
  (at the value, one unit below, one unit above), not only from the
  model's internal values.

## 13. A checker hooked to a wrong spec rewards the wrong thing

- Claim: If an AI training loop is hooked to a formal checker, and
  the spec it checks against is a misformalization, the loop rewards
  models for satisfying the wrong spec. A green build proves
  internal consistency and leaves faithfulness to the statute
  untested.
- Source: Bommarito, post above.
- Example: Bommarito: "you end up rewarding models for passing a
  misformalized spec. a green build checks internal consistency,
  while leaving faithfulness to the statute untested."
- What answering it requires: faithfulness of the spec to the source
  is checked by a route independent of the consistency checker,
  before the checker's verdicts are used as a reward or a gate.

## 14. At scale, compiled rules answered worse than direct reading

- Claim: In the most careful published benchmark of LLM-assisted
  formalization, the compiled rules matched the answer key less
  often than simply asking an LLM to read the text, and abstained or
  answered "depends" far more often. Formalization at scale is
  currently a bottleneck, not an upgrade, unless its accuracy is
  measured shape by shape.
- Source: Bommarito, post above (Title 3 pilot, 319 pre-registered
  cases across 58 sections).
- Example: Compiled rules matched the key on 218 of 319 cases
  (68.3%); direct LLM reading matched 297 (93.1%). Compiled rules
  returned "depends" 67 times where the key was definite; direct
  reading did so 17 times.
- What answering it requires: published accuracy measurements per
  provision shape, with abstentions counted, and coverage claims
  limited to shapes with measured accuracy.

## 15. Missing facts must produce "unknown", not a guess or a default

- Claim: When a required fact is missing, rule engines in this wave
  have defaulted silently (for example treating a missing value as
  zero) or forced a definite answer. Three different situations get
  collapsed: the provision was never modelled, a fact is missing,
  and the legal term itself is open.
- Source: Bommarito, post above (the 4 U.S.C. 2 demo and the
  "honest abstention" target).
- Example: 4 U.S.C. 2 sets the flag-star date for a newly admitted
  state. Given admission on December 20, 2027, the answer computes
  (July 4, 2028). Given admission "during 2027" with no month or
  day, the correct output is unknown, because the answer diverges
  before and after July 4.
- What answering it requires: a first-class unknown state that
  distinguishes unmodelled provision, missing fact, and genuinely
  open term, with no silent defaults anywhere in evaluation.

## 16. Level confusion: a citation linker is announced as compiled law

- Claim: Five different layers of work (source provenance, outline
  and reference graph, typed quantities and definitions, executable
  rules, facts and judgment) get collapsed under one phrase,
  "formalizing the law". A project that proves the reference graph
  is then heard as having compiled the rules, which misleads
  researchers and policy makers about how much semantic work is done.
- Source: Bommarito, post above (the five-level ladder).
- Example: Bommarito: "calling a citation linker a compiled legal
  code gets in the way of building those bridges, because it tricks
  both AI researchers and policy makers into thinking the hard
  semantic work is already done."
- What answering it requires: every published result states which
  layer it belongs to, and headline claims use the weakest layer
  actually achieved.

## 17. The source text itself may not be the law

- Claim: Pipelines are built on convenient electronic compilations
  (such as eCFR), which are unofficial editorial products. A strange
  sentence found there may be a conversion glitch downstream, or a
  genuine error in the promulgated text, and only provenance work
  tells which.
- Source: Bommarito, post above (Level 0).
- Example: 26 CFR 1.6038-2(a)(3) requires a taxable year ending
  "on or after December 31, 1982 and before December 31, 1963". The
  1963 date is no OCR glitch: it was printed in the original July 24,
  1985 Federal Register (T.D. 8040, 50 FR 30163) and still sits in
  the 2025 CFR.
- What answering it requires: every encoded provision is anchored to
  the promulgated source (Federal Register, Statutes at Large, or
  the official dated XML), with point-in-time provenance recorded.

## 18. The contested question sits upstream of every computation

- Claim: Real cases turn on predicates like "without authorization"
  that courts fight over. Every downstream check starts after a
  human settles that predicate. A system that encodes it as an
  ordinary Boolean hides the exact place where the case is decided.
- Source: Bommarito, post above (Level 4, on the CFAA and Van Buren
  v. United States).
- Example: Bommarito: "almost no CFAA lawsuit turns on whether the
  penalty table has a > or >= at $5,000. real cases live or die on
  whether someone's access to a computer was 'without authorization'
  or 'exceeds authorized access', the exact statutory boundary the
  Supreme Court argued over in Van Buren."
- What answering it requires: contested predicates are declared
  inputs, visibly marked as settled by a named human or institution,
  and no verdict presents itself as settling them.

## 19. A machine verdict carries no legal weight by itself

- Claim: A statute means what courts hold it means. Software can
  flag a conflict or a broken reference; only a legislature can
  amend the text and only a court can decide how it applies. Turning
  a calculation into a debt, a denied benefit or a penalty is an
  institutional act.
- Source: OpenClassActions, post above (FAQ: "Does an error found by
  software change what a law means? No."); Bommarito, post above
  (Level 4, contestability target).
- Example: Bommarito's proposed rule: when a system relies on
  compiled rules to affect someone's rights, the relying party
  should have to put the rule encoding, the input facts and the
  execution trace on the table for the person affected.
- What answering it requires: outputs are framed as checkable
  evidence with the encoding, facts and trace disclosed, and carry
  an explicit route to contest them.

## 20. The published counts do not reconcile with each other

- Claim: The flagship project's own documents give different totals
  for the same findings, with no explanation of the gap. Numbers
  that cannot be reproduced from the artifacts cannot be trusted as
  measurements.
- Source: Coverage in TechWhoKnows, "Lexifina Says It Put US
  Federal Law Into Lean and Found 65,288 Faults",
  https://techwhoknows.com/business/lexifina-says-it-put-us-federal-law-into-lean-and-found-65-288-faults-1-516-of-them-in-logic ;
  Legalis-RS, post above.
- Example: The blog post gives 2,365 logic errors holding on a
  second reading; the repository README gives 1,516 logic faults.
  The blog's category counts add to 67,422; the README's total is
  65,288. Neither page explains the difference.
- What answering it requires: one counting method, applied to
  published artifacts, so any reader can reproduce every headline
  number.

## 21. Findings were withdrawn after publication because the parser was wrong

- Claim: Hundreds of announced defects were later withdrawn because
  the project's own parsing pipeline had misplaced paragraphs and
  misread structure. Defects in the tool were published as defects
  in the law.
- Source: Bommarito, post above (on Lexifina's change log).
- Example: After publication, Lexifina withdrew 190 proved
  inactive-reference findings, 243 circular-definition flags, 66
  definition conflicts and 45 CFR faults caused by
  paragraph-placement bugs.
- What answering it requires: findings carry the method and version
  that produced them, tool-side parsing errors are a named category
  distinct from defects in the law, and withdrawals are published
  with the same prominence as findings.

## 22. Grammar scope disputes are real cases, and they are not contradictions

- Claim: Some of the most consequential wording disputes turn on
  what a phrase attaches to, or on a missing comma. Neither text is
  self-contradictory; the problem is that the grammar admits two
  structures. A contradiction-hunter has nothing to find here, and a
  formalizer has to choose a structure before encoding.
- Source: OpenClassActions, post above.
- Example: Maine's overtime law exempted work in "the canning,
  processing, preserving, freezing, drying, marketing, storing,
  packing for shipment or distribution of" certain foods. In
  O'Connor v. Oakhurst Dairy (2017), the missing serial comma made
  the exemption ambiguous between packing (for shipment or
  distribution) and distribution itself. The drivers won; the case
  settled for a reported $5 million; Maine rewrote the list with
  semicolons.
- What answering it requires: grammatical ambiguity is detected and
  reported as ambiguity, with both structures shown, never encoded
  as one structure without a note.

## 23. Quantifier scope is a transcription error no type checker catches

- Claim: Turning prose into logic invites scope mistakes: "for every
  x there is a y" written as "there is a y for every x", negation
  placed over the wrong clause, conditions dropped. The result type
  checks and proves cleanly, and says something different from the
  source.
- Source: General formalization critique, stated for Lean in "Are
  Lean-Verified Theorems Absolutely Correct?",
  https://kongchang.com/en/articles/are-lean-verified-theorems-absolutely-correct-don-t-be-misled-by-formalization ;
  the dropped-negation form of this error is the mechanism behind
  entry 10's false contradiction debate.
- Example: The article lists quantifier scope errors, implicit
  assumptions left unstated, and type mismatches from natural
  language ambiguity as transcription errors that pass checking
  undetected.
- What answering it requires: the logical skeleton of each encoding
  (quantifiers, negation placement, conditions) is accounted against
  the source text, item by item, by a checker or reviewer who did
  not produce the encoding.

## 24. Legal rules are defeasible: exceptions defeat them without contradicting them

- Claim: A statute states a rule and then exceptions, defences and
  overriding provisions elsewhere. In flat classical logic, rule
  plus exception looks like a contradiction, or the exception gets
  dropped during encoding. In law, the exception defeats the rule
  for its cases and both stand.
- Source: Academic literature on defeasible and deontic logic,
  summarized in the LegalLean paper above (Governatori's Defeasible
  Deontic Logic); the dropped-exception failure is a standard
  finding category in the law formalization debate.
- Example: A prohibition with a statutory defence (for example, an
  entry prohibition with an accompaniment exception) is one rule
  with a defeating condition, not two rules in conflict.
- What answering it requires: exception structure is preserved in
  the representation, an encoding that drops an exception is
  detectable as a semantic difference, and rule-plus-exception is
  never reported as a contradiction.

## 25. Duty, permission, prohibition and power are different things

- Claim: Legal language distinguishes what must be done, what may
  be done, what must not be done, and who has the power to change
  legal relations. Encodings that flatten all four into plain
  true/false conditions lose the difference between "may" and
  "must", and cannot state contrary-to-duty structure (what follows
  when a duty is breached).
- Source: Academic deontic logic literature; reflected in the typed
  rule categories (duties, permissions, definitions, penalties) that
  Lexifina itself reports using, per OpenClassActions above.
- Example: A filing rule that says an agency "may extend" a deadline
  grants a discretion. Encoded as "the deadline is extended", a
  permission has become a fact.
- What answering it requires: modality is preserved in the
  representation and in every verdict, and a change of modality
  during encoding counts as a semantic error.

## 26. Law changes over time, and a model without dates proves things about dead text

- Claim: Provisions are enacted, amended, moved and repealed. A
  formalization that does not carry validity windows can prove
  properties of a text that is no longer in force, and references
  rot as later laws move their targets.
- Source: Lexifina's own findings as reported by OpenClassActions,
  post above; academic literature on point-in-time legislation.
- Example: Lexifina counts 5,934 references that broke after they
  were written, when a later law moved or repealed the target. Its
  leading case: the 2014 law that moved the national park statutes
  from Title 16 to a new Title 54 left 286 references using the old
  Title 16 numbers.
- What answering it requires: every rule and reference carries
  effective dates, checks run against a stated point in time, and
  results name the version of the law they describe.

## 27. Indexicals and relative dates have no meaning without an anchor

- Claim: "Within 30 days" means nothing until the anchor event is
  fixed: 30 days from filing, from notice, from the offence, from
  discovery. Encoders pick an anchor silently, and different picks
  produce different deadlines that all type check.
- Source: Academic literature on indexicality in legal language;
  deadline computation is one of the mathematical cores Bommarito
  lists for Level 2 and 3 work in the post above.
- Example: A limitation or response period stated as "within 30
  days after the day on which the notice is given" turns entirely
  on which event counts as the giving of notice.
- What answering it requires: every relative time expression is
  resolved to a declared anchor event in the encoding, or flagged
  as unresolved, and the anchor choice is visible in the output.

## 28. Vague predicates have borderline cases where any sharp line is an invention

- Claim: Predicates like "prompt", "substantial" or "near" admit
  borderline cases (the sorites problem). Any cutoff the encoder
  writes down is a new rule the legislature never enacted, and
  verdicts near the cutoff present invention as discovery.
- Source: Academic literature on vagueness; Hart's penumbra, entry
  6, is the same phenomenon described from the legal side.
- Example: A duty to act "promptly" after an event: one day clearly
  qualifies, one year clearly does not, and no text in the statute
  fixes the day where it flips.
- What answering it requires: borderline zones are represented as
  zones, verdicts inside them are marked contestable, and no
  invented cutoff is ever presented as the statute's own line.

## 29. In bilingual and bijural systems, the two official texts can diverge

- Claim: Canadian federal law is enacted in English and French, both
  authoritative. A formalization built from one version hides every
  place where the two versions differ in structure or meaning, and
  those places are exactly where a second independent text could
  have caught an encoding error.
- Source: lean-canadian-law's own published counts (3,329 structural
  differences between the English and French versions), recorded in
  the project's December 2026 reporting; the shared-meaning rule for
  bilingual statutes is stated in R. v. Daoust, 2004 SCC 6.
- Example: The Canada Elections Act states elector age in both
  versions; a threshold encoded from one version can be checked
  against the other, and a divergence between the versions is a
  finding about the law, not about the encoder.
- What answering it requires: both versions are encoded
  independently and checked against each other and against the
  formalization, and divergences are reported as findings with the
  two texts quoted.

## 30. Meaning moves after enactment, through precedent and interpretation

- Claim: What a provision means in force today includes how courts
  have read it. A formalization of the bare text, however faithful,
  can be a faithful model of a meaning no court would now apply.
- Source: OpenClassActions, post above ("A statute means what courts
  hold it means"); academic literature on precedent and statutory
  interpretation.
- Example: The TCPA autodialer definition meant one thing in
  practice for years of split lower-court rulings and another after
  Duguid settled the reading in 2021, with the text unchanged.
- What answering it requires: meaning claims are dated and sourced,
  governing interpretations are attached to the provisions they
  govern, and a text-only reading is labelled as text-only.

## 31. A conflict between levels of authority is not a logic error

- Claim: Constitutions override statutes, statutes override
  regulations, and regulations override guidance. Two rules that
  cannot both be followed are often simply a hierarchy working as
  designed. A checker without authority levels reports the legal
  order's normal operation as thousands of contradictions.
- Source: Academic literature on legal hierarchy and norm conflicts;
  the canon discussion in OpenClassActions above is the
  within-statute form of the same point.
- Example: A regulation that conflicts with its enabling statute is
  invalid to the extent of the conflict. That is a hierarchy
  outcome with a known legal consequence, not a drafting mistake of
  the same kind as a broken cross-reference.
- What answering it requires: authority level is part of each rule's
  identity, cross-level conflicts are reported as hierarchy events
  with their legal consequence, and only same-level, same-scope,
  same-time conflicts are candidates for contradiction.

## 32. The evidence check can be too weak to mean anything

- Claim: In the flagship project, a reading-based finding is
  supported, inside the formal system, by checking that its quoted
  evidence string is non-empty. A quote that does not support the
  claim passes. The formal wrapper then lends the finding a
  credibility its evidence never earned.
- Source: Maaz, X thread above; Bommarito, post above (on
  `Fault.lean` separating proved structural faults from `reading`
  evidence).
- Example: Bommarito: in the Fault kernel, Lean "only checks that
  the quoted snippet is nonempty" for reading evidence.
- What answering it requires: evidence spans are verified against
  the source at their exact offsets, and a finding states what its
  evidence actually establishes, no more.

## 33. Scale claims substitute for accuracy claims

- Claim: The announcements lead with corpus size (hundreds of
  thousands of sections, millions of rules) as if coverage were the
  achievement. Coverage of a corpus by unvalidated encodings
  multiplies the translation problem in entry 3 by the size of the
  corpus, and placeholder entries generated for unread subdivisions
  count toward the same totals as read ones.
- Source: Bommarito, post above (on `tools/gen_rules.py` generating
  placeholder entries and matching coverage theorems for unread
  subdivisions, explicitly tagged unread); Hacker News discussion
  above.
- Example: Bommarito: the generator "even generates placeholder
  entries and matching coverage theorems for unread subdivisions
  (explicitly tagged unread)".
- What answering it requires: read, unread and placeholder portions
  of any corpus are counted and reported separately, and accuracy
  claims are made per measured sample, never inferred from totals.
