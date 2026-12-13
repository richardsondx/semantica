# Interpretation bundles

One JSON file per worked interpretation. Each file follows
the `interpretation-bundle/1` schema in
`semantica/bundle.py`. The builders in
`semantica/bundle_fixtures.py` generate these files from
material the repository already carries, and
`tests/test_interpretation_bundles.py` holds the files and
the builders in step.

- `rizzo-1998.json`: the disputed phrase from Rizzo &
  Rizzo Shoes Ltd. (Re), [1998] 1 S.C.R. 27, with its
  declared context and authority graph.
- `bell-expressvu-2002.json`: the disputed phrase from
  Bell ExpressVu Limited Partnership v. Rex, 2002 SCC 42,
  with the s. 2 definition carried as a resolved
  dependency.
- `cea-s3-elector.json`: Canada Elections Act s. 3, the
  lean-condition example sentence.
- `ita-s162.json`: Income Tax Act s. 162(3), a local
  penalty model with the s. 150(3) duty declared as an
  unresolved dependency.
- `cc-s320.14.json`: Criminal Code s. 320.14(1)(b), whose
  whole-provision claim reads INSUFFICIENT because the
  subsection (5) exception text is absent from this
  repository.

Read `docs/INTERPRETATION_BUNDLES.md` for the guide to
reading and challenging a bundle.
