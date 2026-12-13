/-
LawLib: shared legal primitives for statute files.

One import point for the pre-audited building blocks. A statute
file writes `import LawLib` (or imports one module) and states its
section with these predicates instead of restating comparisons,
forces, and priority rules in every file.

Every module in this package builds with no `sorry` and no axioms
beyond the standard three (`propext`, `Classical.choice`,
`Quot.sound`). CI builds this package on every pull request.
-/

import LawLib.Time
import LawLib.Money
import LawLib.Deontic
import LawLib.Defeasible
import LawLib.CA
import LawLib.Bilingual
import LawLib.Invalidation
import LawLib.Priority
import LawLib.Definitions
