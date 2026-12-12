"""Statistics for the SCLB arm comparison: exact McNemar
tests on paired binary outcomes and Wilson score intervals.

Pure standard library. The McNemar test is exact: under the
null, the discordant pairs split evenly, so the two-sided
p-value is twice the smaller binomial tail over the
discordant count, capped at 1. Wilson intervals are the
standard score intervals for a proportion; they describe
the precision of an observed rate on this benchmark, and
the benchmark's cases are curated, so the intervals do not
by themselves generalize to Canadian law as a whole.
"""
from __future__ import annotations

import math


def wilson_interval(successes: int, n: int,
                    z: float = 1.959964) -> tuple:
    """The 95% Wilson score interval for successes out of n."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n
                            + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value.

    b: pairs where the first system is right and the second
    is wrong. c: pairs where the first is wrong and the
    second is right. Concordant pairs carry no information
    for this test and are excluded by construction."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) \
        * (0.5 ** n)
    return min(1.0, 2.0 * tail)


def paired_table(outcomes_a: list, outcomes_b: list) -> dict:
    """Build the paired table from two aligned outcome lists
    of booleans (True = correct)."""
    assert len(outcomes_a) == len(outcomes_b)
    both_right = sum(1 for x, y in zip(outcomes_a, outcomes_b)
                     if x and y)
    a_only = sum(1 for x, y in zip(outcomes_a, outcomes_b)
                 if x and not y)
    b_only = sum(1 for x, y in zip(outcomes_a, outcomes_b)
                 if not x and y)
    both_wrong = sum(1 for x, y in zip(outcomes_a, outcomes_b)
                     if not x and not y)
    return {"both_right": both_right, "a_only": a_only,
            "b_only": b_only, "both_wrong": both_wrong,
            "mcnemar_p": mcnemar_exact(a_only, b_only)}
