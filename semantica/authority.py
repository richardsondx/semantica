"""Authority hierarchy and precedent resolution.

An AuthorityGraph is declared data: precedent nodes with a
court tier, an effective window, the provision they govern,
and the reading they adopt. Resolution at a query date is
deterministic: among the precedents active at that date for
the provision, a reading is selected only when the highest
tier present in the graph for that provision is active;
a lower-tier ruling alone leaves the question open (the
checker reports the readings as undecided rather than
treating an appellate ruling as the last word while a
supreme appeal is the live question). Every resolution is
recorded in an authority_chain that rides inside the
certificate, and verification replays it from the graph
snapshot the certificate carries.
"""
from __future__ import annotations

from dataclasses import dataclass, field

TIERS = {"AdminTribunal": 1, "TrialCourt": 2,
         "AppellateCourt": 3, "SupremeCourt": 4,
         "Constitutional": 5}


@dataclass
class PrecedentNode:
    id: str                 # a declared node id
    citation: str           # the case citation, as declared
    tier: str               # a key of TIERS
    provision: str          # the source text key governed
    reading: str            # the reading name adopted
    effective_from: str     # ISO date
    superseded_on: str | None = None
    overrules: list = field(default_factory=list)  # node ids
    # Provisions a Constitutional (tier 5) node declares
    # invalid. Only tier 5 nodes may carry these links; a
    # lower-tier node carrying one voids nothing.
    invalidates: list = field(default_factory=list)

    def active_at(self, date: str) -> bool:
        if date < self.effective_from:
            return False
        if self.superseded_on is not None and \
                date >= self.superseded_on:
            return False
        return True

    def to_json(self) -> dict:
        return {"id": self.id, "citation": self.citation,
                "tier": self.tier, "provision": self.provision,
                "reading": self.reading,
                "effective_from": self.effective_from,
                "superseded_on": self.superseded_on,
                "overrules": list(self.overrules),
                "invalidates": list(self.invalidates)}

    @staticmethod
    def from_json(d: dict) -> "PrecedentNode":
        return PrecedentNode(
            id=d["id"], citation=d["citation"], tier=d["tier"],
            provision=d["provision"], reading=d["reading"],
            effective_from=d["effective_from"],
            superseded_on=d.get("superseded_on"),
            overrules=list(d.get("overrules", [])),
            invalidates=list(d.get("invalidates", [])))


@dataclass
class AuthorityGraph:
    nodes: list = field(default_factory=list)

    def to_json(self) -> dict:
        return {"nodes": [n.to_json() for n in self.nodes]}

    @staticmethod
    def from_json(d: dict) -> "AuthorityGraph":
        return AuthorityGraph(
            nodes=[PrecedentNode.from_json(n)
                   for n in d["nodes"]])

    def for_provision(self, provision: str) -> list:
        return [n for n in self.nodes
                if n.provision == provision]


def resolve(graph: AuthorityGraph, provision: str,
            query_date: str) -> dict:
    """Deterministic precedent resolution at a date.
    Returns {"selected": reading name or None,
    "selected_node": id or None, "active": [ids],
    "overruled": [ids], "reasons": [...]}."""
    nodes = graph.for_provision(provision)
    active = [n for n in nodes if n.active_at(query_date)]
    reasons = []
    if not active:
        reasons.append(
            f"no precedent for this provision is active at "
            f"{query_date}")
        return {"selected": None, "selected_node": None,
                "active": [], "overruled": [], "reasons": reasons}
    top_tier = max(TIERS[n.tier] for n in nodes)
    active_top = [n for n in active if TIERS[n.tier] == top_tier]
    if not active_top:
        reasons.append(
            f"at {query_date} the highest active authority is "
            f"{max(active, key=lambda n: TIERS[n.tier]).tier}, "
            "below the highest tier in the graph for this "
            "provision; a lower-tier ruling does not close a "
            "question the higher court has taken up, so no "
            "reading is selected")
        return {"selected": None, "selected_node": None,
                "active": [n.id for n in active],
                "overruled": [], "reasons": reasons}
    winner = max(active_top, key=lambda n: n.effective_from)
    overruled = set(winner.overrules)
    for n in active:
        if n.id != winner.id and TIERS[n.tier] < TIERS[winner.tier]:
            overruled.add(n.id)
    reasons.append(
        f"{winner.citation} ({winner.tier}, effective "
        f"{winner.effective_from}) is the highest active "
        f"authority at {query_date} and adopts the reading "
        f"{winner.reading}")
    return {"selected": winner.reading,
            "selected_node": winner.id,
            "active": [n.id for n in active],
            "overruled": sorted(overruled), "reasons": reasons}


