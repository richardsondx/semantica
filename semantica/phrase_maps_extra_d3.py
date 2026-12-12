"""Chunk D3 phrase maps (benchmark100 climb, Commit 4).

See semantica/phrase_maps.py for the discipline each list follows.
Every entry here names the provision it serves. Mappings that
were tested and withheld are not in this file; the chunk report
names them and the mechanism that blocks their provision.

The provisions in this chunk state their claim as one formula or
one case split, not as a conjunction of independent clause
leaves: a "shorter of" definition (ei-s8-1), a two-case amount
(ei-s14-1-1), an entitlement that runs until the earlier of two
dates (ei-s36), and a three-tier penalty split (fda-s31). For
each of them the EXTRA_PATTERNS entry below spans the whole
operative text and its builder returns the complete claim as one
Expr (the Commit 4 Expr-builder path in compositional.py). A
per-piece decomposition cannot produce these shapes: the flat
assembly conjoins or disjoins clause leaves by their split
joiners, and none of these claims is a flat join of its pieces
(ei-s36's pieces, for example, are shredded by the comma list
inside its own antecedent, and fda-s31's "or to both" sentencing
alternations split its tiers into or-joined fragments whose caps
the model states conjunctively).
"""
from __future__ import annotations

import re
from fractions import Fraction

from semantica.sir import Expr


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


def _ei_s8_1(m):
    # "the qualifying period ... is the shorter of (a) the
    # 52-week period ... and (b) the period that begins on the
    # first day of an immediately preceding benefit period ...":
    # the (b) period's length in weeks is the model's
    # weeks_since_preceding_benefit_period, and "the shorter of"
    # is min over the two lengths.
    return Expr.compare_terms(
        Expr.var("qualifying_period_weeks"), "==",
        Expr.arith("min", Expr.num(52),
                   Expr.var("weeks_since_preceding_benefit_period")))


def _ei_s14_1_1(m):
    # "(a) $750 if the claimant's benefit period begins during
    # the years 1997 to 2000; and (b) if ... in a subsequent
    # year, the maximum yearly insurable earnings divided by
    # 52": a two-case amount. The $750 is 75000 cents, the unit
    # money canonicalizes to. Division by the constant 52 is
    # multiplication by its reciprocal, the same fold the model
    # parser makes.
    return Expr.or_(
        Expr.and_(
            Expr.compare("benefit_period_year", "<=", 2000),
            Expr.compare("max_weekly_insurable_earnings", "==",
                         75000)),
        Expr.and_(
            Expr.compare("benefit_period_year", ">", 2000),
            Expr.compare_terms(
                Expr.var("max_weekly_insurable_earnings"), "==",
                Expr.arith(
                    "mul",
                    Expr.var("max_yearly_insurable_earnings"),
                    Expr.num(Fraction(1, 52))))))


def _ei_s36(m):
    # "if a claimant loses an employment, or is unable to resume
    # an employment, because of a work stoppage attributable to
    # a labour dispute ..., the claimant is not entitled to
    # receive benefits until the earlier of (a) the end of the
    # work stoppage, and (b) the day on which the claimant
    # becomes regularly engaged elsewhere in insurable
    # employment": an implication. The antecedent is the whole
    # causal phrase, carried under the model's name
    # lost_employment_due_to_stoppage; "the earlier of" the two
    # dates is min over them, and the day benefits resume is
    # that earlier date.
    #
    # The antecedent is named inside this builder, NOT as a
    # PREDICATES entry: a canonical-predicate entry for the
    # antecedent phrase would also fire inside this pattern's
    # span (canonical-predicate leaves are not span-filtered
    # against condition-pattern leaves), and the clause assembly
    # would conjoin it, producing
    # lost_employment_due_to_stoppage AND (not(...) or ...),
    # which is a different claim from the model's implication.
    return Expr.or_(
        Expr.not_(Expr.var("lost_employment_due_to_stoppage")),
        Expr.compare_terms(
            Expr.var("benefits_resume_date"), "==",
            Expr.arith("min", Expr.var("stoppage_end_date"),
                       Expr.var("engaged_elsewhere_date"))))


