"""Chunk A phrase maps (benchmark100 climb).

See semantica/phrase_maps.py for the discipline each list follows.
Every entry here names the provision it serves. Mappings that
were tested and withheld are not in this file; the chunk report
names them and the mechanism that blocks their provision.
"""
from __future__ import annotations

import re

from semantica.grounding import _WNUM, _parse_number


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


def _cents(text):
    """A dollar figure in the text ("$1,000") as integer cents,
    the unit the model language canonicalizes dollars to."""
    return int(text.replace(",", "")) * 100


PREDICATES = [
    # cit-s11: the status phrase itself. The definitional
    # cross-reference that follows it in the text is blanked as
    # scaffold below; the predicate stays uninterpreted.
    (_c(r"\bhas become a permanent resident\b"),
     "permanent_resident"),
    # cit-s11: the whole condition phrase, carried under the
    # model's name. The span is the full phrase, including its
    # scope qualifier ("relating to his or her status as a
    # permanent resident"), so no qualifier is dropped.
    (_c(r"\bno unfulfilled conditions under that Act relating to "
        r"his or her status as a permanent resident\b"),
     "no_unfulfilled_conditions"),
    # cit-s11: the two-year application window, the same shape as
    # the five-year window declared in phrase_maps.py for cit-s5.
    (_c(r"\bduring the two years immediately before the date of "
        r"the application\b"), "within_two_year_window"),
    # irpa-s36: the conviction head of limb (a), including its
    # jurisdictional qualifier, under the model's name.
    (_c(r"\bhaving been convicted in Canada of an offence under "
        r"an Act of Parliament\b"), "convicted_in_canada"),
    # irpa-s36: limb (a)'s second offence phrase is elliptical:
    # the governing words "having been convicted in Canada"
    # distribute over both limbs of the sentence, which is the
    # reading the pre-registered model encodes. This entry
    # resolves that ellipsis and says so; its span is the
    # elliptical limb's own lead-in.
    (_c(r"\bof an offence under an Act of Parliament for which\b"),
     "convicted_in_canada"),
    # cc-s430: the mischief head of the relative clause.
    (_c(r"\bcommits mischief in relation to property\b"),
     "mischief"),
    # cc-s430: the testamentary limb of the relative clause.
    (_c(r"\btestamentary instrument\b"), "testamentary_instrument"),
    # cc-s430: the value limb's subject is "the value of which",
    # where "which" is the property in relation to which the
    # mischief is committed. The governing predicate "commits
    # mischief in relation to property" distributes over both
    # limbs of the relative clause, as the pre-registered model
    # reads it; this entry resolves that reference and says so.
    (_c(r"\bthe value of which\b"), "mischief"),
    # cea-s143: the two identification conditions, whole phrases.
    (_c(r"\beach of which establishes the elector['’]s name\b"),
     "each_establishes_name"),
    (_c(r"\bat least one of which establishes the elector['’]s "
        r"address\b"), "at_least_one_establishes_address"),
    # oas-s19: the three spouse-status limbs. The common-law
    # entry carries a guard so the "former" limb does not also
    # produce it.
    (_c(r"\bspouse\b"), "spouse"),
    (_c(r"(?<!former )\bcommon-law partner\b"),
     "common_law_partner"),
    (_c(r"\bformer common-law partner\b"),
     "former_common_law_partner"),
    # ita-s238: the two failure heads, both under the model's
    # single name. The first head's span runs through its
    # carve-out ("other than a return under section 237.3"),
    # so the carve-out rides inside the predicate's span and
    # is not dropped; the model folds it into the same name.
    (_c(r"\bhas failed to file\b"), "failed_to_file_or_comply"),
    (_c(r"\bmake a return — other than a return under section "
        r"237\.3\b"), "failed_to_file_or_comply"),
    (_c(r"\bhas failed to comply with\b"),
     "failed_to_file_or_comply"),
    # ei-s40: the prosecution limb of the penalty exception,
    # whole phrase including the parties it may be brought
    # against; the model's name folds the parties in, so the
    # span carries them rather than dropping them.
    (_c(r"\(a\) a prosecution for the act or omission has "
        r"been initiated against the employee, employer or "
        r"other person\b"), "prosecution_initiated"),
    # cc-s745: the conviction limbs of paragraph (a). The
    # first entry's span is its own phrase; the second limb
    # is elliptical (the governing words "has been convicted
    # of" sit in the first limb), and its entry resolves
    # that ellipsis on the limb's own words, the same
    # treatment as the irpa-s36 ellipsis entry above.
    (_c(r"\bhas been convicted of high treason\b"),
     "convicted_high_treason"),
    (_c(r"\bfirst degree murder\b"),
     "convicted_first_degree_murder"),
]