def decide_lowering(graph: AuthorityGraph, provision: str,
                    readings: dict):
    """Lower the graph to an Expr.decide over precedent
    activity predicates: guards are precedent_<id>_active
    booleans in resolution order (highest tier, then latest
    first), outcomes are the adopted readings, and the
    default is the literal reading (the first entry of the
    readings dict). The kernel decides claims against this
    form under declared assumptions about which precedents
    are active."""
    from .sir import Expr
    nodes = sorted(graph.for_provision(provision),
                   key=lambda n: (TIERS[n.tier], n.effective_from),
                   reverse=True)
    pairs = [(Expr.var(f"precedent_{n.id}_active"),
              readings[n.reading]) for n in nodes]
    default = next(iter(readings.values()))
    return Expr.decide(pairs, default)


def provision_status(graph: AuthorityGraph, provision: str,
                     on_date: str) -> str:
    """"void" when an active Constitutional (tier 5) node
    invalidates the provision at the date, else "in_force".
    Only a tier 5 node can void a provision; a lower-tier
    node's invalidates link has no effect."""
    for node in graph.nodes:
        if node.tier == "Constitutional" \
                and provision in node.invalidates \
                and node.active_at(on_date):
            return "void"
    return "in_force"


def invalidated_at(graph: AuthorityGraph, on_date: str) -> list:
    """Every provision voided by an active tier 5 node at
    the date, sorted."""
    targets = {p for n in graph.nodes for p in n.invalidates}
    return sorted(p for p in targets
                  if provision_status(graph, p, on_date)
                  == "void")


def chain_for(graph: AuthorityGraph, provision: str,
              query_date: str) -> dict:
    """The authority_chain record carried in a certificate:
    the graph snapshot, the query, and the resolution, so
    verification replays exactly this."""
    res = resolve(graph, provision, query_date)
    return {"provision": provision, "query_date": query_date,
            "graph": graph.to_json(),
            "selected": res["selected"],
            "selected_node": res["selected_node"],
            "active": res["active"],
            "overruled": res["overruled"],
            "invalidated": invalidated_at(graph, query_date),
            "reasons": res["reasons"]}


def replay_chain(chain: dict) -> list:
    """Recompute a certificate's authority chain from its
    carried graph snapshot. Any stated value that does not
    match the recomputation is a problem."""
    problems = []
    try:
        graph = AuthorityGraph.from_json(chain["graph"])
        res = resolve(graph, chain["provision"],
                      chain["query_date"])
    except Exception as e:  # malformed chain: report, never crash
        return [f"authority chain cannot be replayed: {e}"]
    if res["selected"] != chain.get("selected"):
        problems.append(
            "authority chain states selected reading "
            f"{chain.get('selected')!r} but replaying the "
            f"carried graph at {chain.get('query_date')} "
            f"selects {res['selected']!r}")
    if res["selected_node"] != chain.get("selected_node"):
        problems.append("authority chain states a selected "
                        "precedent that replay does not produce")
    if sorted(res["active"]) != sorted(chain.get("active", [])):
        problems.append("authority chain states a different "
                        "active precedent set than replay")
    if sorted(res["overruled"]) != sorted(chain.get("overruled", [])):
        problems.append("authority chain states a different "
                        "overruled set than replay")
    voided = invalidated_at(graph, chain["query_date"])
    if voided != chain.get("invalidated", []):
        problems.append("authority chain states a different "
                        "invalidated set than replay")
    return problems
