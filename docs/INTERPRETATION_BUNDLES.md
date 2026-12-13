# Reading and challenging an interpretation bundle

An interpretation bundle is one file. It states an
interpretation of a source text and carries the evidence
for that interpretation in the same file. A reviewer reads
the bundle and answers seven questions from the file
alone:

- What does this interpretation claim?
- Which source words support each part of the claim?
- Which meaning was assigned to those words?
- Which premises did the author introduce?
- Which dependencies stay unresolved?
- Which competing readings exist?
- What would cause this interpretation to fail?

## What a bundle carries

The schema version is `interpretation-bundle/1`. The code
lives in `semantica/bundle.py`. A bundle carries:

- the source sections, verbatim, with a hash over them;
- evidence spans that point into those sections by offset;
- the semantic expression and the declared domain;
- the quantities and units the expression uses;
- premises, each with a kind;
- definitions, exceptions and cross-references as declared
  dependencies;
- the interpretive canons and the authority graph the
  interpretation rests on;
- competing readings of the same source;
- a provenance link for every leaf of the expression;
- the claimed verification scope and the review status.

Every premise and every evidence span carries a kind. The
kinds are: direct source evidence, explicitly declared
interpretation, inferred consequence, trusted external
fact, judicially established premise, user-supplied
assumption, unresolved question. The validator rejects a
premise or a span with no kind. The validator also checks
every span against the section text at its offsets, so a
span that quotes words the source lacks fails at load.

Five worked bundles sit in
`examples/interpretation-bundles/`. Builders in
`semantica/bundle_fixtures.py` assemble them from material
the repository already carries: the Rizzo and Bell
ExpressVu contexts and authority graphs, the
lean-condition elector example, and two benchmark100
provisions. A test holds the files and the builders in
step.

## Provenance and coverage

`semantica/provenance.py` builds the provenance graph.
Each node of the expression has a path: the root is
`expr`, and `expr/2/0` names the first child of the third
child. Every leaf of the expression needs a link to at
least one origin: a span, a grounding rule or a premise. A
leaf with no origin is a claim with no stated support, and
the evidence report names it.

The coverage check accounts for the source side. The
bundle author declares the material clauses of the
source. Each clause carries one disposition: grounded,
declared opaque, resolved by external dependency,
explicitly excluded with justification, ambiguous,
unsupported, or unresolved. A clause with no disposition
fails the check. Two dispositions for one clause fail the
check. Two grounded clauses that overlap in one section
are reported, because one piece of text grounding two
clauses leaves the division of the words unstated.

## Dependencies

`semantica/dependencies.py` builds a versioned graph from
the declared dependencies. Each dependency names its
target, the kind of target, the reference form the source
uses, a version and an effective date. The reference forms
are: subject to, despite, notwithstanding, except where,
unless otherwise provided, defined term, nested reference,
and plain.

The engine computes an effective status for each
dependency:

- resolved: the bundle carries the target text verbatim;
- unresolved: the target is named and its text is absent;
- circular: the dependency sits on a cycle;
- conflicting: two priority claims govern each other.

A declared status of resolved counts only when the target
text carries the target, under one standard. The text
must hold real content: at least two words and at least
eight non-whitespace characters. The text must not be a
placeholder. Where the bundle itself carries a section
whose id is the dependency's target, the text must equal
that section's text exactly, the same verbatim check the
validator applies to clause and span texts. A declaration
whose target text fails the standard computes as
unresolved, and the validator names the failure.

A cycle and a conflict are findings. The engine reports
them and selects no winner. The priority forms derive a
governs relation: a subject-to header makes the target
govern the carrying provision, and a notwithstanding
header makes the carrying provision govern the target.
Both directions between one pair make a conflict.

## Scope

A bundle claims a scope: whole-provision or
local-condition. The assessment computes the strongest
scope the evidence supports:

- a clause with no disposition caps the bundle at
  insufficient;
- a material dependency with an effective status other
  than resolved caps the bundle at local-condition;
- full coverage with every material dependency resolved
  supports the whole-provision scope.

Where the evidence falls short of the claimed scope, the
result for that scope reads INSUFFICIENT, and the report
states the strongest supported scope beside it. A local
result always prints as a local result.

The Criminal Code s. 320.14(1)(b) bundle shows the
discipline at work. The paragraph opens with a subject-to
header naming subsection (5). This repository carries the
paragraph text and lacks the subsection (5) text. The
bundle declares the exception dependency as unresolved.
The local model of the two numeric conditions stands. The
whole-provision claim reads INSUFFICIENT, with the
unresolved dependency and the omitted exception guard
named as findings.

## Completeness checks

`semantica/completeness.py` runs nine checks: missing
material clauses, unresolved external dependencies,
unjustified assumptions, unsupported quantities, omitted
exception guards, incompatible effective dates,
unverified external definitions, conflicting authoritative
sources, and entirely opaque interpretations. Each finding
names the bundle item and the consequence, and states
which scope it blocks.

## Challenging a bundle

The CLI group is `semantica bundle`. The certificate
commands keep their own names; the bundle group carries
its own subcommands:

    semantica bundle validate FILE
    semantica bundle explain FILE
    semantica bundle evidence FILE [--json]
    semantica bundle dependencies FILE [--json]
    semantica bundle completeness FILE [--json]
    semantica bundle challenge FILE --remove-premise ID
    semantica bundle challenge FILE --replace-reading FILE
    semantica bundle compare A B [--json]

A challenge works on a copy. The original bundle file and
the original bundle object stay unchanged, and the
verification engine stays untouched. The reassessment runs
through the same assessment function as the first pass, so
a challenge result and a first-pass result come from one
code path.

`--remove-premise` drops one declared premise. The items
that premise alone supports leave with it: authority
nodes, canons, evidence spans, definitions, competing
readings. An item another premise also supports stays.
Dependencies are facts about the source text, so a
challenge leaves every dependency in place. Removing the
premise that carries the Supreme Court node in the Rizzo
bundle changes the governing reading from SCC-contextual
to ONCA-narrow. Removing the premise that carries the
remedial canon leaves the governing reading unchanged.
The challenge output states the result before and after,
and the premises and unresolved dependencies each result
rests on.

`--replace-reading` takes a bundle file. When the file
names a declared competing reading of the bundle under
challenge, that reading becomes the expression. When the
file covers the same source sections, its expression is
adopted. Any other file is rejected.

`compare` places two bundles side by side: each bundle's
expression, claimed and supported scope, governing
reading, and premises, then the agreements and the
disagreements between them.

Every operation is reproducible. The same bundle produces
the same assessment on every run, and a test checks that
property for the Rizzo bundle.

## Limits

A bundle records declared material. The clause list, the
dependency list and the premise list are as complete as
the author made them; the coverage check enforces the
dispositions of the declared clauses and stays silent
about clauses the author never declared. Authority
resolution runs on the declared graph at the bundle date.
Certificates still carry no validity window; the bundle
adds an effective date and an authority window for the
interpretation itself, and register entry G3.3 records
the remaining gap for certificates.