SCAFFOLD = [
    # cit-s11: a definitional cross-reference ("permanent
    # resident" is defined in the cited Act), not a condition of
    # this rule. Same treatment as the "appointed under section
    # N" cross-reference already declared in phrase_maps.py.
    _c(r"\bwithin the meaning of subsection 2\(1\) of the "
       r"Immigration and Refugee Protection Act\b"),
    # cit-s11: the temporal frame for the 365-day presence count
    # ("since having ceased to be a citizen and become a
    # permanent resident, [the person has] been physically
    # present ..."). It sets when the counted period runs from;
    # the model treats it as frame, not as a separate condition.
    _c(r"\bsince having ceased to be a citizen and become a "
       r"permanent resident\b"),
    # cit-s11: the paragraph label "(i)" before "been physically
    # present". A list label, not a condition. The lookahead
    # keeps the wording that follows it untouched.
    _c(r"\(i\)(?=\s+been\b)"),
    # irpa-s36: the rule head and subject frame (who is
    # inadmissible, on what ground). The model states the
    # provision's conditions; the subject class is the frame.
    _c(r"\bA permanent resident or a foreign national is "
       r"inadmissible on grounds of serious criminality for\b"),
    # cc-s430: the offence consequence head between the value
    # limb and the term cap.
    _c(r"\(a\) is guilty of an indictable offence\b"),
    # clc-s230: the rule head naming the quantity being defined
    # (the applicable number of weeks under subsections (1) and
    # (2)); the model's notice_weeks is that quantity, and its
    # value is grounded by the pattern below.
    _c(r"\bThe applicable number of weeks for the purposes of "
       r"subsections \(1\) and \(2\) is\b"),
    # clc-s185: the rule head: the grant duty and the
    # entitled-employee frame. The provision's operative
    # condition in the model is the start deadline in the
    # clause that follows. The second "shall" (in "shall
    # begin") is outside this span, so the obligation is
    # still detected.
    _c(r"\bThe employer of an employee who under this Division "
       r"has become entitled to a vacation with vacation pay "
       r"\(a\) shall grant to the employee the vacation to "
       r"which the employee is entitled\b"),
    # ei-s10: the scope header (an "except as otherwise
    # provided" frame), the same treatment the compositional
    # pipeline's own header rule gives these words.
    _c(r"\bExcept as otherwise provided in subsections \(10\) "
       r"to \(15\) and section 24\b"),
    # oas-s19: the case frame opening the spouse-status list.
    _c(r"\bin the case of\b"),
    # oas-s19: the lone connective "but" before the
    # non-attainment bound. The bound itself ("has not
    # attained sixty-five years of age" -> age < 65) is
    # grounded by the pattern declared in
    # phrase_maps_extra_b.py for the same shape; this entry
    # blanks only the connective, which is neither a condition
    # nor an exception.
    _c(r"\bbut(?= has not attained sixty-five years of age)\b"),
    # ita-s238: the requirement-source frame ("as and when
    # required by or under this Act or a regulation"); the
    # model folds it into the failure predicate.
    _c(r"\bas and when required by or under this Act or a "
       r"regulation\b"),
    # ita-s238: the enumeration of cited instruments the
    # failure head attaches to. Bare citations are a case
    # frame: what each cited provision requires lives in that
    # provision, not in this text.
    _c(r"\bsubsection 116\(3\), 127\(3\.1\) or \(3\.2\), "
       r"147\.1\(7\) or 153\(1\), any of sections 230 to 232, "
       r"244\.7 and 267 or a regulation made under subsection "
       r"147\.1\(18\) or with an order made under subsection "
       r"\(2\)"),
    # ita-s238: the offence consequence head and the penalty
    # stacking frame; the fine range that follows them is
    # grounded by patterns below.
    _c(r"\bis guilty of an offence\b"),
    _c(r"\bin addition to any penalty otherwise provided\b"),
    # ita-s230: the subject frame (who must retain).
    _c(r"\bEvery person required by this section to keep "
       r"records and books of account\b"),
    # ita-s230: the retained-object frame of paragraph (b).
    # The model's only operative condition is how long the
    # records are retained, grounded below; "shall" is
    # outside this span, so the obligation is still detected.
    _c(r"\bretain \(b\) all other records and books of account "
       r"referred to in this section\b"),
    # ita-s230: the accompanying-object frame (accounts and
    # vouchers that ride with the records in paragraph (b)).
    _c(r"\btogether with every account and voucher necessary "
       r"to verify the information contained therein\b"),
    # ita-s230: the tail frame of the duration clause ("to
    # which the records and books of account relate" states
    # which records, already named in the frames above).
    _c(r"\band books of account relate\b"),
    # cc-s745: the rule head (the sentence frame the
    # paragraph (a) content hangs from). "shall be" is left
    # outside the span so the obligation is still detected.
    _c(r"\bthe sentence to be pronounced against a person "
       r"who is to be sentenced to imprisonment for life\b"),
    # cc-s745: the case frame opening paragraph (a) ("in
    # respect of a person who ..."); the limb's conditions
    # are the conviction predicates declared above.
    _c(r"\(a\) in respect of a person who\b"),
    # cpp-s21: the rule head of the second limb (the employer
    # and the payment it may not deduct from); the cap itself
    # is grounded by the pattern below. The first limb's
    # "may" is outside this span, so the permission is still
    # detected.
    _c(r"\bbut no employer may deduct from a payment of "
       r"remuneration made to an employee\b"),
    # cpp-s21: the frame stating the recovered amount rides on
    # top of the regular subsection (1) deduction.
    _c(r"\bin addition to the amount required by subsection "
       r"\(1\) to be deducted therefrom\b"),
]

