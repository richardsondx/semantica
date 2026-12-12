# Rizzo & Rizzo Shoes Ltd. (Re), [1998] 1 S.C.R. 27

The dispute: when Rizzo Shoes went bankrupt, a receiver wound
the company up and the employees lost their jobs. Ontario's
Employment Standards Act required notice or pay in lieu when
an employee was "terminated by an employer". The Ontario
Court of Appeal read those words narrowly: only a direct act
of the employer is a termination by the employer, and a
bankruptcy is not one. The Supreme Court of Canada read them
in context: the Act's own exclusion list does not name
bankruptcy, and Ontario's Interpretation Act, s. 10 requires
a fair, large and liberal construction of a remedial Act.
Bankruptcy terminations are covered.

`run_rizzo.py` reproduces the structure of that dispute with
no hidden steps:

1. **Bare text.** The phrase alone grounds to the literal
   agency reading. The contextual reading is a declared
   competing interpretation. The two disagree, so the verdict
   is AMBIGUOUS. Under the Rizzo scenario (cause is a
   bankruptcy order, direct agent is the trustee), the
   kernel's counterexample is the exact world the courts
   divided on.
2. **1996.** The precedent graph holds the 1995 Court of
   Appeal ruling and the 1998 Supreme Court ruling. At a
   1996 query date the graph's highest tier is not active,
   and the declared resolution rule selects nothing: a
   lower-tier ruling does not close a question the higher
   court has taken up. Verdict: AMBIGUOUS, with the chain
   pinned in the certificate.
3. **Context and canons.** The statutory context bundle
   (semantica/rizzo.py) carries the Act's exclusion
   categories and the Interpretation Act, s. 10 directive.
   Canon-Expressio-Unius rejects the narrow reading: it
   leaves bankruptcy uncovered, and the declared exclusion
   list does not enumerate bankruptcy. Canon-Remedial-Liberal
   then selects the contextual reading, which covers the
   most involuntary-loss events. Verdict: VERIFIED, with
   every sibling section's SHA-256 hash and both canon
   premises pinned in the certificate. With the canons
   switched off, the same stage returns to AMBIGUOUS.
4. **1998 and after.** The Supreme Court precedent is active
   and outranks the 1995 ruling, which the chain records as
   overruled. The contextual reading is VERIFIED. The narrow
   reading is REFUTED, and under the Rizzo scenario its
   counterexample is the bankruptcy world.

Two honesty notes. The exclusions section in the context
bundle is a structured excerpt: it names the exclusion
categories the Act and its regulations enumerate, as
described in the case; it is not a verbatim quote of one
subsection. The Interpretation Act, s. 10 section is the
section's text, and the primary section is the disputed
phrase exactly as the case reports it. The 1995 precedent
date is carried at year precision; the Supreme Court's
decision date, January 22, 1998, is the reported date.

The Lean mirrors of the machinery are lean/LawLib/Agency.lean,
lean/LawLib/Canons.lean, and lean/LawLib/Authority.lean.
