"""Build benchmark_sclb/manifest.json and HOLDOUT_LOCK.json.

The case list is the curated SCLB-100 candidate list (100
Supreme Court of Canada judgments across 10 categories of
semantic reasoning). Split assignment and expected regimes
are pre-registered here, before any case is populated:
expectations are inputs to the benchmark, never outputs.

The list was not individually audited case by case when it
was curated. Every entry therefore carries
text_status "awaiting_historical_text_audit" until its
fixture is populated from a verified text; the two
regression controls carry audited fixtures already (the
Rizzo and Bell ExpressVu examples).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (number, name, year, category, challenge)
CASES = [
    (1, "Rizzo & Rizzo Shoes Ltd. (Re)", 1998, 1, "Direct vs. indirect causation"),
    (2, "Bell ExpressVu Limited Partnership v. Rex", 2002, 1, "Genuine statutory ambiguity"),
    (3, "R. v. McIntosh", 1995, 1, "Implicit statutory conditions"),
    (4, "R. v. Daoust", 2004, 1, "Bilingual shared meaning"),
    (5, "R. v. Ulybel Enterprises Ltd.", 2001, 1, "Scope of statutory forfeiture powers"),
    (6, "R. v. L.T.H.", 2008, 1, "Mandatory procedural requirements"),
    (7, "R. v. Breault", 2023, 1, "Temporal meaning of immediacy"),
    (8, "R. v. Basque", 2023, 1, "Statutory minimums and common-law discretion"),
    (9, "R. v. Alex", 2017, 1, "Implicit prerequisites for statutory presumptions"),
    (10, "R. v. Wolfe", 2024, 1, "Scope of statutory driving prohibitions"),
    (11, "R. v. Khill", 2021, 2, "A person's role in an incident"),
    (12, "R. v. J.A.", 2011, 2, "Temporal scope of consent"),
    (13, "R. v. Ewanchuk", 1999, 2, "Express versus implied consent"),
    (14, "R. v. Hutchinson", 2014, 2, "Consent and fraud"),
    (15, "R. v. Kirkpatrick", 2022, 2, "Conditions attached to consent"),
    (16, "R. v. Nette", 2001, 2, "Legal causation"),
    (17, "R. v. Maybin", 2012, 2, "Intervening causes"),
    (18, "R. v. Théroux", 1993, 2, "Mental elements of fraud"),
    (19, "R. v. Zora", 2020, 2, "Knowledge and subjective fault"),
    (20, "R. v. D.L.W.", 2016, 2, "Historical versus expanded statutory definitions"),
    (21, "Piekut v. Canada", 2025, 3, "Identifying the relevant cessation date"),
    (22, "Pioneer Corp. v. Godfrey", 2019, 3, "Limitation periods and discoverability"),
    (23, "Grant Thornton LLP v. New Brunswick", 2021, 3, "Meaning of discovery of a claim"),
    (24, "Peixeiro v. Haberman", 1997, 3, "Discoverability of actionable injuries"),
    (25, "Ryan v. Moore", 2005, 3, "Fixed statutory deadlines"),
    (26, "Novak v. Bond", 1999, 3, "Postponement of limitation periods"),
    (27, "R. v. K.R.J.", 2016, 3, "Retrospective application of punishment"),
    (28, "R. v. Dineley", 2012, 3, "Procedural versus substantive amendments"),
    (29, "R. v. Poulin", 2019, 3, "Temporal scope of lesser punishment"),
    (30, "R. v. Chouhan", 2021, 3, "Transitional application of procedural amendments"),
    (31, "Canada Trustco Mortgage Co. v. Canada", 2005, 4, "Misuse and abuse of tax provisions"),
    (32, "Copthorne Holdings Ltd. v. Canada", 2011, 4, "Meaning of a series of transactions"),
    (33, "Deans Knight Income Corp. v. Canada", 2023, 4, "Formal control versus functional control"),
    (34, "Canada v. Alta Energy Luxembourg", 2021, 4, "Treaty language versus underlying purpose"),
    (35, "Shell Canada Ltd. v. Canada", 1999, 4, "Legal form versus economic substance"),
    (36, "Stubart Investments Ltd. v. The Queen", 1984, 4, "Business purpose and statutory interpretation"),
    (37, "Singleton v. Canada", 2001, 4, "Direct versus indirect use of borrowed money"),
    (38, "Ludco Enterprises Ltd. v. Canada", 2001, 4, "Purpose of earning income"),
    (39, "Stewart v. Canada", 2002, 4, "Meaning of a source of income"),
    (40, "Fundy Settlement v. Canada", 2012, 4, "Residence of a trust"),
    (41, "R. v. Oakes", 1986, 5, "Reasonable limits and proportionality"),
    (42, "R. v. Big M Drug Mart Ltd.", 1985, 5, "Legislative purpose and religious freedom"),
    (43, "R. v. Morgentaler", 1988, 5, "Security of the person"),
    (44, "Carter v. Canada (Attorney General)", 2015, 5, "Scope of life, liberty and security"),
    (45, "Canada (Attorney General) v. Bedford", 2013, 5, "Arbitrariness, overbreadth and disproportionality"),
    (46, "R. v. Jordan", 2016, 5, "Reasonable time and presumptive ceilings"),
    (47, "R. v. Cody", 2017, 5, "Exceptional circumstances and attributable delay"),
    (48, "R. v. Grant", 2009, 5, "Meaning of psychological detention"),
    (49, "R. v. Spencer", 2014, 5, "Reasonable expectation of privacy"),
    (50, "R. v. Bykovets", 2024, 5, "Scope of informational privacy"),
    (51, "McCormick v. Fasken Martineau DuMoulin LLP", 2014, 6, "Meaning of employment"),
    (52, "British Columbia Human Rights Tribunal v. Schrenk", 2017, 6, "Scope of discrimination in employment"),
    (53, "Fraser v. Canada (Attorney General)", 2020, 6, "Adverse-impact discrimination"),
    (54, "Ontario Human Rights Commission v. Simpsons-Sears Ltd.", 1985, 6, "Discriminatory effects versus intent"),
    (55, "British Columbia (Public Service Employee Relations Commission) v. BCGSEU (Meiorin)", 1999, 6, "Bona fide occupational requirements"),
    (56, "Central Okanagan School District No. 23 v. Renaud", 1992, 6, "Scope of accommodation obligations"),
    (57, "Hydro-Québec v. Syndicat des employé-e-s de techniques professionnelles et de bureau", 2008, 6, "Meaning and limits of undue hardship"),
    (58, "Matthews v. Ocean Nutrition Canada Ltd.", 2020, 6, "Compensation during reasonable notice"),
    (59, "Machtinger v. HOJ Industries Ltd.", 1992, 6, "Interaction of statutory minimums and contractual terms"),
    (60, "Quebec (Commission des droits de la personne et des droits de la jeunesse) v. Bombardier Inc.", 2015, 6, "Causal connection in discrimination"),
    (61, "Canada (Minister of Citizenship and Immigration) v. Vavilov", 2019, 7, "Reasonableness and statutory constraints"),
    (62, "Dunsmuir v. New Brunswick", 2008, 7, "Categories of judicial review"),
    (63, "Baker v. Canada (Minister of Citizenship and Immigration)", 1999, 7, "Scope of procedural fairness"),
    (64, "Doré v. Barreau du Québec", 2012, 7, "Administrative discretion and Charter protections"),
    (65, "Loyola High School v. Quebec (Attorney General)", 2015, 7, "Proportionality of administrative decisions"),
    (66, "Canada (Citizenship and Immigration) v. Mason", 2023, 7, "Scope of security-related inadmissibility"),
    (67, "Canada (Citizenship and Immigration) v. Khosa", 2009, 7, "Statutory grounds and standards of review"),
    (68, "Canada (Canadian Human Rights Commission) v. Canada (Attorney General)", 2011, 7, "Scope of compensation powers"),
    (69, "Canadian Union of Public Employees, Local 963 v. New Brunswick Liquor Corp.", 1979, 7, "Ambiguous statutory restrictions"),
    (70, "Paul v. British Columbia (Forest Appeals Commission)", 2003, 7, "Tribunal jurisdiction over legal questions"),
    (71, "Chieu v. Canada (Minister of Citizenship and Immigration)", 2002, 8, "Scope of relevant circumstances in immigration appeals"),
    (72, "Medovarski v. Canada (Minister of Citizenship and Immigration)", 2005, 8, "Transitional provisions and appeal rights"),
    (73, "Canada (Minister of Citizenship and Immigration) v. Hilewitz", 2005, 8, "Excessive demand on social services"),
    (74, "Ezokola v. Canada (Citizenship and Immigration)", 2013, 8, "Meaning of complicity"),
    (75, "Febles v. Canada (Citizenship and Immigration)", 2014, 8, "Scope of refugee exclusion clauses"),
    (76, "Kanthasamy v. Canada (Citizenship and Immigration)", 2015, 8, "Humanitarian and compassionate considerations"),
    (77, "B010 v. Canada (Citizenship and Immigration)", 2015, 8, "Scope of human smuggling"),
    (78, "Appulonappa v. Canada (Citizenship and Immigration)", 2015, 8, "Humanitarian assistance and statutory prohibitions"),
    (79, "Agraira v. Canada (Citizenship and Immigration)", 2013, 8, "Meaning of national interest"),
    (80, "Canada (Attorney General) v. Ward", 1993, 8, "Meaning of persecution and particular social group"),
    (81, "CCH Canadian Ltd. v. Law Society of Upper Canada", 2004, 9, "Meaning of fair dealing"),
    (82, "Théberge v. Galerie d'Art du Petit Champlain inc.", 2002, 9, "Meaning of reproduction"),
    (83, "Entertainment Software Association v. Society of Composers, Authors and Music Publishers of Canada", 2012, 9, "Downloads versus telecommunications"),
    (84, "Rogers Communications Inc. v. Society of Composers, Authors and Music Publishers of Canada", 2012, 9, "Meaning of communication to the public"),
    (85, "Society of Composers, Authors and Music Publishers of Canada v. Entertainment Software Association", 2022, 9, "Making available versus communicating"),
    (86, "York University v. Canadian Copyright Licensing Agency (Access Copyright)", 2021, 9, "Mandatory versus voluntary tariffs"),
    (87, "Canadian Broadcasting Corp. v. SODRAC 2003 Inc.", 2015, 9, "Technological neutrality and incidental copies"),
    (88, "Harvard College v. Canada (Commissioner of Patents)", 2002, 9, "Meaning of manufacture and composition of matter"),
    (89, "Monsanto Canada Inc. v. Schmeiser", 2004, 9, "Meaning of patent use"),
    (90, "AstraZeneca Canada Inc. v. Apotex Inc.", 2017, 9, "Meaning of patent utility"),
    (91, "Sattva Capital Corp. v. Creston Moly Corp.", 2014, 10, "Contractual text versus surrounding circumstances"),
    (92, "Ledcor Construction Ltd. v. Northbridge Indemnity Insurance Co.", 2016, 10, "Scope of insurance exclusions"),
    (93, "Tercon Contractors Ltd. v. British Columbia (Transportation)", 2010, 10, "Applicability of exclusion clauses"),
    (94, "Bhasin v. Hrynew", 2014, 10, "Implicit contractual duties"),
    (95, "C.M. Callow Inc. v. Zollinger", 2020, 10, "Dishonesty and misleading conduct"),
    (96, "Wastech Services Ltd. v. Greater Vancouver Sewerage and Drainage District", 2021, 10, "Scope of contractual discretion"),
    (97, "Uber Technologies Inc. v. Heller", 2020, 10, "Meaning of unconscionability"),
    (98, "Clements v. Clements", 2012, 10, "But-for causation and material contribution"),
    (99, "Resurfice Corp. v. Hanke", 2007, 10, "Exceptional causation rules"),
    (100, "Deloitte & Touche v. Livent Inc. (Receiver of)", 2017, 10, "Scope and purpose of a duty of care"),
]

CITATIONS = {
    1: "[1998] 1 S.C.R. 27",
    2: "2002 SCC 42",
    21: "2025 SCC 13",
    32: "2011 SCC 63",
    44: "2015 SCC 5",
    61: "2019 SCC 65",
    66: "2023 SCC 21",
    91: "2014 SCC 53",
    97: "2020 SCC 16",
}

CONTROL = {1, 2}
POPULATED = CONTROL | {3, 4, 11, 28, 41, 44, 49, 57, 61, 76,
                       91, 97, 32}
# Cases whose fixture texts were audited against Justice
# Laws / CanLII through a browser session (Dec 12, 2026 on).
AUDITED = CONTROL | {32}
DEV = {3, 4, 8, 11, 21, 28, 32, 41, 44, 49, 57, 61, 75, 76,
       83, 91, 97, 98}
VAL = {5, 6, 9, 12, 19, 22, 23, 29, 30, 33, 42, 43, 47, 52,
       66, 72, 77, 82, 92, 99}
# Pre-registered expected regimes. EXPECT_REFUSE marks cases
# whose operative question turns on an open-textured standard
# the system must refuse, whatever context is later supplied.
REFUSE = {11, 13, 14, 16, 17, 31, 34, 36, 38, 41, 42, 45, 47,
          48, 49, 50, 51, 53, 54, 55, 56, 57, 60, 61, 62, 63,
          64, 65, 67, 73, 76, 79, 80, 81, 87, 90, 94, 95, 96,
          97, 100}


def split_of(n: int) -> str:
    if n in CONTROL:
        return "control"
    if n in DEV:
        return "dev"
    if n in VAL:
        return "val"
    return "holdout"


def main() -> None:
    entries = []
    for n, name, year, cat, challenge in CASES:
        entries.append({
            "id": f"sclb-{n:03d}",
            "number": n,
            "name": name,
            "year": year,
            "citation": CITATIONS.get(n),
            "category": cat,
            "challenge": challenge,
            "split": split_of(n),
            "expected_regime": ("EXPECT_REFUSE" if n in REFUSE
                                else "RESOLVABLE"),
            "text_status": ("audited" if n in AUDITED
                            else "awaiting_historical_text_audit"),
            "fixture": (f"cases/sclb-{n:03d}.json"
                        if n in POPULATED else None),
        })
    manifest = {
        "benchmark": "SCLB-100",
        "version": 1,
        "note": ("Splits and expected regimes are "
                 "pre-registered. Holdout entries are frozen "
                 "by HOLDOUT_LOCK.json; CI fails if a frozen "
                 "entry changes. Entries whose text_status is "
                 "awaiting_historical_text_audit have no "
                 "audited fixture yet and are not evaluated."),
        "cases": entries,
    }
    (HERE / "manifest.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lock = {}
    for e in entries:
        if e["split"] == "holdout":
            canon = json.dumps(e, sort_keys=True,
                               ensure_ascii=False)
            lock[e["id"]] = hashlib.sha256(
                canon.encode("utf-8")).hexdigest()
    (HERE / "HOLDOUT_LOCK.json").write_text(
        json.dumps({"algorithm": "sha256 of the canonical JSON "
                                 "of each holdout manifest entry",
                    "entries": lock}, indent=1) + "\n",
        encoding="utf-8")
    from collections import Counter
    print("splits:", Counter(e["split"] for e in entries))
    print("regimes:", Counter(e["expected_regime"] for e in entries))
    print("holdout locked:", len(lock))


if __name__ == "__main__":
    main()
