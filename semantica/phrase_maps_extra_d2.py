"""Chunk D2 phrase maps (benchmark100 climb, Commit 4).

See semantica/phrase_maps.py for the discipline each list
follows. Every entry here names the provision it serves. The
provisions in this chunk state arithmetic formulas: a rate
times an amount, a percentage with a cap, a floor between two
named amounts. Their builders return complete Expr leaves
(the compositional machinery accepts a builder that returns
an Expr as one leaf over its match span), and their formula
variables declare explicit boundary-focused value sets in
EXTRA_DOMAINS, so the equivalence checks stay enumerable
while still crossing every boundary the pre-registered
mutations probe.

Mappings that were tested and withheld are not in this file;
the chunk report names them and the mechanism that blocks
their provision (oas-s12-1).
"""
from __future__ import annotations

import re
from fractions import Fraction

from semantica.sir import Expr


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


def _cents(text):
    """A dollar figure in the text ("$57,375") as integer
    cents, the unit the model language canonicalizes dollars
    to."""
    return int(text.replace(",", "")) * 100


PREDICATES = []

SCAFFOLD = [
    # clc-s174: the scope header. The provision is stated
    # subject to regulations made under section 175; that
    # subordination is a priority header, not a condition of
    # the rate rule (the pipeline's own header step covers
    # "Subject to section N" but not this "Subject to any
    # regulations made under" form, and the rate pattern
    # below grounds this provision as one clause, where an
    # unblanked header would ride as a conjunct).
    _c(r"\bSubject to any regulations made under section "
       r"175\b"),
    # clc-s174: the case frame. The clause states the case the
    # rate rule operates in (an employee required or permitted
    # to work overtime); the pre-registered model encodes the
    # rate relation only, and treats the overtime-work
    # circumstance as the provision's frame, the same
    # treatment chunk A gave the entitlement circumstance in
    # clc-s185's rule head.
    _c(r"\bwhen an employee is required or permitted to work "
       r"overtime\b"),
    # clc-s174: the entitlement head and its paragraph label.
    # "(a)" ends the span; no word boundary is asserted after
    # the parenthesis.
    _c(r"\bthey are entitled to \(a\)"),
    # ita-s117: the rule head. It names the tax and the person
    # whose tax it is, states the definitional alias ("amount
    # taxable") the formula then uses, and carries the scope
    # phrase "as the case may be". The operative content is
    # the rate-and-cap clause that follows, grounded by the
    # pattern below. The "as the case may be" group is
    # optional in the pattern: an earlier chunk's scaffold
    # entry already blanks that phrase on its own, and
    # blanking runs before this entry, so the words may
    # already be spaces when this pattern is tried.
    _c(r"\bThe tax payable under this Part by an individual "
       r"on the individual['’]s taxable income or taxable "
       r"income earned in Canada, (?:as the case may be )?\s*"
       r"\(in this Subdivision referred to as the “amount "
       r"taxable”\) for a taxation year is\b"),
    # ita-s118: the purpose-and-subject frame before the age
    # condition. The age condition itself is not blanked: it
    # is inside the span of the formula pattern below, whose
    # claim form carries it.
    _c(r"\bFor the purpose of computing the tax payable "
       r"under this Part for a taxation year by an individual "
       r"who, before the end of the year\b"),
    # oas-s12: the two relative clauses are part of the NAMES
    # of the two amounts the provision relates (the maximum
    # payable for a month in a payment quarter; the maximum
    # that was or may be paid for a month in the three month
    # period immediately before it). They grant no permission
    # under this provision: the provision's only force is the
    # obligation "shall be not less than", and its only
    # content is the floor between the two named amounts,
    # which the pre-registered model folds into the two
    # variables. Blanking the name clauses is what lets the
    # modality read as the single obligation it is (compare
    # chunk A's cpp-s21 entry, whose scaffold span likewise
    # contains a "may" inside a rule head). The builder below
    # matches across the blanked spans, so both amounts keep
    # their full textual spans in the reference.
    _c(r"\bthat may be paid to a pensioner for any month in "
       r"a payment quarter\b"),
    _c(r"\bthat was or may be paid to a pensioner for any "
       r"month in the three month period immediately before "
       r"that payment quarter\b"),
]