WITHIN_RENAMES = []

EXTRA_PATTERNS = [
    # irpa-s36: the maximum-term limb, with its lead-in so the
    # span is the whole shape.
    (_c(r"\bpunishable by a maximum term of imprisonment of "
        r"at least (\d+) years\b"),
     lambda m: ("max_term_years", ">=", int(m.group(1)))),
    # irpa-s36: the imposed-term limb.
    (_c(rf"\ba term of imprisonment of more than ({_WNUM}) "
        r"months has been imposed\b"),
     lambda m: ("imposed_term_months", ">",
                _parse_number(m.group(1)))),
    # cc-s430: the value limb. The model states the threshold
    # in dollars; the declared domain is in cents, so the
    # builder converts (N thousand dollars = N * 100,000
    # cents).
    (_c(rf"\bthe value of which exceeds ({_WNUM}) thousand "
        r"dollars\b"),
     lambda m: ("property_value", ">",
                _parse_number(m.group(1)) * 100_000)),
    # cc-s430: the term cap, with its lead-in so the span is
    # the whole clause.
    (_c(rf"\bliable to imprisonment for a term not exceeding "
        rf"({_WNUM}) years\b"),
     lambda m: ("max_term_years", "<=",
                _parse_number(m.group(1)))),
    # clc-s230: the defined value ("(a) two weeks") after the
    # rule head scaffolded above. (No leading \b: a word
    # boundary does not occur before a parenthesis.)
    (_c(rf"\(a\) ({_WNUM}) weeks\b"),
     lambda m: ("notice_weeks", "==", _parse_number(m.group(1)))),
    # clc-s230: the continuous-employment threshold, span
    # covering its whole clause so no frame word is left over.
    (_c(rf"\bif the employee has completed at least ({_WNUM}) "
        r"consecutive months of continuous employment with "
        r"the employer\b"),
     lambda m: ("months_of_continuous_employment", ">=",
                _parse_number(m.group(1)))),
    # cea-s143: the identification count, span covering the
    # whole piece including its authorization qualifier.
    (_c(rf"\b({_WNUM}) pieces of identification of a type "
        r"authorized under subsection \(2\.1\)"),
     lambda m: ("id_pieces", ">=", _parse_number(m.group(1)))),
    # clc-s185: the vacation start deadline, span covering the
    # whole clause including its trailing frame (the year of
    # employment the vacation was earned in).
    (_c(rf"\bwhich shall begin not later than ({_WNUM}) "
        r"months immediately following the completion of the "
        r"year of employment for which the employee became "
        r"entitled to the vacation\b"),
     lambda m: ("months_to_vacation_start", "<=",
                _parse_number(m.group(1)))),
    # ei-s10: the benefit period length.
    (_c(rf"\bthe length of a benefit period is ({_WNUM}) "
        r"weeks\b"),
     lambda m: ("benefit_period_weeks", "==",
                _parse_number(m.group(1)))),
    # ita-s238: the fine range, lower bound with its liability
    # lead-in, upper bound as stated. Values are converted to
    # cents, the model's canonical unit.
    (_c(r"\bis liable on summary conviction to \(a\) a fine "
        r"of not less than \$([\d,]+)\b"),
     lambda m: ("fine", ">=", _cents(m.group(1)))),
    (_c(r"\bnot more than \$([\d,]+)\b"),
     lambda m: ("fine", "<=", _cents(m.group(1)))),
    # ita-s230: the retention duration, span running to the
    # end of its frame ("to which the records"; the tail
    # frame is scaffolded above).
    (_c(rf"\buntil the expiration of ({_WNUM}) years from "
        r"the end of the last taxation year to which the "
        r"records\b"),
     lambda m: ("years_records_retained", ">=",
                _parse_number(m.group(1)))),
    # cpp-s21: the recovery window. The span is the whole
    # first limb: the missed deduction, the recovery power,
    # and the 12-month window are one shape, and a narrower
    # span would leave the limb's frame words as remainders.
    (_c(r"\bAny employer who fails to deduct an amount that "
        r"is required by subsection \(1\) to be deducted from "
        r"a payment of remuneration to an employee may deduct "
        r"an amount equal to the amount from any subsequent "
        r"payment of remuneration made to the employee within "
        r"(\d+) months after the making of the payment from "
        r"which the amount was required to be deducted\b"),
     lambda m: ("months_since_failed_deduction", "<=",
                int(m.group(1)))),
    # ei-s40: the 36-month limb of the penalty exception,
    # span covering the whole limb including its origin
    # frame ("the day on which the act or omission
    # occurred"), which is what months_since_act measures
    # from; the narrower central pattern would leave that
    # frame as a remainder.
    (_c(rf"\(b\) ({_WNUM}) months have passed since the day "
        r"on which the act or omission occurred\b"),
     lambda m: ("months_since_act", ">=",
                _parse_number(m.group(1)))),
    # cpp-s21: the per-payment cap on recovered amounts,
    # stated in the text as "more than one such amount" being
    # barred; the span is the whole final clause.
    (_c(r"\bany amount with respect to more than one such "
        r"amount that the employer previously failed to "
        r"deduct\b"),
     lambda m: ("failed_amounts_recovered_per_payment", "<=", 1)),
]

EXTRA_DOMAINS = {
    # irpa-s36
    "max_term_years": ("years", 100),
    "imposed_term_months": ("months", 240),
    # clc-s230
    "months_of_continuous_employment": ("months", 240),
    "notice_weeks": ("weeks", 52),
    # cea-s143
    "id_pieces": ("pieces", 20),
    # clc-s185
    "months_to_vacation_start": ("months", 24),
    # ei-s10
    "benefit_period_weeks": ("weeks", 104),
    # ita-s238 (the model canonicalizes dollars to cents)
    "fine": ("cents", 2_500_000),
    # ita-s230
    "years_records_retained": ("years", 100),
    # cc-s430 (cents, as for fine; the $5,000 threshold sits
    # well inside the bound)
    "property_value": ("cents", 600_000),
    # cpp-s21
    "months_since_failed_deduction": ("months", 36),
    "failed_amounts_recovered_per_payment": ("amounts", 10),
}
