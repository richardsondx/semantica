# Bilingual legislation: two texts, one formalization

Status: research. The pilot records the gap; no French grounding rule exists yet.

## The challenge

Canadian federal legislation is enacted in English and French, and
both versions are equally authoritative. Courts read the two together
and look for the shared meaning (R. v. Daoust, 2004 SCC 6). A
formalization project that works from the English text alone uses
half the evidence Parliament produced.

## The approach

Ground each version separately, under its own declared rules, into
two reference interpretations. Then check one formalization against
both. Three outcomes are possible, and all three are useful:

- Both versions agree with the formalization: the certificate carries
  two independent source constraints.
- One version disagrees: the counterexample names the version and the
  situation. At least one reading of the law contradicts the encoding.
- The two versions disagree with each other: AMBIGUOUS, with a witness
  world. The system has found a place where the shared meaning is
  genuinely unsettled, and it says so instead of picking a side.

## What exists today

The pilot's French provision (Canada Elections Act, s. 3) returns
UNSUPPORTED, recorded in
[lean-canadian-law/pilot/RESULTS.md](lean-canadian-law/pilot/RESULTS.md).
The certificate format already supports competing interpretations and
the AMBIGUOUS state. What is missing is the French grounding rules,
starting with the counterparts of G1 and G3 ("18 ans ou plus").

## Why this matters

Bilingual triangulation is the cheapest independent evidence available
in Canadian law: a second authoritative text, produced by a separate
drafting process, constraining the same formalization. It is also the
clearest demonstration of the project's core claim, that agreement
between independent sources is evidence, and a kernel can check what
follows from it.