WITHIN_RENAMES = []

EXTRA_PATTERNS = [
    # clc-s174: the overtime rate floor. The span is the whole
    # rate clause; "one and one-half times" is the multiplier
    # 3/2, and "not less than" is the >= on the rate the
    # employee is paid against their regular rate.
    (_c(r"\bbe paid for the overtime at a rate of wages not "
        r"less than one and one-half times their regular rate "
        r"of wages\b"),
     lambda m: Expr.compare_terms(
         Expr.var("overtime_rate"), ">=",
         Expr.arith("mul", Expr.num(Fraction(3, 2)),
                    Expr.var("regular_rate")))),
    # ei-s14: the whole rate sentence is one either/or case
    # statement. The first rate is the default; the second is
    # stated "for the weeks for which the claimant is paid
    # benefits under section 23 in the case where ..." — that
    # trailing case phrase is the model's section_23_weeks_case
    # predicate, and the default limb is its negation. No
    # content is dropped: both rates and the case phrase are
    # all inside the span and all appear in the built claim,
    # in the case-split form the pre-registered model states.
    (_c(r"\bThe rate of weekly benefits payable to a claimant "
        r"is (\d+)% of their weekly insurable earnings, or "
        r"(\d+)% of their weekly insurable earnings for the "
        r"weeks for which the claimant is paid benefits under "
        r"section 23 in the case where the applicable maximum "
        r"number of weeks is established under subparagraph "
        r"12\(3\)\(b\)\(ii\)"),
     lambda m: Expr.or_(
         Expr.and_(
             Expr.not_(Expr.var("section_23_weeks_case")),
             Expr.compare_terms(
                 Expr.var("benefit_rate"), "==",
                 Expr.arith("mul",
                            Expr.num(Fraction(int(m.group(1)),
                                              100)),
                            Expr.var("weekly_insurable_earnings")))),
         Expr.and_(
             Expr.var("section_23_weeks_case"),
             Expr.compare_terms(
                 Expr.var("benefit_rate"), "==",
                 Expr.arith("mul",
                            Expr.num(Fraction(int(m.group(2)),
                                              100)),
                            Expr.var("weekly_insurable_earnings")))))),
    # ita-s117: "the tax ... is (a) 14% of the amount taxable,
    # if the amount taxable is equal to or less than ...
    # $57,375". A rate stated with an "if" cap in the same
    # clause is the implication: above the cap this paragraph
    # states nothing, at or under it the tax is the rate times
    # the amount. The built claim is that implication in
    # disjunction form (cap exceeded, or the formula), the
    # form the pre-registered model states. The threshold is
    # the dollar figure the cap names, in cents.
    (_c(r"\b(\d+)% of the amount taxable, if the amount "
        r"taxable is equal to or less than the amount "
        r"determined for the taxation year in respect of "
        r"\$([\d,]+)"),
     lambda m: Expr.or_(
         Expr.compare("amount_taxable", ">",
                      _cents(m.group(2))),
         Expr.compare_terms(
             Expr.var("tax"), "==",
             Expr.arith("mul",
                        Expr.num(Fraction(int(m.group(1)), 100)),
                        Expr.var("amount_taxable"))))),
    # ita-s118: the age-amount formula. The span runs from the
    # age condition through the whole formula statement,
    # including the tail that states how "income" is computed
    # (no section 79 gain included, no paragraph 20(1)(ww)
    # amount deductible): the model's `income` is the income
    # so computed, and the span carries those qualifiers
    # rather than dropping them. The claim form is the
    # implication the model states: the deduction formula is
    # granted to an individual who has attained the stated
    # age, so below that age this provision states nothing
    # (age < N, or the formula). B is the stated percentage
    # of "the amount, if any, by which the income would
    # exceed" the threshold: max(0, income - threshold), the
    # "if any" being exactly the floor at zero.
    (_c(r"\bhas attained the age of (\d+) years, there may "
        r"be deducted the amount determined by the formula "
        r"A × \(\$([\d,]+) – B\) where A is the appropriate "
        r"percentage for the year; and B is (\d+)% of the "
        r"amount, if any, by which the individual['’]s income "
        r"for the year would exceed \$([\d,]+) if, in "
        r"computing that income, no amount were included in "
        r"respect of a gain from a disposition of property to "
        r"which section 79 applies and no amount were "
        r"deductible under paragraph 20\(1\)\(ww\)"),
     lambda m: Expr.or_(
         Expr.compare("age", "<", int(m.group(1))),
         Expr.compare_terms(
             Expr.var("deduction"), "==",
             Expr.arith(
                 "mul", Expr.var("appropriate_percentage"),
                 Expr.arith(
                     "sub", Expr.num(_cents(m.group(2))),
                     Expr.arith(
                         "mul",
                         Expr.num(Fraction(int(m.group(3)),
                                           100)),
                         Expr.arith(
                             "max", Expr.num(0),
                             Expr.arith(
                                 "sub", Expr.var("income"),
                                 Expr.num(_cents(m.group(4))))))))))),
    # oas-s12: the floor between the two named amounts. The
    # span runs from the first amount's name through the
    # second's (across the name clauses blanked as scaffold
    # above, which are spaces in the text this pattern
    # searches); "shall be not less than" between the names
    # is the >=. The first name is the payment quarter's
    # maximum, the second the immediately preceding period's.
    (_c(r"\bthe maximum amount of the supplement\s+shall be "
        r"not less than the maximum amount of the supplement\b"),
     lambda m: Expr.compare_terms(
         Expr.var("supplement_max_current_quarter"), ">=",
         Expr.var("supplement_max_previous_period"))),
]

