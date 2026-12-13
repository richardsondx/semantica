"""Worked interpretation bundles, built from repo material.

Every bundle here is assembled from data the repository
already carries: the Rizzo and Bell ExpressVu declared
contexts and authority graphs, the lean-condition example,
and benchmark100 provisions. No source text is invented in
this module. The builders are the source of truth; the JSON
files under examples/interpretation-bundles/ are generated
from them, and a test holds the two in step.
"""
from __future__ import annotations

import json
from pathlib import Path

from .bundle import (BundleSection, CanonEntry, ClauseDisposition,
                     CompetingReading, Dependency, EvidenceSpan,
                     InterpretationBundle, Premise, Quantity,
                     SourceClause)
from .parser import parse_model_text
from .provenance import leaf_paths
from .readings import load_readings
from .rizzo import rizzo_context, rizzo_graph
from .sir import Domain, Expr, int_domain, merge_domains

ROOT = Path(__file__).resolve().parent.parent


def _span(section, span_id, text, kind):
    start = section.text.index(text)
    return EvidenceSpan(id=span_id, section_id=section.id,
                        start=start, end=start + len(text),
                        text=text, kind=kind)


def _clause(section, clause_id, text):
    start = section.text.index(text)
    return SourceClause(id=clause_id, section_id=section.id,
                        start=start, end=start + len(text),
                        text=text)


def _whole(section):
    return section.text


def _links(expr, span_id, rules=(), premises=()):
    return [{"node": path, "spans": [span_id],
             "rules": list(rules), "premises": list(premises)}
            for path in leaf_paths(expr)]


def _benchmark_entry(entry_id):
    data = json.loads(
        (ROOT / "benchmark100" / "provisions100.json")
        .read_text(encoding="utf-8"))
    return next(p for p in data["provisions"]
                if p["id"] == entry_id)


# ---------------------------------------------------------------- Rizzo

