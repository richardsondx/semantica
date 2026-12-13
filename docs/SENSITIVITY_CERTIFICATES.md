# Reading a sensitivity certificate

A sensitivity certificate records how fragile one
interpretation bundle's conclusion is. It names the
declared changes that move the conclusion, the premises
that carry it, and the first worlds where two readings
part company. It never picks a winner among defensible
readings.

The engine is semantica/sensitivity.py. The certificates
for the five worked bundles live in
sensitivity/certificates/. The report over the same
material is sensitivity/RESULTS.md. Run
`semantica bundle sensitivity <bundle file>` to print a
summary, or add --json for the full certificate.

## The fields

- interpretation_id and bundle_hash name the bundle and
  pin its content. A certificate whose bundle_hash does
  not match the bundle in front of you describes a
  different bundle.
- baseline states the claim under test: the expression,
  the reading it carries, the claimed scope, the reading
  the authority graph governs at the bundle date, and the
  supported scope with its result.
- variants lists each alternative the engine tested.
  Every variant names its dimension, its basis and its
  evidence label. A variant labelled evidence-supported
  rests on declared material: a precedent, a canon, a
  declared competing reading. A variant labelled
  speculative rests on a weaker basis, such as a declared
  paraphrase. Read a speculative variant as a question,
  not as an equally supported reading.
- witnesses lists each pair of expressions and whether a
  separating world exists. A separating pair names the
  first separating world in the domain's enumeration
  order and the smallest separating world under the
  ordering the certificate's scope states. A pair that
  does not separate agrees on every world in the
  declared domain. The certificate claims nothing
  outside the declared domain.
- premise_sensitivity records four operations per
  premise: remove, weaken, strengthen, replace. Weaken
  and strengthen move the premise's kind one step along
  a declared ladder of evidence kinds. Replace applies
  only where the bundle declares an alternative premise;
  elsewhere the record says not applicable and gives the
  reason.
- premise_ranking orders the premises by the effect of
  removing them, largest first, with ties broken by
  premise id. The first premise in the ranking whose
  effect is above zero is a controlling premise: the
  conclusion rests on it.
- canon_sensitivity records the canon sweep: the
  declared set, each canon alone, and the declared set
  with each canon removed. A canon conflict appears in
  conflicts with both outcomes stated.
- precedent_sensitivity records each authority node's
  removal and each replacement of the governing node.
  A precedent disagreement appears in conflicts with
  both outcomes and the resolution at the bundle date.
- temporal_sensitivity records the conclusion at each
  declared date and lists the change points. A bundle
  that declares no dates records not applicable. No
  date is invented.
- conflicts collects every conflict finding: canon
  conflicts, precedent disagreements, and dependency
  cycles or priority conflicts from the dependency
  graph.
- unresolved_dependencies and evidence_gaps name what
  the bundle leaves open: dependencies whose target
  text is not established, clauses with an open
  disposition, and premises declared as unresolved
  questions.
- stability_classification is one of four labels.
  Robust: no declared single change moves the
  conclusion. Premise-sensitive: a premise change moves
  the conclusion and no change flips the governing
  reading to another named reading. Contradicted: one
  declared change makes a different named reading
  govern, or a conflict stands unresolved at the bundle
  date. Underdetermined: the baseline evidence selects
  no governing reading while declared readings
  disagree, or the claimed scope is insufficient on the
  baseline evidence.
- verification_scope states the material the analysis
  covers. Every number in the certificate holds inside
  that scope only.

## Reproducing a certificate

A certificate carries no timestamp and no random
element. Build the bundle, run the analysis, and the
certificate bytes match the recorded file byte for
byte. The test suite checks this for every worked
bundle, for the JSON-loaded form of each bundle, and
for the report.

## What a certificate does not say

A certificate says nothing about readings the bundle
does not declare, premises nobody stated, or dates no
record carries. A robust classification means the
declared changes leave the conclusion standing. It does
not mean the interpretation is correct. Correctness
against independent ground truth is register entry
G5.3, and it stands unestablished.
