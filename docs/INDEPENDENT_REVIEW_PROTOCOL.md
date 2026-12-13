# Independent review protocol

This document describes the protocol for building an
independently reviewed semantic reference corpus, and the
current status of that work.

## Current status

No independent review has taken place. No reviewer has been
recruited. No reference bundle exists for the SCLB validation
or holdout splits. Evaluation there stands at 0 of 20 and 0
of 60. Register entries G5.2 and G5.3 record these facts.

Prompt 4 of the programme built the protocol machinery. It
did not run a review, and it recruited nobody. The machinery
is:

- semantica/review.py: reviewer records, blind assignments,
  independent formalizations, an audit trail, and reviewer
  agreement computed from recorded formalizations only. A
  case earns the state reviewed by derivation from those
  records. No code path sets the state directly.
- semantica/taxonomy.py: the disagreement classes and the
  adjudication record shape.
- benchmark_sclb/completion_queue.py: the SCLB-100
  completion queue, with one state per topic derived from
  repository facts.
- benchmark_sclb/corpus.py: the split selection record, the
  freeze record, and the access log.
- benchmark_sclb/scoring.py: the scoring harness. It scores
  reviewed cases only. With no reviewed cases it reports
  every metric as not measurable, with zero denominators.
- benchmark_sclb/ground_truth_report.py: the status report
  at benchmark_sclb/GROUND_TRUTH.md, generated from the
  recorded data.

The recorded review store, benchmark_sclb/review_records.json,
holds no reviewers, no assignments and no formalizations.
The slots are empty. Any document that describes an
independent review as done is wrong.

## Roles

- Two domain reviewers. Each interprets the source alone,
  before seeing any system output.
- One formal methods reviewer. This reviewer checks that a
  formal representation matches the annotated reading.
- One adjudicator. This person resolves factual errors and
  records genuine disagreements. The adjudicator never forces
  consensus where two readings stay defensible.
- One evaluation custodian. This person freezes the reference
  material, holds the bundles, and administers blind runs.

For bilingual Canadian legislation, the panel needs reviewers
who can assess both authoritative language versions.

## Rules of independence

- Reviewers work without seeing Semantica output, expected
  verdicts, phrase maps, or each other's first answers.
- The people who write grounding rules stay off the panel for
  the cases those rules will be scored on.
- Every review records the reviewer role, qualifications,
  conflicts, date and scope.
- Nobody invents a reviewer, an agreement or an attestation.
  A bundle with invented metadata is a fabricated result, and
  the blind runner treats metadata as attested, so the
  protocol carries the honesty burden.
- Original annotations and the adjudication history are kept.
  A disagreement is data. It is classified, and it stays in
  the bundle.

## Case categories

- Determinate cases carry an exact formal predicate as the
  reference.
- Context-dependent cases carry a predicate plus its declared
  dependencies.
- Ambiguous cases carry the set of admissible interpretations
  and the facts where they disagree.
- Open-textured cases carry an expected abstention, or an
  explicit unresolved judgement with its reasons.
- A judicial outcome, where one exists, is recorded as
  evidence about an authoritative resolution. It sits beside
  the semantic readings. It does not erase them.

## Bundle requirements

The blind runner in benchmark_sclb/blind.py accepts a pack
only when the pack covers its whole split, pins the frozen
manifest hash, and gives each case a source, a source hash, a
historical date, an audited text status, a rationale and two
distinct reviewers. The development validator refuses holdout
bundles outright. tests/test_sclb_validator.py and
tests/test_integrity.py guard these rules.

## Reporting

A completed review reports correct verifications, false
verifications, incorrect refutations, appropriate abstentions,
excessive abstentions, ambiguity recognition, dependency
completeness, reviewer disagreement and performance by
category, each with its denominator. The report separates
system performance from disagreement inside the reference
standard itself.
