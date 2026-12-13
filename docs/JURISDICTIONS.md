# Extend Semantica to other jurisdictions

Start with a separate repository and one reproducible question. For example,
a team working on French law could reuse a numerical comparison from Canadian
examples while supplying its own sources and interpretation. Sharing a language
does not establish that two jurisdictions share a legal rule.

## Where changes belong

| Change | Owner |
|---|---|
| Canadian legislation and its English and French readings | Semantica maintainers |
| Shared checker fixes, general LawLib primitives and reusable interfaces | Semantica maintainers, through a focused pull request |
| Other jurisdictions’ sources, local readers, interpretive rules, precedents and benchmarks | Independent project maintainers |

A temporary fork is useful to prototype an engine change. Reduce it to a
jurisdiction-neutral failing test and propose the fix separately through
[Steward](../CONTRIBUTE.txt). Keep the local project usable against a pinned
revision and test upgrades before adopting them.

## Try the checker outside Semantica

Run this in a fresh directory with Python 3.11 and Git. The example pins a
tested revision because the Python interface can change. It compares two
manually supplied rules for whole years from zero through ten.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install "git+https://github.com/richardsondx/semantica.git@bcae47cf5e49be809dca2624cf3631b74f8b53a0"
.venv/bin/python - <<'PY'
from semantica.kernel import check_equivalence
from semantica.parser import parse_expression
from semantica.sir import int_domain

result = check_equivalence(
    parse_expression("years >= 5"),
    parse_expression("years > 5"),
    int_domain("years", 0, 10),
)
assert result.state == "REFUTED"
assert result.counterexample == {"years": 5}
print(result.state, result.counterexample)
PY
```

The readings disagree at five years. The checker has no basis for choosing
which reading governs. No statute was parsed in this example.

There is no automatic extension loader. [Rule packs](../semantica/rulepacks.py)
test existing readers. A JSON file alone cannot add a language. Keep local
parsing in your project and pass explicit formal expressions to the checker.
Review each [LawLib module](../lean/LawLib/LawLib.lean) before reuse. Some
encode Canadian concepts. The [statute validator](../tools/check_statutes.py)
expects English and French text, so define local source checks in your project
instead of supplying placeholder translations.

## What to publish with a result

1. Identify the jurisdiction, language, official citation, version, effective
   dates and any applicable decisions. Explain precedence, exceptions and
   unresolved references. Keep competing interpretations distinguishable.
2. Record each premise, the input domain and who proposed the reading.
   Include a matching example, a counterexample and an unsupported case.
   Decline a conclusion if a necessary dependency is missing.
3. Publish the pinned revision, commands and results. Run the examples in
   your own CI. Report which claims Lean actually checked and which tests
   exercised the implementation. Passing checks cannot establish that a
   translation is faithful or that a cited authority governs.
4. Name the maintainer and explain how to challenge a reading or report an
   amendment. Label legal review **unreviewed** unless you can document
   the reviewer, scope, source version and date. Technical checks and
   legal review are independent. Semantica does not endorse external readings.
