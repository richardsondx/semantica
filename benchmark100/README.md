# Benchmark 100: method and metrics

## What this corpus is

`provisions100.json` holds 139 real provisions from Canadian federal statutes
(100 core provisions plus a 55-provision extension from the same ten acts,
with 16 duplicates between the two harvests removed).
Each entry is one provision: a whole short section, one subsection, or one
numbered paragraph with its opening words.
The text is verbatim from the official source.
Each entry carries a prediction, GROUND or REFUSE, and a one-line reason.

## Sources

All texts come from the Justice Laws website (laws-lois.justice.gc.ca),
section pages such as
`https://laws-lois.justice.gc.ca/eng/acts/e-2.01/section-3.html`.
Texts were fetched and read on December 11, 2026.
The entries spread across ten acts:

- Canada Elections Act
- Criminal Code
- Income Tax Act
- Canada Labour Code
- Old Age Security Act
- Employment Insurance Act
- Citizenship Act
- Immigration and Refugee Protection Act
- Canada Pension Plan
- Food and Drugs Act

Sections were picked to favour numbers: ages, hours, days, weeks, money,
percentages, deadlines, and caps.
Plainly complex provisions were also picked on purpose: definitions,
cross-references, exceptions, formulas, and discretionary powers.
Where a section has subsections, the entry takes subsection (1) or a single
numbered paragraph, and the `section` and `note` fields say which part was
taken.

## How the predictions were made

Every prediction was written from reading the text, before any Semantica run
against this corpus.
The prediction rule is the grounding coverage Semantica has today.
Semantica grounds only these shapes:

- a whole-clause age or hours threshold stated as a full sentence
  (at least, more than, at most, or less than N years old, or N hours per week)
- the entry-rule shape (shall not enter unless accompanied by)
- "is N years of age or older"
- "has attained the age of N years"
- the French "a N ans ou plus" shape

The last three shapes ground only when the side conditions are the declared
opaque conditions: citizenship, polling day, taxation-year-end, residency
of Canada.
Everything else is predicted REFUSE.

The predictions are deliberately conservative.
A spelled-out number ("forty-eight hours", "sixty years") is predicted
REFUSE, because the grounding rules read digits.
A threshold inside a list, a formula, a penalty branch, or an exception is
predicted REFUSE, because it is not a whole-clause threshold.
A near miss is still a REFUSE, and the reason field says why it misses.

Result of the pre-registration: 1 GROUND and 99 REFUSE.
The single GROUND entry is section 3 of the Canada Elections Act.
Its entry also carries a faithful model and three wrong models (mutations):
a boundary flip, a raised threshold, and a dropped opaque condition.
The 99 REFUSE entries are the benchmark's refusal test set.
Many are near misses chosen to probe the exact edge of the grounded shapes.

## Metrics that will be reported

When the corpus is run, these numbers will be published whatever they show:

- Coverage: how many of the 100 provisions Semantica grounds at all.
- Prediction accuracy: how many runs match the pre-registered prediction.
- Refusal accuracy: of the 99 REFUSE predictions, how many Semantica
  refuses (UNSUPPORTED or an honest non-grounded state).
- False accepts: a provision grounded where the prediction is REFUSE, or
  grounded to a model that differs from the faithful model.
  The target is zero false accepts.
  A false accept is worse than a false refusal, so this number is reported
  first.
- Mutation detection: for the GROUND entry, each mutation must be REFUTED
  by the kernel against the faithful model.
  The report states how many of the three mutations were caught.
- English and French agreement: where an entry has both texts, the two
  groundings must produce the same model.
  Only one entry currently has both texts, so this metric is reported for
  that entry only.

## Known limits of this corpus build

French texts: the target was at least 40 entries with French text.
Only 1 entry has French text (Canada Elections Act, section 3).
The French section pages (the same URL with /eng/ replaced by /fra/) could
not be retrieved through the fetch route available during the build, and
direct fetching of the Justice Laws site is blocked.
`text_fr` is null for the other 99 entries.
The French texts should be added later through a route that can read the
/fra/ pages, and the EN/FR agreement metric then run in full.

Section availability: the fetch route serves only pages it has already
crawled, so some sections could not be read at all.
Failed sections were not retried.
The Canada Elections Act and the Old Age Security Act have thinner coverage
than planned for this reason (3 and 4 entries).
One section was skipped on quality grounds: the page for section 184 of the
Canada Labour Code presented only a not-in-force replacement text, so no
in-force verbatim text could be recorded for it.

No Semantica run has been made against this corpus yet.
The predictions in the file are the pre-registration.
Any correction after a run must be recorded as a correction, with the
original prediction kept.
