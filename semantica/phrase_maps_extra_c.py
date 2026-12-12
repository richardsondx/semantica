"""Chunk C phrase maps (benchmark100 climb).

See semantica/phrase_maps.py for the discipline: PREDICATES only
standardize a predicate's name, SCAFFOLD only blanks rule heads,
subjects, and case frames, EXTRA_PATTERNS only ground numeric or
date shapes actually in the text under the variable name the
pre-registered model uses.
"""
from __future__ import annotations

import re

from semantica.grounding import _WNUM, _parse_number


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


PREDICATES = [
    # cit-s22-2: the two conviction windows. The conviction
    # enumeration is stated once and distributes over both
    # limbs (the same documented ellipsis treatment as the
    # irpa-s36 and cc-s745 entries in chunk A's file): limb (a)
    # carries the enumeration in its span; limb (b) names its
    # window phrase, which inherits the enumeration.
    (_c(r"\bhas been convicted of an offence under subsection "
        r"21\.1\(1\).*?\(a\) during the four-year period "
        r"immediately before the date of the person's "
        r"application"),
     "convicted_listed_offence_within_4_years"),
    (_c(r"\(b\) during the period beginning on the date of the "
        r"person's application and ending on the date on which "
        r"the person would otherwise be granted citizenship or "
        r"take the oath of citizenship"),
     "convicted_listed_offence_after_application"),
    # oas-s14-1: the whole act phrase, carried under the model's
    # name; the predicate stays uninterpreted.
    (_c(r"\bmake a statement of the person's income for the base "
        r"calendar year\b"), "statement_of_income_made"),
    # oas-s11-2: the payment act the prohibition attaches to,
    # carried under the model's name. Wave 3 status: this entry
    # and the two exception predicates below are the correct
    # mappings, and the modality now reads as prohibition, but
    # the provision still does not ground: chunk B's shorter
    # predicate "supplement may be paid" ->
    # supplement_paid_for_month (declared for oas-s11-7-c in
    # phrase_maps_extra_b.py) also matches inside this longer
    # phrase, and canonical predicate matching has no overlap
    # exclusion, so the reference gains a
    # supplement_paid_for_month conjunct the model does not
    # have. The fix is central (longest-match exclusion among
    # canonical predicates, as condition candidates already
    # have) or a narrowing of the extra_b entry; neither is
    # available from this file.
    (_c(r"\bsupplement may be paid to a pensioner for a month in "
        r"any payment period\b"), "supplement_paid"),
    # oas-s11-2: the two unless-exception conditions, each a
    # whole verb phrase, carried under the model's names.
    (_c(r"\ban application for payment of a supplement has been "
        r"made by the pensioner\b"), "application_made"),
    (_c(r"\bpayment of the supplement for months in that year "
        r"has been approved under this Part\b"),
     "supplement_approved"),
    # oas-s15-2-4: no predicate for the filing act is declared.
    # Its phrase ("file with the Minister a statement in which
    # the spouse or common-law partner corrects...") contains
    # the compound term "spouse or common-law partner", which
    # the clause splitter cuts at " or " before predicates are
    # consulted, so no leaf ever carries the whole phrase. The
    # chunk report names this blocker.
    # cit-s22-2: no predicates for its two conviction limbs are
    # declared either, for the same family of reasons, verified
    # empirically in wave 3. The conditional production negates
    # the grounded condition, so the condition must be exactly
    # convicted_listed_offence_within_4_years or
    # convicted_listed_offence_after_application. Each limb
    # phrase spans the shared offence enumeration (commas and
    # "or"s), and the splitter cuts the condition into 11
    # pieces: both limb regexes match the whole condition text
    # but no single piece, and canonical predicates are only
    # consulted inside one piece. The whole-clause path does
    # not save it: ground_clause conjoins every found leaf, so
    # the limbs would give within4 and after conjoined, whose
    # negation is the model's own second mutation, not the
    # model. Unblocking needs a central change (predicates
    # consulted on the region before splitting, with span
    # coverage), not a mapping here.
]