EXTRA_DOMAINS = {
    # clc-s174: hourly rates. The sets cross all three
    # mutation boundaries at regular rates 100 and 200: the
    # 1x line (100, 200), the 3/2 line (150, 300), and above
    # the 2x line (400).
    "regular_rate": {"values": [0, 100, 200]},
    "overtime_rate": {"values": [0, 100, 150, 200, 300, 400]},
    # ei-s14: weekly amounts in cents. Earnings 10000 and
    # 30000 make the 55%, 33%, and 50% (mutation) products
    # all integral, and the rate set carries each product.
    "weekly_insurable_earnings": {
        "values": [0, 10000, 30000], "unit": "cents"},
    "benefit_rate": {
        "values": [0, 3300, 5000, 5500, 9900, 15000, 16500],
        "unit": "cents"},
    # ita-s117: the amount set straddles the $57,375 cap
    # (5737500) on both sides and reaches the mutation's
    # tenfold cap (57375000); the tax set carries the 14% and
    # 15% (mutation) products of the in-cap amounts.
    "amount_taxable": {
        "values": [0, 100000, 5737500, 5737501, 57375000],
        "unit": "cents"},
    "tax": {
        "values": [0, 100, 14000, 15000, 803850, 860625,
                   5737500],
        "unit": "cents"},
    # ita-s118: income straddles the $25,921 kink (2592100),
    # where max(0, income - threshold) turns on; the
    # deduction set carries the formula's value at each
    # income for the percentage values below, the no-max
    # mutation's inflated value (1029615), and the dropped-
    # zero mutation's base (64080).
    "income": {
        "values": [0, 2592100, 3000000], "unit": "cents"},
    "appropriate_percentage": {
        "values": [Fraction(0), Fraction(15, 100), Fraction(1)]},
    "deduction": {
        "values": [0, 64080, 96120, 575536, 579615, 640800,
                   1029615],
        "unit": "cents"},
    # oas-s12: supplement maxima in cents; equal values
    # (56293, and 0) test the strict-> mutation, unequal
    # values in both directions test the flipped <= mutation.
    "supplement_max_current_quarter": {
        "values": [0, 56293, 100000], "unit": "cents"},
    "supplement_max_previous_period": {
        "values": [0, 56293, 100000], "unit": "cents"},
}
