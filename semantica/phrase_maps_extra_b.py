"""Chunk B phrase maps (benchmark100 climb).

See semantica/phrase_maps.py for the discipline each list follows.
Every entry here is tied to a provision in chunk B and carries the
same audit burden: predicates only standardize a name, scaffold
blanks only rule heads and case frames, patterns only ground
numeric shapes actually in the text under the variable name the
pre-registered model uses.
"""
from __future__ import annotations

import re

from semantica.grounding import _WNUM, _parse_number


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


PREDICATES = [
    # irpa-s101: the unless-exception's case phrase states the
    # case condition the model names convicted_in_canada. The
    # pattern omits "in the case of": a base scaffold entry
    # blanks those words before predicates are consulted, so the
    # text that reaches this pattern starts at "inadmissibility".
    (_c(r"\binadmissibility by reason of a conviction in Canada\b"),
     "convicted_in_canada"),
    # oas-s21-1: the residency-on-the-day-preceding phrase is the
    # condition the model names resident_day_before_approval.
    (_c(r"\bwas resident in Canada on the day preceding the day "
        r"on which their application is approved\b"),
     "resident_day_before_approval"),
    # cc-s462.31: the three disjuncts share one object at the end
    # of the sentence ("...for the benefit of, at the direction
    # of or in association with a criminal organization"). The
    # splitter cuts the sentence into pieces, so the first two
    # names carry the shared object the sentence itself supplies.
    (_c(r"\bfor the benefit of\b"),
     "benefit_of_criminal_organization"),
    (_c(r"\bat the direction of\b"),
     "direction_of_criminal_organization"),
    (_c(r"\bin association with a criminal organization\b"),
     "association_with_criminal_organization"),
    # oas-s19-6-f: the served-in-prison condition and the
    # provincial-agreement condition, each carried whole under
    # the name the model uses.
    (_c(r"\bis to be served in a prison\b"), "served_in_prison"),
    # The pattern stops at "Department of Employment": the
    # splitter cuts the piece at the "and" inside the
    # department's name, so the full name never reaches one
    # clause. The name's tail is scaffolded below.
    (_c(r"\bif the government of the province in which the "
        r"prison is located has entered into an agreement under "
        r"section 41 of the Department of Employment\b"),
     "provincial_agreement_in_force"),
    # clc-s242: the two layoff grounds and the redress ground.
    # "because of the discontinuance of a function" shares the
    # "has been laid off" verb with the first ground, the same
    # shared-element ellipsis as cc-s462.31 above.
    (_c(r"\bhas been laid off because of lack of work\b"),
     "laid_off_lack_of_work"),
    (_c(r"\bbecause of the discontinuance of a function\b"),
     "laid_off_discontinued_function"),
    # The redress predicate's span stops before its source
    # tail ("under Part I or Part II of this Act or under any
    # other Act of Parliament"): the splitter cuts that tail
    # into separate pieces at its "or"s, so it is scaffolded
    # below and the predicate carries the ground itself.
    (_c(r"\ba procedure for redress has been provided\b"),
     "redress_procedure_provided"),
    (_c(r"\bcomplaint shall be considered\b"),
     "complaint_considered"),
    # irpa-s63: the three leaves of the appeal right, each
    # carried whole under the model's name. The sentence is one
    # unsplit clause, so all three spans are visible to one
    # clause pass.
    (_c(r"\bhas filed in the prescribed manner an application "
        r"to sponsor a foreign national as a member of the "
        r"family class\b"), "filed_prescribed_sponsorship_application"),
    (_c(r"\bagainst a decision not to issue the foreign "
        r"national a permanent resident visa\b"), "visa_refused"),
    (_c(r"\bmay appeal to the Immigration Appeal Division\b"),
     "appeal_to_iad"),
    # oas-s11-7-c: the payment leaf and the absence leaf under
    # the model's names. "for any month throughout which" rides
    # in the absence predicate's name (absent_from_canada_full_
    # month) the same way the day-preceding frames do elsewhere.
    (_c(r"\bsupplement may be paid\b"), "supplement_paid_for_month"),
    (_c(r"\bis absent from Canada\b"),
     "absent_from_canada_full_month"),
]

