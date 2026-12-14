"""Chunk D1 phrase maps (benchmark100 climb, Commit 4).

Arithmetic-formula provisions. See semantica/phrase_maps.py
for the discipline each list follows. The patterns here key on
each formula's own words and their builders return a complete
semantica.sir Expr (the machinery accepts an Expr-returning
builder as one leaf over its match span). A formula pattern's
span is the whole statement of the formula: a narrower span
would leave the statement's frame words as opaque remainders
(the whole-limb span precedent from chunk A's cpp-s21 entry).
Money variables are in cents, the unit the model language
canonicalizes dollars to; the declared domains are explicit
boundary-focused value sets, small enough to enumerate, that
still cross every cap, threshold, and min/max side the
pre-registered mutations probe.
"""
from __future__ import annotations

import re
from fractions import Fraction

from semantica.sir import Expr


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


def _cents(text):
    """A dollar figure in the text ("$1,000") as integer cents,
    the unit the model language canonicalizes dollars to."""
    return int(text.replace(",", "")) * 100


def _ita_s162_penalty(m):
    # "$A for each day of default but not exceeding $B" is the
    # capped per-day product min(A * days, B), in cents.
    per_day = _cents(m.group(1))
    cap = _cents(m.group(2))
    return Expr.compare_terms(
        Expr.var("penalty"), "==",
        Expr.arith("min",
                   Expr.arith("mul", Expr.num(per_day),
                              Expr.var("days_of_default")),
                   Expr.num(cap)))


def _ei_s67_premium(m):
    # "a premium equal to their insurable earnings multiplied
    # by the premium rate" is the product of the two named
    # quantities.
    return Expr.compare_terms(
        Expr.var("premium"), "==",
        Expr.arith("mul", Expr.var("insurable_earnings"),
                   Expr.var("premium_rate")))


def _ita_s38_taxable_gain(m):
    # "is 1/2 of the taxpayer's capital gain" is the half
    # product, with the exact rational 1/2 the text states.
    return Expr.compare_terms(
        Expr.var("taxable_capital_gain"), "==",
        Expr.arith("mul", Expr.num(Fraction(1, 2)),
                   Expr.var("capital_gain")))


def _cpp_s9_employer_contribution(m):
    # "the product obtained when the contribution rate ...
    # is multiplied by the lesser of (a) the contributory
    # salary and wages ..., minus ... the employee's basic
    # exemption ..., and (b) the maximum contributory
    # earnings ..., minus ... salary and wages on which a
    # base contribution has been made ... under a provincial
    # pension plan" is rate * min(salary - exemption,
    # max_earnings - provincial_plan_salary). The builder
    # constructs exactly that; the pattern anchors every
    # formula element's words in order.
    return Expr.compare_terms(
        Expr.var("employer_contribution"), "==",
        Expr.arith(
            "mul", Expr.var("contribution_rate"),
            Expr.arith(
                "min",
                Expr.arith("sub", Expr.var("contributory_salary"),
                           Expr.var("basic_exemption")),
                Expr.arith("sub",
                           Expr.var("max_contributory_earnings"),
                           Expr.var("provincial_plan_salary")))))


def _cpp_s10_self_employed_contribution(m):
    # The self-employed parallel of cpp-s9: "the lesser of
    # (a) the individual's contributory self-employed
    # earnings ..., minus the amount by which the
    # individual's basic exemption ... exceeds the aggregate
    # of (i) ... and (ii) ..." is earnings - (exemption -
    # aggregate); "(b) the individual's maximum contributory
    # earnings ..., minus the individual's salary and wages
    # ... on which a base contribution has been made ... and
    # the amount ... under a provincial pension plan" is
    # max_earnings - salary_with_contribution -
    # provincial_salary_with_contribution. The pattern
    # anchors both aggregate limbs (i) and (ii) and both
    # (b) subtractions.
    return Expr.compare_terms(
        Expr.var("self_employed_contribution"), "==",
        Expr.arith(
            "mul", Expr.var("contribution_rate"),
            Expr.arith(
                "min",
                Expr.arith(
                    "sub", Expr.var("contributory_earnings"),
                    Expr.arith(
                        "sub", Expr.var("basic_exemption"),
                        Expr.var("aggregate_exemption_deductions"))),
                Expr.arith(
                    "sub",
                    Expr.arith(
                        "sub",
                        Expr.var("max_contributory_earnings"),
                        Expr.var("salary_with_contribution")),
                    Expr.var("provincial_salary_with_contribution")))))


def _cpp_s12_contributory_salary(m):
    # "is the person's income ... plus any deductions ...
    # otherwise than under paragraph 8(1)(c) ..., but does
    # not include any such income received by the person
    # (d) after they reach seventy years of age" is income +
    # other_deductions - income_received_after_age_70.
    return Expr.compare_terms(
        Expr.var("contributory_salary"), "==",
        Expr.arith(
            "sub",
            Expr.arith("add", Expr.var("pensionable_income"),
                       Expr.var("other_deductions")),
            Expr.var("income_received_after_age_70")))