def rizzo_bundle() -> InterpretationBundle:
    context = rizzo_context()
    entry = load_readings()[context.primary.text]
    readings = entry["readings"]
    domain = entry["domain"]
    sections = [BundleSection(id=s.id, text=s.text, uri=s.uri,
                              role=s.role)
                for s in context.sections()]
    by_id = {s.id: s for s in sections}
    spans = [
        _span(by_id["esa-s40"], "span-rizzo-phrase",
              _whole(by_id["esa-s40"]), "direct source evidence"),
        _span(by_id["esa-exclusions"], "span-rizzo-exclusions",
              _whole(by_id["esa-exclusions"]),
              "direct source evidence"),
        _span(by_id["interpretation-act-s10"], "span-rizzo-ia10",
              _whole(by_id["interpretation-act-s10"]),
              "direct source evidence"),
    ]
    clauses = [
        _clause(by_id["esa-s40"], "clause-rizzo-phrase",
                _whole(by_id["esa-s40"])),
        _clause(by_id["esa-exclusions"],
                "clause-rizzo-exclusions",
                _whole(by_id["esa-exclusions"])),
        _clause(by_id["interpretation-act-s10"],
                "clause-rizzo-ia10",
                _whole(by_id["interpretation-act-s10"])),
    ]
    dispositions = [
        ClauseDisposition("clause-rizzo-phrase", "grounded",
                          span_ids=["span-rizzo-phrase"]),
        ClauseDisposition("clause-rizzo-exclusions", "grounded",
                          span_ids=["span-rizzo-exclusions"]),
        ClauseDisposition("clause-rizzo-ia10", "grounded",
                          span_ids=["span-rizzo-ia10"]),
    ]
    expr = readings["ONCA-narrow"]
    premises = [
        Premise(
            "premise-rizzo-literal",
            "The readings registry declares ONCA-narrow as "
            "the literal reading of the phrase.",
            "explicitly declared interpretation",
            justification="rules/readings/rizzo-termination"
                          ".json declares the readings and "
                          "names the literal one."),
        Premise(
            "premise-rizzo-onca",
            "The Ontario Court of Appeal adopted the "
            "ONCA-narrow reading in 1995.",
            "judicially established premise",
            justification="The declared authority graph "
                          "carries the 1995 Court of Appeal "
                          "node.",
            supports=["onca-1995"]),
        Premise(
            "premise-rizzo-scc",
            "The Supreme Court of Canada adopted the "
            "SCC-contextual reading in Rizzo & Rizzo Shoes "
            "Ltd. (Re), [1998] 1 S.C.R. 27.",
            "judicially established premise",
            justification="The judgment date is January 22, "
                          "1998, the reported decision date.",
            supports=["rizzo-scc-1998"]),
        Premise(
            "premise-rizzo-ia10",
            "Interpretation Act s. 10 directs a fair, large "
            "and liberal construction of every Act.",
            "direct source evidence",
            justification="The section text is carried as a "
                          "sibling section of this bundle.",
            supports=["canon-remedial-liberal"]),
    ]
    return InterpretationBundle(
        interpretation_id="rizzo-1998",
        source_document="Ontario Employment Standards Act, "
                        "provision carried in Rizzo",
        source_version="phrase as reported in [1998] 1 "
                       "S.C.R. 27",
        jurisdiction="Ontario, Canada",
        effective_date="1998-01-22",
        sections=sections,
        evidence_spans=spans,
        clauses=clauses,
        dispositions=dispositions,
        semantic_expression=expr,
        domain=domain,
        premises=premises,
        grounding_rules=[],
        interpretive_canons=[CanonEntry(
            "canon-remedial-liberal", "Canon-Remedial-Liberal")],
        authority_graph=rizzo_graph(),
        competing_interpretations=[
            CompetingReading(
                "reading-onca-narrow", "ONCA-narrow",
                readings["ONCA-narrow"],
                "judicially established premise",
                note="The literal reading, adopted by the "
                     "Ontario Court of Appeal in 1995."),
            CompetingReading(
                "reading-scc-contextual", "SCC-contextual",
                readings["SCC-contextual"],
                "judicially established premise",
                note="The contextual reading, adopted by the "
                     "Supreme Court of Canada in 1998."),
        ],
        dependencies=[
            Dependency(
                "dep-rizzo-exclusions", "esa-s40",
                "esa-exclusions", "exception", "plain",
                status="resolved",
                target_text=by_id["esa-exclusions"].text,
                note="The exclusion categories are carried "
                     "as a sibling section of this bundle."),
        ],
        provenance=_links(expr, "span-rizzo-phrase",
                          premises=["premise-rizzo-literal"]),
        review_status="declared",
        verification_scope="whole-provision")


# ---------------------------------------------------------------- Bell