SCAFFOLD = [
    # cc-s462.31: the grammatical subject of the offence rule.
    _c(r"\beveryone who commits an offence under subsection "
       r"\(1\)(?!\w)"),
    # cc-s462.31: the offence-classification frame between the
    # association disjunct and the imprisonment term.
    _c(r"\bis guilty of an indictable offence\b"),
    # clc-s239: subject plus entitlement frame of the leave cap,
    # and the calendar-year frame the cap runs in. The only
    # condition, the cap itself, is grounded by the pattern
    # below; the model's variable name carries "paid" and the
    # per-year period.
    _c(r"\ban employee is entitled to earn\b"),
    _c(r"\bin a calendar year\b"),
    # oas-s19-6-f: the counted-period head. It defines the period
    # the paragraph counts (a period of incarceration during
    # which the spouse is subject to a sentence of imprisonment);
    # the model's three conjuncts are the conditions that follow.
    # Judgment call: the head's "exclusive of the first month of
    # that period" carve-out rides inside this blanked span,
    # because the pre-registered model folds the whole head into
    # the provision's subject and states no leaf for it.
    _c(r"\bany period of incarceration\b[^,]*?\bsubject to a "
       r"sentence of imprisonment \(ii\)"),
    # oas-s19-6-f: a definitional cross-reference, not a
    # condition (same treatment as "within the meaning of
    # subsection 2(1)" scaffolds elsewhere).
    _c(r"\bas defined in subsection 2\(1\) of the Prisons and "
       r"Reformatories Act\b"),
    # oas-s21-1: scope header, payment-period frame, and the
    # benefit head (benefit name plus recipient). Blanking the
    # head also blanks its "may", so the provision reads as the
    # eligibility test the model states.
    _c(r"\bsubject to this Act and the regulations\b"),
    _c(r"\bfor each month in any payment period\b"),
    _c(r"\ban allowance may be paid to a survivor who\b"),
    # oas-s21-1: the residency window's two ends. The model folds
    # both into the variable years_resided_after_18: residence
    # counted after attaining eighteen, up to the approval day.
    _c(r"\bhas resided in Canada after attaining eighteen years "
       r"of age\b"),
    _c(r"\bprior to the day on which their application is "
       r"approved\b"),
    # irpa-s101: the frame that introduces the punishability
    # threshold in the exception's second piece. The conviction
    # itself is carried by convicted_in_canada in the first
    # piece; this phrase only introduces the term.
    _c(r"\bthe conviction is for an offence under an Act of "
       r"Parliament\b"),
    # oas-s19-6-f: the tail of the department name in the
    # agreement predicate above, split off by the "and" inside
    # "Employment and Social Development". A statute-name
    # fragment, not a condition.
    _c(r"\bSocial Development Act\b"),
    # oas-s21-1: the paragraph label before the residence
    # clause, anchored on the "; and" that precedes it (a
    # lookahead on the following words would fail: the
    # residence-frame scaffold above blanks them first).
    # Labels are structure, never conditions.
    _c(r";\s*and \(b\)\s*"),
    # clc-s242: the forum frame of the complaint head (the
    # Board, the subsection, the person). The trailing "if" is
    # deliberately NOT blanked: the declared conditional head
    # in phrase_maps (unless_escape_negated) needs the "if" in
    # main_text to find the condition. This entry only keeps
    # the head's frame words from riding as a slug next to
    # complaint_considered.
    _c(r"\bby the Board under subsection \(3\) in respect of "
       r"a person\b"),
    # clc-s242: the redress predicate's source tail (see the
    # predicate above).
    _c(r"\bunder Part I or Part II of this Act or under any "
       r"other Act of Parliament\b"),
    # oas-s11-7-c: the frame of the grounded absence count:
    # "having remained outside Canada before that month" states
    # where and up to when the six consecutive months ran; the
    # count itself is grounded by the pattern below.
    _c(r"\bhaving remained outside Canada before that month\b"),
    # oas-s11-7-c: the connective frame between the payment
    # predicate and the absence predicate. "for any month
    # throughout which" is the full-month qualifier both
    # predicate names already carry. Judgment call, flagged:
    # the provision's two carve-outs (commencement before or
    # after becoming a pensioner, and the excluded departure
    # month) are NOT blanked; they stay in the reference as
    # carried slugs, because the model states no leaf for them
    # and they are substantive exclusions, not frames.
    _c(r"\bto a pensioner for any month throughout which the "
       r"pensioner\b"),
    # clc-s242: the paragraph label before the redress ground.
    _c(r"\(b\)\s*(?=a procedure for redress)"),
]