PREDICATES = []

SCAFFOLD = [
    # ita-s38: the purpose frame opening the definition; it
    # states what the definition is for, not a condition.
    _c(r"\bFor the purposes of this Act\b"),
    # ita-s38: the scope header naming the exception
    # paragraphs (a.1) to (a.3). What those paragraphs state
    # lives in them, not in this text; the same treatment as
    # the scope-header scaffold chunk A declared for ei-s10.
    _c(r"\(a\) subject to paragraphs \(a\.1\) to \(a\.3\)"),
]

WITHIN_RENAMES = []

EXTRA_PATTERNS = [
    # ita-s162: the capped per-day penalty. The span is the
    # whole sentence: the default trigger ("fails to file a
    # return as required") is the frame the formula's
    # days_of_default variable presupposes, and the
    # pre-registered model states the amount only.
    (_c(r"\bEvery person who fails to file a return as "
        r"required by subsection 150\(3\) is liable to a "
        r"penalty of \$([\d,]+) for each day of default but "
        r"not exceeding \$([\d,]+)\b"),
     _ita_s162_penalty),
    # ei-s67: the premium product. The span runs from the
    # subject head through the rate's source phrase ("set
    # under section 66 or 66.32", which the model folds into
    # premium_rate); the "Subject to section 70" header and
    # the "as the case may be" tail are handled by the
    # header rule and chunk C's scaffold respectively.
    (_c(r"\ba person employed in insurable employment shall "
        r"pay, by deduction as provided in subsection "
        r"82\(1\), a premium equal to their insurable earnings "
        r"multiplied by the premium rate set under section "
        r"66 or 66\.32\b"),
     _ei_s67_premium),
    # ita-s38: the half of the capital gain. The purpose
    # frame and the subject-to header are scaffolded above,
    # so the span is the definition's operative clause.
    (_c(r"\ba taxpayer['’]s taxable capital gain for a "
        r"taxation year from the disposition of any property "
        r"is ½ of the taxpayer['’]s capital gain for the year "
        r"from the disposition of the property\b"),
     _ita_s38_taxable_gain),
    # cpp-s9: the employer contribution product over the
    # lesser of the two net amounts. The span is the whole
    # sentence; the gap between the contribution head and
    # "the product obtained" is the payment-year frame,
    # covered by the span so it cannot ride as a remainder.
    (_c(r"\bEvery employer shall, in respect of each employee "
        r"employed by the employer in pensionable employment, "
        r"make an employer['’]s base contribution\b[\s\S]*?"
        r"\bthe product obtained when the contribution rate "
        r"for employers for the year is multiplied by the "
        r"lesser of \(a\) the contributory salary and wages of "
        r"the employee for the year paid by the employer, "
        r"minus such amount as or on account of the "
        r"employee['’]s basic exemption for the year as is "
        r"prescribed, and \(b\) the maximum contributory "
        r"earnings of the employee for the year, minus the "
        r"amount, if any, that is determined in the prescribed "
        r"manner to be the employee['’]s salary and wages on "
        r"which a base contribution has been made for the year "
        r"by the employer with respect to the employee under "
        r"a provincial pension plan\b"),
     _cpp_s9_employer_contribution),
    # cpp-s10: the self-employed contribution product over
    # the lesser of the two net amounts. The span is the
    # whole sentence; every formula element is anchored in
    # order, including both aggregate limbs and both (b)
    # subtractions.
    (_c(r"\bEvery individual who is resident in Canada for "
        r"the purposes of the Income Tax Act during a year "
        r"and who has contributory self-employed earnings for "
        r"the year shall make a base contribution for the "
        r"year of an amount equal to the product obtained "
        r"when the contribution rate for self-employed persons "
        r"for the year is multiplied by the lesser of \(a\) "
        r"the individual['’]s contributory self-employed "
        r"earnings for the year, minus the amount by which "
        r"the individual['’]s basic exemption for the year "
        r"exceeds the aggregate of \(i\) all amounts deducted "
        r"as prescribed on account of the individual['’]s "
        r"basic exemption for the year whether by one or more "
        r"employers pursuant to section 8, and \(ii\) all "
        r"amounts deducted as prescribed by or under a "
        r"provincial pension plan on account of any like "
        r"exemption for the year whether by one or more "
        r"employers pursuant to that plan, and \(b\) the "
        r"individual['’]s maximum contributory earnings for "
        r"the year, minus the individual['’]s salary and "
        r"wages, if any, on which a base contribution has "
        r"been made for the year and the amount, if any, that "
        r"is determined in the prescribed manner to be the "
        r"individual['’]s salary and wages on which a base "
        r"contribution has been made for the year by the "
        r"individual under a provincial pension plan\b"),
     _cpp_s10_self_employed_contribution),
    # cpp-s12: the contributory salary definition. The span
    # is the whole sentence: the defined-quantity head ("The
    # amount of the contributory salary and wages of a
    # person for a year") names the model's
    # contributory_salary and is part of the statement's
    # span, as with the whole-limb spans above.
    (_c(r"\bThe amount of the contributory salary and wages "
        r"of a person for a year is the person['’]s income "
        r"for the year from pensionable employment, computed "
        r"in accordance with the Income Tax Act, plus any "
        r"deductions for the year made in computing that "
        r"income otherwise than under paragraph 8\(1\)\(c\) "
        r"of that Act, but does not include any such income "
        r"received by the person \(d\) after they reach "
        r"seventy years of age\b"),
     _cpp_s12_contributory_salary),
]