def _load_bell_data():
    import importlib.util
    path = ROOT / "examples" / "bell-expressvu-2002" \
        / "bell_data.py"
    spec = importlib.util.spec_from_file_location(
        "bell_data", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def bell_bundle() -> InterpretationBundle:
    bell_data = _load_bell_data()
    context = bell_data.bell_context()
    entry = load_readings()[context.primary.text]
    readings = entry["readings"]
    domain = entry["domain"]
    sections = [BundleSection(id=s.id, text=s.text, uri=s.uri,
                              role=s.role)
                for s in context.sections()]
    by_id = {s.id: s for s in sections}
    primary_id = context.primary.id
    s2_id = "radiocommunication-act-s2"
    scheme_id = "broadcasting-act-scheme"
    spans = [
        _span(by_id[primary_id], "span-bell-phrase",
              _whole(by_id[primary_id]),
              "direct source evidence"),
        _span(by_id[s2_id], "span-bell-s2",
              _whole(by_id[s2_id]), "direct source evidence"),
        _span(by_id[scheme_id], "span-bell-scheme",
              _whole(by_id[scheme_id]),
              "direct source evidence"),
    ]
    clauses = [
        _clause(by_id[primary_id], "clause-bell-phrase",
                _whole(by_id[primary_id])),
        _clause(by_id[s2_id], "clause-bell-s2",
                _whole(by_id[s2_id])),
        _clause(by_id[scheme_id], "clause-bell-scheme",
                _whole(by_id[scheme_id])),
    ]
    dispositions = [
        ClauseDisposition("clause-bell-phrase", "grounded",
                          span_ids=["span-bell-phrase"]),
        ClauseDisposition("clause-bell-s2", "grounded",
                          span_ids=["span-bell-s2"]),
        ClauseDisposition("clause-bell-scheme", "grounded",
                          span_ids=["span-bell-scheme"]),
    ]
    expr = readings["BCCA-broad-lawful"]
    premises = [
        Premise(
            "premise-bell-literal",
            "The readings registry declares BCCA-broad-"
            "lawful as the literal reading of the phrase.",
            "explicitly declared interpretation",
            justification="rules/readings/bell-expressvu"
                          ".json declares the readings and "
                          "names the literal one."),
        Premise(
            "premise-bell-bcca",
            "The British Columbia Court of Appeal adopted "
            "the BCCA-broad-lawful reading in 2000.",
            "judicially established premise",
            justification="The declared authority graph "
                          "carries the 2000 Court of Appeal "
                          "node.",
            supports=["bcca-2000"]),
        Premise(
            "premise-bell-scc",
            "The Supreme Court of Canada adopted the "
            "SCC-scheme-licensed reading in Bell ExpressVu "
            "Limited Partnership v. Rex, 2002 SCC 42.",
            "judicially established premise",
            justification="The judgment date is April 26, "
                          "2002, the reported decision date.",
            supports=["scc-2002"]),
        Premise(
            "premise-bell-scheme",
            "The Broadcasting Act scheme states that the "
            "Canadian broadcasting system is owned and "
            "controlled by Canadians.",
            "direct source evidence",
            justification="The scheme text is carried as a "
                          "sibling section of this bundle.",
            supports=["canon-statutory-scheme"]),
    ]
    return InterpretationBundle(
        interpretation_id="bell-expressvu-2002",
        source_document="Radiocommunication Act, "
                        "s. 9(1)(c)",
        source_version="phrase as reported in 2002 SCC 42",
        jurisdiction="Canada",
        effective_date="2002-04-26",
        sections=sections,
        evidence_spans=spans,
        clauses=clauses,
        dispositions=dispositions,
        semantic_expression=expr,
        domain=domain,
        premises=premises,
        grounding_rules=[],
        interpretive_canons=[CanonEntry(
            "canon-statutory-scheme", "Canon-Statutory-Scheme")],
        authority_graph=bell_data.bell_graph(),
        competing_interpretations=[
            CompetingReading(
                "reading-bcca-broad", "BCCA-broad-lawful",
                readings["BCCA-broad-lawful"],
                "judicially established premise",
                note="The literal reading, adopted by the "
                     "British Columbia Court of Appeal in "
                     "2000."),
            CompetingReading(
                "reading-scc-scheme", "SCC-scheme-licensed",
                readings["SCC-scheme-licensed"],
                "judicially established premise",
                note="The scheme reading, adopted by the "
                     "Supreme Court of Canada in 2002."),
        ],
        dependencies=[
            Dependency(
                "dep-bell-definition", primary_id, s2_id,
                "definition", "defined term", status="resolved",
                target_text=by_id[s2_id].text,
                note="The s. 2 definition of a lawful "
                     "distributor is carried as a sibling "
                     "section of this bundle."),
        ],
        provenance=_links(expr, "span-bell-phrase",
                          premises=["premise-bell-literal"]),
        review_status="declared",
        verification_scope="whole-provision")


# ---------------------------------------------------------------- Elector

def elector_bundle() -> InterpretationBundle:
    entry = _benchmark_entry("cea-s3")
    text = (ROOT / "examples" / "lean-condition"
            / "source.txt").read_text(
                encoding="utf-8").strip()
    assert text == entry["text_en"]
    section = BundleSection(id="cea-s3", text=text,
                            uri=entry["url"], role="primary")
    spans = [
        _span(section, "span-elector-citizen",
              "Canadian citizen", "direct source evidence"),
        _span(section, "span-elector-age",
              "18 years of age or older",
              "direct source evidence"),
        _span(section, "span-elector-polling",
              "on polling day", "direct source evidence"),
        _span(section, "span-elector-qualified",
              "is qualified as an elector",
              "direct source evidence"),
    ]
    clauses = [
        _clause(section, "clause-elector-citizen",
                "Every person who is a Canadian citizen"),
        _clause(section, "clause-elector-age",
                "and who on polling day is 18 years of age "
                "or older"),
        _clause(section, "clause-elector-qualified",
                "is qualified as an elector."),
    ]
    dispositions = [
        ClauseDisposition(
            "clause-elector-citizen", "grounded",
            span_ids=["span-elector-citizen"]),
        ClauseDisposition(
            "clause-elector-age", "grounded",
            span_ids=["span-elector-age",
                      "span-elector-polling"]),
        ClauseDisposition(
            "clause-elector-qualified", "grounded",
            span_ids=["span-elector-qualified"]),
    ]
    expr = Expr.and_(Expr.compare("age", ">=", 18),
                     Expr.var("citizen"),
                     Expr.var("on_polling_day"))
    domain = merge_domains(
        int_domain("age", 0, 150),
        Domain(variables={
            "citizen": {"type": "bool", "values": [False, True]},
            "on_polling_day": {"type": "bool",
                               "values": [False, True]}}))
    links = [
        {"node": "expr/0", "spans": ["span-elector-age"],
         "rules": [], "premises": ["premise-elector-lean"]},
        {"node": "expr/1", "spans": ["span-elector-citizen"],
         "rules": [], "premises": ["premise-elector-lean"]},
        {"node": "expr/2", "spans": ["span-elector-polling"],
         "rules": [], "premises": ["premise-elector-lean"]},
    ]
    return InterpretationBundle(
        interpretation_id="cea-s3-elector",
        source_document="Canada Elections Act, s. 3",
        source_version="text carried in benchmark100, entry "
                       "cea-s3",
        jurisdiction="Canada",
        effective_date="",
        sections=[section],
        evidence_spans=spans,
        clauses=clauses,
        dispositions=dispositions,
        semantic_expression=expr,
        domain=domain,
        premises=[
            Premise(
                "premise-elector-source",
                "The sentence is the text of Canada "
                "Elections Act s. 3 as carried in "
                "benchmark100.",
                "direct source evidence",
                justification="benchmark100 entry cea-s3 "
                              "carries the same text as the "
                              "lean-condition example."),
            Premise(
                "premise-elector-lean",
                "The Lean declaration in examples/"
                "lean-condition/Model.lean is the declared "
                "formalization of this sentence.",
                "explicitly declared interpretation",
                justification="The example carries the "
                              "declaration; the typed "
                              "translation path checks it "
                              "against the reference."),
        ],
        quantities=[Quantity("age", "18", "years",
                             span_id="span-elector-age")],
        units={"age": "years"},
        grounding_rules=["lean-condition/2"],
        provenance=links,
        review_status="declared",
        verification_scope="whole-provision")


# ---------------------------------------------------------------- ITA s.162

def ita_s162_bundle() -> InterpretationBundle:
    entry = _benchmark_entry("ita-s162")
    text = entry["text_en"]
    section = BundleSection(id="ita-s162", text=text,
                            uri=entry["url"], role="primary")
    spans = [
        _span(section, "span-ita-duty",
              "fails to file a return as required by "
              "subsection 150(3)", "direct source evidence"),
        _span(section, "span-ita-daily",
              "$10 for each day of default",
              "direct source evidence"),
        _span(section, "span-ita-cap", "$50",
              "direct source evidence"),
    ]
    clauses = [
        _clause(section, "clause-ita-duty",
                "Every person who fails to file a return as "
                "required by subsection 150(3)"),
        _clause(section, "clause-ita-daily",
                "is liable to a penalty of $10 for each day "
                "of default"),
        _clause(section, "clause-ita-cap",
                "but not exceeding $50."),
    ]
    dispositions = [
        ClauseDisposition(
            "clause-ita-duty", "unresolved",
            detail="The duty to file arises under "
                   "subsection 150(3); its text is not "
                   "carried in this bundle.",
            dependency_id="dep-ita-150-3"),
        ClauseDisposition("clause-ita-daily", "grounded",
                          span_ids=["span-ita-daily"]),
        ClauseDisposition("clause-ita-cap", "grounded",
                          span_ids=["span-ita-cap"]),
    ]
    expr = parse_model_text(entry["faithful_model"])
    domain = Domain(variables={
        "days_of_default": {"type": "int",
                            "values": [0, 1, 2, 5, 10]},
        "penalty": {"type": "int",
                    "values": [0, 1000, 2000, 5000, 10000]}})
    return InterpretationBundle(
        interpretation_id="ita-s162",
        source_document="Income Tax Act, s. 162(3)",
        source_version="text carried in benchmark100, entry "
                       "ita-s162",
        jurisdiction="Canada",
        effective_date="",
        sections=[section],
        evidence_spans=spans,
        clauses=clauses,
        dispositions=dispositions,
        semantic_expression=expr,
        domain=domain,
        premises=[
            Premise(
                "premise-ita-model",
                "The benchmark100 faithful model is the "
                "declared local model of the penalty "
                "formula.",
                "explicitly declared interpretation",
                justification="benchmark100 entry ita-s162 "
                              "declares the faithful model "
                              "for this provision."),
            Premise(
                "premise-ita-cents",
                "Dollar amounts are canonicalized to cents "
                "in the model: $10 is 1000 and $50 is 5000.",
                "explicitly declared interpretation",
                justification="semantica/sir.py states that "
                              "dollar constants are "
                              "canonicalized at parse time."),
        ],
        quantities=[
            Quantity("daily_penalty", "10", "dollars",
                     span_id="span-ita-daily"),
            Quantity("penalty_cap", "50", "dollars",
                     span_id="span-ita-cap"),
        ],
        units={"daily_penalty": "dollars",
               "penalty_cap": "dollars"},
        dependencies=[
            Dependency(
                "dep-ita-150-3", "ita-s162",
                "subsection 150(3)", "section", "plain",
                status="unresolved",
                note="The duty to file a return arises "
                     "under subsection 150(3). Its text is "
                     "not carried in this bundle."),
        ],
        provenance=_links(expr, "span-ita-daily",
                          premises=["premise-ita-model",
                                    "premise-ita-cents"]),
        review_status="declared",
        verification_scope="local-condition")


# ---------------------------------------------------------------- CC s.320.14

def cc_s320_14_bundle() -> InterpretationBundle:
    entry = _benchmark_entry("cc-s320.14")
    text = entry["text_en"]
    section = BundleSection(id="cc-s320.14", text=text,
                            uri=entry["url"], role="primary")
    spans = [
        _span(section, "span-cc-header",
              "subject to subsection (5)",
              "direct source evidence"),
        _span(section, "span-cc-window",
              "within two hours after ceasing to operate a "
              "conveyance", "direct source evidence"),
        _span(section, "span-cc-bac",
              "a blood alcohol concentration that is equal "
              "to or exceeds 80 mg of alcohol in 100 mL of "
              "blood", "direct source evidence"),
    ]
    clauses = [
        _clause(section, "clause-cc-header",
                "subject to subsection (5),"),
        _clause(section, "clause-cc-window",
                "has, within two hours after ceasing to "
                "operate a conveyance,"),
        _clause(section, "clause-cc-bac",
                "a blood alcohol concentration that is "
                "equal to or exceeds 80 mg of alcohol in "
                "100 mL of blood;"),
    ]
    dispositions = [
        ClauseDisposition(
            "clause-cc-header", "unresolved",
            detail="The exception in subsection (5) is not "
                   "carried in this repository, so the "
                   "header clause stays unresolved.",
            dependency_id="dep-cc-subsection-5"),
        ClauseDisposition("clause-cc-window", "grounded",
                          span_ids=["span-cc-window"]),
        ClauseDisposition("clause-cc-bac", "grounded",
                          span_ids=["span-cc-bac"]),
    ]
    expr = Expr.and_(
        Expr.compare("hours_after_ceasing", "<=", 2),
        Expr.compare("blood_alcohol_concentration", ">=", 80))
    domain = Domain(variables={
        "hours_after_ceasing": {"type": "int",
                                "values": [0, 1, 2, 3]},
        "blood_alcohol_concentration": {
            "type": "int",
            "values": [0, 50, 79, 80, 81, 120]}})
    return InterpretationBundle(
        interpretation_id="cc-s320.14",
        source_document="Criminal Code, s. 320.14(1)(b)",
        source_version="text carried in benchmark100, entry "
                       "cc-s320.14",
        jurisdiction="Canada",
        effective_date="",
        sections=[section],
        evidence_spans=spans,
        clauses=clauses,
        dispositions=dispositions,
        semantic_expression=expr,
        domain=domain,
        premises=[
            Premise(
                "premise-cc-source",
                "The paragraph text is the text carried in "
                "benchmark100 for s. 320.14(1)(b).",
                "direct source evidence",
                justification="benchmark100 entry "
                              "cc-s320.14 carries the text "
                              "and its source URL."),
            Premise(
                "premise-cc-model",
                "The benchmark100 faithful model is the "
                "declared local model of the two numeric "
                "conditions.",
                "explicitly declared interpretation",
                justification="benchmark100 entry "
                              "cc-s320.14 declares the "
                              "faithful model."),
            Premise(
                "premise-cc-subsection-5",
                "The text of subsection (5) is not carried "
                "in this repository, so the exception it "
                "states is not established here.",
                "unresolved question",
                justification="benchmark100 carries the "
                              "paragraph text only; the "
                              "existing integrity test uses "
                              "a declared paraphrase, marked "
                              "as a paraphrase."),
        ],
        quantities=[
            Quantity("hours_after_ceasing", "2", "hours",
                     span_id="span-cc-window"),
            Quantity("blood_alcohol_concentration", "80",
                     "mg_per_100ml", span_id="span-cc-bac"),
        ],
        units={"hours_after_ceasing": "hours",
               "blood_alcohol_concentration": "mg_per_100ml"},
        dependencies=[
            Dependency(
                "dep-cc-subsection-5", "cc-s320.14",
                "subsection (5)", "exception", "subject to",
                status="unresolved",
                note="The paragraph opens with a subject-to "
                     "header naming subsection (5). The "
                     "target text is not carried in this "
                     "repository."),
        ],
        provenance=_links(expr, "span-cc-window",
                          premises=["premise-cc-model"]),
        review_status="declared",
        verification_scope="whole-provision")


BUILDERS = {
    "rizzo-1998": rizzo_bundle,
    "bell-expressvu-2002": bell_bundle,
    "cea-s3-elector": elector_bundle,
    "ita-s162": ita_s162_bundle,
    "cc-s320.14": cc_s320_14_bundle,
}


def all_bundles() -> list:
    return [build() for build in BUILDERS.values()]


def write_fixture_files(directory=None) -> list:
    """Write the bundle JSON files under
    examples/interpretation-bundles/. Returns the paths."""
    directory = Path(directory) if directory else \
        ROOT / "examples" / "interpretation-bundles"
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for bundle in all_bundles():
        path = directory / f"{bundle.interpretation_id}.json"
        path.write_text(
            json.dumps(bundle.to_json(), indent=2,
                       ensure_ascii=False) + "\n",
            encoding="utf-8")
        paths.append(path)
    return paths