def _fda_s31(m):
    # The penalty tiers of fda-s31, stated in the text in order:
    # summary conviction, first offence: fine not exceeding
    # five hundred dollars, term not exceeding three months;
    # summary conviction, subsequent offence: one thousand
    # dollars, six months; conviction on indictment: five
    # thousand dollars, three years (36 months). Dollar amounts
    # are cents, the canonical unit. Within a tier the fine cap
    # and the term cap are conjunctive (the text's "or to both"
    # is the sentencing alternation between them, not a
    # disjunction of the caps); the tiers themselves are the
    # disjunction. The conduct head ("every person who
    # contravenes ... is guilty of an offence and liable") is
    # the rule's frame and rides inside this pattern's span;
    # the model's content is the tier structure over the case
    # posture predicates summary_conviction and first_offence.
    return Expr.or_(
        Expr.and_(
            Expr.var("summary_conviction"),
            Expr.var("first_offence"),
            Expr.compare("fine", "<=", 50000),
            Expr.compare("term_months", "<=", 3)),
        Expr.and_(
            Expr.var("summary_conviction"),
            Expr.not_(Expr.var("first_offence")),
            Expr.compare("fine", "<=", 100000),
            Expr.compare("term_months", "<=", 6)),
        Expr.and_(
            Expr.not_(Expr.var("summary_conviction")),
            Expr.compare("fine", "<=", 500000),
            Expr.compare("term_months", "<=", 36)))


def _cc_s334(m):
    # The theft classification of cc-s334: branch (a) (value
    # more than $5,000, or a testamentary instrument) carries
    # an indictable maximum of 10 years; branch (b) (value not
    # more than $5,000) carries 2 years. Branch (b)'s exclusion
    # of testamentary instruments is stated by the (a)/(b)
    # partition itself, not by words inside branch (b), so the
    # claim is one case split over the whole provision and the
    # builder returns it whole. The summary-conviction
    # alternative appears in both branches and does not
    # distinguish them; the model's content is the indictable
    # cap by branch. Dollar amounts are cents.
    return Expr.or_(
        Expr.and_(
            Expr.or_(Expr.compare("stolen_value", ">", 500000),
                     Expr.var("testamentary_instrument")),
            Expr.compare("indictable_max_years", "==", 10)),
        Expr.and_(
            Expr.compare("stolen_value", "<=", 500000),
            Expr.not_(Expr.var("testamentary_instrument")),
            Expr.compare("indictable_max_years", "==", 2)))


PREDICATES = [
    # clc-s186: the whole provision is one definitional
    # predicate ("Vacation pay shall for all purposes be deemed
    # to be wages"). The span is the whole sentence, so the
    # qualifier "for all purposes" rides inside the predicate's
    # span and is not dropped; the model's name folds the
    # deeming into the predicate name. The provision's "shall"
    # is read as the interpretation's obligation modality by the
    # pipeline, outside this span's leaf.
    (_c(r"\bvacation pay shall for all purposes be deemed to "
        r"be wages\b"), "vacation_pay_deemed_wages"),
]

SCAFFOLD = [
    # ei-s8-1: the scope header ("Subject to subsections (2) to
    # (7)"), the same treatment the pipeline's own header rule
    # gives these words; it sets scope and is not a condition.
    _c(r"\bSubject to subsections \(2\) to \(7\)"),
    # ei-s36: the scope header ("Subject to the regulations").
    _c(r"\bSubject to the regulations\b"),
    # fda-s31: the scope header ("Subject to sections 31.1,
    # 31.2 and 31.4").
    _c(r"\bSubject to sections 31\.1, 31\.2 and 31\.4\b"),
]

WITHIN_RENAMES = []