# (context regex, variable, unit, domain max)
WITHIN_RENAMES = [
    # clc-s251: "within five days after the date of the agreement"
    # is the payment deadline; the model names the interval
    # days_to_payment, not the bare unit name days.
    (_c(r"\bafter the date of the agreement\b"),
     "days_to_payment", "days", 365),
]

EXTRA_PATTERNS = [
    # oas-s21-8: "attains sixty-five years of age" (no "has"
    # auxiliary, so the has-attained pattern cannot see it).
    (_c(rf"\battains ({_WNUM}) years of age\b"),
     lambda m: ("age", ">=", _parse_number(m.group(1)))),
    # oas-s21-1: "has not attained sixty-five years of age" is
    # the negated threshold: age strictly below the number.
    (_c(rf"\bhas not attained ({_WNUM}) years of age\b"),
     lambda m: ("age", "<", _parse_number(m.group(1)))),
    # ita-s81's shape, parallel to the existing "under N years
    # of age" pattern: "less than 21 years of age".
    (_c(rf"\bless than ({_WNUM}) years of age\b"),
     lambda m: ("age", "<", _parse_number(m.group(1)))),
    # clc-s239: "up to 10 days of medical leave of absence with
    # pay" is the paid-leave cap the model names
    # days_of_paid_medical_leave.
    (_c(r"\bup to ([\d]+) days of medical leave of absence with "
        r"pay\b"),
     lambda m: ("days_of_paid_medical_leave", "<=",
                int(m.group(1)))),
    # oas-s19-6-f: the sentence-length threshold. The head
    # scaffold blanks the "sentence of imprisonment (ii)" anchor
    # before patterns run, so the pattern keys on the remaining
    # "that exceeds N days"; that shape occurs in no other
    # provision in the corpus.
    (_c(r"\bthat exceeds ([\d]+) days\b"),
     lambda m: ("sentence_days", ">", int(m.group(1)))),
    # oas-s21-1: the aggregate-residence thresholds. The generic
    # "at least N years" pattern would ground these as the bare
    # years variable; the model names the counted residence
    # period years_resided_after_18, and the longer span here
    # wins the overlap exclusion.
    (_c(rf"\baggregate period of at least ({_WNUM}) years\b"),
     lambda m: ("years_resided_after_18", ">=",
                _parse_number(m.group(1)))),
    (_c(rf"\bthat aggregate period is less than ({_WNUM}) "
        rf"years\b"),
     lambda m: ("years_resided_after_18", "<",
                _parse_number(m.group(1)))),
    # oas-s11-7-c: "for six consecutive months" of absence is the
    # counted absence the model names consecutive_months_outside.
    (_c(rf"\bfor ({_WNUM}) consecutive months\b"),
     lambda m: ("consecutive_months_outside", ">=",
                _parse_number(m.group(1)))),
    # irpa-s25: "until five years after the day on which a final
    # determination ... is made" states the elapsed time since
    # the determination that lifts the bar.
    (_c(rf"\buntil ({_WNUM}) years after the day on which a "
        rf"final determination\b"),
     lambda m: ("years_since_final_determination", ">=",
                _parse_number(m.group(1)))),
    # ita-s6: "to a maximum total of $300 for each month of the
    # year" is the monthly cap; money is canonicalized to cents.
    (_c(r"\bmaximum total of \$([\d,]+) for each month of the "
        r"year\b"),
     lambda m: ("monthly_allowance", "<=",
                int(m.group(1).replace(",", "")) * 100)),
]

# Integer domains for the variables the patterns above introduce:
# var -> (unit, max). max_term_years is not repeated here: chunk
# A's file already declares it ("years", 100) and the merged
# EXTRA_DOMAINS update would carry the same value.
EXTRA_DOMAINS = {
    "days_of_paid_medical_leave": ("days", 500),
    "sentence_days": ("days", 5000),
    "years_resided_after_18": ("years", 200),
    "consecutive_months_outside": ("months", 1200),
    "years_since_final_determination": ("years", 200),
    "monthly_allowance": ("cents", 1_000_000),
}
