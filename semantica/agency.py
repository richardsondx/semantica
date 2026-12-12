"""The declared agency vocabulary for termination events.

Two finite enums and the two readings of "terminated by an
employer" that divided the Ontario Court of Appeal and the
Supreme Court of Canada in Rizzo & Rizzo Shoes Ltd. (Re),
[1998] 1 S.C.R. 27. The Lean mirror of this vocabulary is
lean/LawLib/Agency.lean; the label order here is the code
order there.

- ONCA reading (narrow): the loss counts only when the
  direct agent is the employer.
- SCC reading (contextual): the loss counts when its cause
  is an employer-linked involuntary loss, namely a voluntary
  employer termination or a bankruptcy order. Employee
  fault, quitting, and frustration are not in this set;
  frustration is handled by the declared exclusion list in
  the statutory context, not by this reading.
"""
from __future__ import annotations

from .sir import Expr, enum_domain, merge_domains

TERMINATION_CAUSES = ["employer_voluntary", "bankruptcy_order",
                      "employee_quit", "willful_misconduct",
                      "frustration"]
DIRECT_AGENTS = ["employer", "trustee_or_court", "employee",
                 "operation_of_law"]


def agency_domain():
    return merge_domains(
        enum_domain("termination_cause", TERMINATION_CAUSES),
        enum_domain("direct_agent", DIRECT_AGENTS))


def direct_employer_act() -> Expr:
    """DirectEmployerAct: direct_agent = employer."""
    return Expr.compare("direct_agent", "==", "employer")


def employer_linked_involuntary_loss() -> Expr:
    """EmployerLinkedInvoluntaryLoss: the cause is a
    voluntary employer termination or a bankruptcy order."""
    return Expr.or_(
        Expr.compare("termination_cause", "==",
                     "employer_voluntary"),
        Expr.compare("termination_cause", "==",
                     "bankruptcy_order"))


# The world the two courts divided on: the receiver's
# bankruptcy ended the jobs; no employer fired anyone.
RIZZO_WORLD = {"termination_cause": "bankruptcy_order",
               "direct_agent": "trustee_or_court"}

# The declared groupings over the cause labels, used by the
# Rizzo context builder (semantica/rizzo.py) to build its
# scope predicates. The competing readings themselves are
# registry data (rules/readings/rizzo-termination.json).
INVOLUNTARY_LOSSES = ("employer_voluntary", "bankruptcy_order",
                      "frustration")
FAULT_OR_QUIT = ("employee_quit", "willful_misconduct")