EXTRA_PATTERNS = [
    # ei-s8-1: the whole definition, from its head to the final
    # cross-reference. The span covers both limbs of the
    # "shorter of", so no limb's frame words are left as a
    # remainder.
    (_c(r"\bthe qualifying period of an insured person is the "
        r"shorter of \(a\) the 52-week period\b.*\bunder "
        r"subsection 10\(1\)"),
     _ei_s8_1),
    # ei-s14-1-1: the whole two-case definition. The span runs
    # from the (a) case through the (b) case's divisor, so the
    # "; and" split between the cases cannot join them with the
    # wrong connective.
    (_c(r"\bThe maximum weekly insurable earnings is \(a\) "
        r"\$750\b.*\bthe maximum yearly insurable earnings "
        r"divided by 52\b"),
     _ei_s14_1_1),
    # ei-s36: the whole implication, antecedent and consequent.
    # The span runs from the "if" to the end of the (b) limb,
    # so the antecedent's internal list ("factory, workshop or
    # other premises") cannot shred the claim.
    (_c(r"\bif a claimant loses an employment\b.*\bbecomes "
        r"regularly engaged elsewhere in insurable employment\b"),
     _ei_s36),
    # fda-s31: the whole tier split. The span runs from the
    # conduct head to the final "or to both", so the sentencing
    # alternations inside the tiers cannot split the claim.
    (_c(r"\bevery person who contravenes\b.*\bor to both\b"),
     _fda_s31),
    # cc-s334: the whole classification. The span runs from
    # the conduct head to the last summary-conviction
    # alternative, so the branch structure stays inside one
    # leaf (see _cc_s334).
    (_c(r"\bevery one who commits theft\b.*\boffence "
        r"punishable on summary conviction\b"),
     _cc_s334),
]

EXTRA_DOMAINS = {
    # ei-s8-1: value sets straddle the 52-week boundary on both
    # sides (below, at, above), so the max mutation and the
    # 51-week mutation both have distinguishing worlds.
    "qualifying_period_weeks": {
        # 105 rides along for ei-s8-7, whose cap is 104 weeks:
        # its boundary mutation (105) needs a world at 105.
        "values": [0, 10, 51, 52, 53, 104, 105], "unit": "weeks"},
    "weeks_since_preceding_benefit_period": {
        "values": [0, 10, 51, 52, 53, 104], "unit": "weeks"},
    # ei-s14-1-1: years straddle the 2000/2001 boundary the
    # mutations move; the weekly values include both case
    # results (75000 at 3,900,000/52, 100000 at 5,200,000/52,
    # 25000 at 1,300,000/52) and the 750 figure the cents-slip
    # mutation substitutes.
    "benefit_period_year": {
        "values": [1997, 2000, 2001, 2025], "unit": "years"},
    "max_weekly_insurable_earnings": {
        "values": [750, 25000, 75000, 100000], "unit": "cents"},
    "max_yearly_insurable_earnings": {
        "values": [1300000, 3900000, 5200000], "unit": "cents"},
    # ei-s36: a twenty-day window for each date, so the three
    # dates vary independently and the min/max swap and the
    # dropped-antecedent mutation both have distinguishing
    # worlds, while the merged domain stays enumerable.
    "benefits_resume_date": {
        "type": "date", "values": ["2020-01-01", "2020-01-20"]},
    "stoppage_end_date": {
        "type": "date", "values": ["2020-01-01", "2020-01-20"]},
    "engaged_elsewhere_date": {
        "type": "date", "values": ["2020-01-01", "2020-01-20"]},
    # fda-s31: fine values straddle each tier cap (at, just
    # above, the next tier's cap, above the top cap), and term
    # values straddle each term cap the same way, so every
    # cap-changing mutation has a distinguishing world.
    # "fine" is also declared in phrase_maps_extra_a.py (a
    # range for ita-s238), and this dict entry replaces that
    # declaration in the merged map, so the value set is the
    # union of both provisions' boundary points: ita-s238's
    # 100000-cent floor (at the bound, for its strictness
    # mutation) and its 2500000-cent cap (with 2400001 above
    # its mutated 2400000 cap) ride alongside fda-s31's tier
    # caps. ita-s238's status was re-verified against this set.
    "fine": {
        "values": [0, 50000, 50001, 100000, 200000, 500000,
                   500001, 2400001, 2500000],
        "unit": "cents"},
    "term_months": {
        "values": [0, 3, 4, 6, 7, 36, 37], "unit": "months"},
    # cc-s334: values straddle the $5,000 boundary (500000
    # cents) on both sides, and the year caps carry both
    # branches' values plus a distinguishing third.
    "stolen_value": {
        "values": [0, 499999, 500000, 500001, 1000000],
        "unit": "cents"},
    "indictable_max_years": {
        "values": [0, 2, 10], "unit": "years"},
}