SCAFFOLD = [
    # oas-s14-1 / oas-s15-1: the applicant frame is the sentence's
    # grammatical subject (who the duty falls on), not a
    # condition. "shall" is deliberately left in place so the
    # obligation is still detected.
    _c(r"\bevery person by whom an application for a supplement "
       r"in respect of a (?:current )?payment period is made\b"),
    # oas-s14-1 / oas-s15-1: parenthetical locative frame of the
    # same verb phrase ("shall, in the application, make a
    # statement...").
    _c(r"\bin the application\b"),
    # ei-s8-7: the rule head naming which extension the cap
    # governs. The cap itself is grounded by pattern below.
    _c(r"\bno extension under subsection \(2\) or \(4\)(?!\w)"),
    # ei-s10-14: the rule head naming which extensions the cap
    # governs.
    _c(r"\ban extension under one or more of subsections \(10\) "
       r"to \(13\.02\)(?!\w)"),
    # ei-s12-3-a: the benefit-name frame ("the maximum number of
    # weeks for which benefits may be paid in a benefit period")
    # plus its paragraph label. The pregnancy cap itself is
    # grounded by pattern below.
    _c(r"\bthe maximum number of weeks for which benefits may "
       r"be paid in a benefit period \(a\)(?!\w)"),
    # oas-s15-2-4: the grammatical subject the duty falls on.
    # The filing act itself is carried by predicate above.
    _c(r"\bthe person's spouse or common-law partner\b"),
    # cpp-s66-1: the case-frame idiom that selects which of the
    # stated alternatives applies. It carries no condition; its
    # "may" was producing a spurious second modality.
    _c(r"\bas the case may be\b"),
]

WITHIN_RENAMES = []

EXTRA_PATTERNS = [
    # cit-s5-5-c: "is less than 23 years of age" is an age bound.
    (_c(rf"\bless than ({_WNUM}) years of age\b"),
     lambda m: ("age", "<", _parse_number(m.group(1)))),
    # ei-s8-7: an extension that "may result in a qualifying
    # period of more than N weeks" is barred, so the resulting
    # period is at most N weeks.
    (_c(rf"\bmay result in a qualifying period of more than "
        rf"({_WNUM}) weeks\b"),
     lambda m: ("qualifying_period_weeks", "<=",
                _parse_number(m.group(1)))),
    # ei-s10-14: the same cap shape for a benefit period.
    (_c(rf"\bmust not result in a benefit period of more than "
        rf"({_WNUM}) weeks\b"),
     lambda m: ("benefit_period_weeks", "<=",
                _parse_number(m.group(1)))),
    # ei-s12-3-a: "because of pregnancy is N" states the maximum
    # weeks payable for that reason: at most N.
    (_c(rf"\bbecause of pregnancy is ({_WNUM})\b"),
     lambda m: ("pregnancy_benefit_weeks", "<=",
                _parse_number(m.group(1)))),
    # ei-s12-6: the combined-benefits cap, "the total number of
    # weeks of benefits shall not exceed N".
    (_c(rf"\btotal number of weeks of benefits shall not "
        rf"exceed ({_WNUM})\b"),
     lambda m: ("total_benefit_weeks", "<=",
                _parse_number(m.group(1)))),
    # oas-s15-2-4: "before the day on which the person attains
    # N years of age" is a strict age bound on the person (the
    # model's person_age, not the generic age variable, and the
    # longer span wins over the generic attains pattern).
    (_c(rf"\bbefore the day on which the person attains "
        rf"({_WNUM}) years of age\b"),
     lambda m: ("person_age", "<", _parse_number(m.group(1)))),
    # cit-s22-1-f: ceasing "during the N years immediately
    # before the person's application" puts the ceasing strictly
    # inside the last N years.
    (_c(rf"\bduring the ({_WNUM}) years immediately before the "
        rf"person's application\b"),
     lambda m: ("years_since_ceasing", "<",
                _parse_number(m.group(1)))),
]

# Integer domains for the variables the patterns above
# introduce: var -> (unit, max). Without a declaration here a
# new numeric variable would fall back to a boolean domain and
# every comparison on it would be vacuous.
EXTRA_DOMAINS = {
    "qualifying_period_weeks": ("weeks", 200),
    "benefit_period_weeks": ("weeks", 200),
    "pregnancy_benefit_weeks": ("weeks", 100),
    "total_benefit_weeks": ("weeks", 100),
    "person_age": ("years", 130),
    "years_since_ceasing": ("years", 100),
}