EXTRA_DOMAINS = {
    # ita-s162: days cross the cap point (1000 * 5 = 5000);
    # penalty carries the products, the cap, and the
    # uncapped and raised-cap values the mutations probe.
    "days_of_default": {"rates": {"1000": "cents"}, "values": [0, 1, 4, 5, 6, 10],
                        "unit": "days"},
    "penalty": {"values": [0, 100, 1000, 4000, 5000, 6000,
                           10000, 50000],
                "unit": "cents"},
    # ei-s67: earnings and the products the rate set yields.
    # The rate values are whole numbers: the climb's
    # counterexample reporting serializes worlds as JSON,
    # which Fraction values do not survive, and the product
    # shape is decided by the separating worlds at rates 1
    # and 2 (the +1, sum, and missing-factor mutations all
    # separate there).
    "insurable_earnings": {"values": [0, 100000, 5000000],
                           "unit": "cents"},
    "premium_rate": {"values": [0, 1, 2]},
    "premium": {"values": [0, 100000, 200000, 5000000,
                           10000000],
                "unit": "cents"},
    # ita-s38: gains and their halves; the quarter value the
    # second mutation probes is present so its worlds are
    # decided on the formula, not on a missing value.
    "capital_gain": {"values": [0, 100000, 500000, 10000000],
                     "unit": "cents"},
    "taxable_capital_gain": {"values": [0, 25000, 50000,
                                        250000, 5000000],
                             "unit": "cents"},
    # cpp-s9 / cpp-s10 shared quantities: the rate set holds
    # two whole-number scales (see the ei-s67 note on rate
    # values); the amount sets put both limbs of each lesser-
    # of on both sides of the other.
    "contribution_rate": {"values": [1, 2]},
    "basic_exemption": {"values": [0, 200000],
                        "unit": "cents"},
    "max_contributory_earnings": {"values": [700000, 900000,
                                             2000000],
                                  "unit": "cents"},
    # cpp-s9's first limb variable and cpp-s12's result
    # variable share the model name contributory_salary, so
    # one declaration serves both provisions (the climb
    # checks each provision over its own reference domain).
    # The set carries cpp-s9's limb values (crossing the
    # basic exemption) and every signed combination cpp-s12's
    # income + deductions - after-70 formula produces over
    # the sets declared below, including the 400000 result
    # its distinguishing worlds use.
    "contributory_salary": {
        "values": [0, 100000, 200000, 300000, 400000, 500000,
                   600000, 800000, 1000000, 4800000, 4900000,
                   5000000, 5100000],
        "unit": "cents"},
    "provincial_plan_salary": {"values": [0, 200000],
                               "unit": "cents"},
    "employer_contribution": {
        "values": [-200000, -20000, 0, 50000, 60000, 70000,
                   80000, 100000, 500000, 600000, 700000,
                   800000, 1000000],
        "unit": "cents"},
    # cpp-s10
    "contributory_earnings": {"values": [0, 1000000],
                              "unit": "cents"},
    "aggregate_exemption_deductions": {"values": [0, 50000],
                                       "unit": "cents"},
    "salary_with_contribution": {"values": [0, 100000],
                                 "unit": "cents"},
    "provincial_salary_with_contribution": {
        "values": [0, 200000], "unit": "cents"},
    "self_employed_contribution": {
        "values": [-200000, -20000, -150000, -15000, 0, 5000,
                   50000, 60000, 70000, 80000, 85000, 90000,
                   100000, 105000, 600000, 700000, 800000,
                   850000, 900000, 1000000, 1050000],
        "unit": "cents"},
    # cpp-s12: the income, the added deductions, and the
    # after-70 subtraction, with the result set carrying
    # every signed combination the three produce.
    "pensionable_income": {"values": [0, 500000, 5000000],
                           "unit": "cents"},
    "other_deductions": {"values": [0, 100000],
                         "unit": "cents"},
    "income_received_after_age_70": {"values": [0, 200000],
                                     "unit": "cents"},
}
