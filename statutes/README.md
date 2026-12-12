# Statute files

One folder per statute, one file per section, so a formalization
can be read beside the text it claims to state.

## Layout

```
statutes/<jurisdiction>/<act>/<section>.lean
```

- `<jurisdiction>`: the code the repository uses for the legal
  system, for example `ca` for Canada, `ca-on` for Ontario.
- `<act>`: the act's short name in lowercase with hyphens, for
  example `canada-elections-act`.
- `<section>`: the section number as cited, for example `s3` or
  `s44-1-d`. Use the citation form a reader would search for.

Example: `statutes/ca/canada-elections-act/s3.lean`.

## What a statute file carries

Every statute file opens with a header comment that states:

- The official source URI of the text (for Canadian federal
  law, the laws-lois.justice.gc.ca page for the section).
- The date the text was read from that source.
- The exact source text, English and French where both exist,
  in block comments marked `EN:` and `FR:`. The text is copied
  verbatim. A file whose header text differs from the official
  source does not merge.

Below the header, the file states the section as Lean
definitions, importing LawLib modules instead of restating
shared predicates. A typical file is 15 to 30 lines.

## How a statute file is checked

CI compiles the file with Lean: it must build with no `sorry`
and no unapproved axioms. The elaboration bridge exports the
definition, and `semantica check` compares it against the
grounded source text from the header. The certificate must
verify offline. A file that compiles but says something the
text does not say fails the check, which is the point of the
repository: compiling is necessary and not sufficient.
