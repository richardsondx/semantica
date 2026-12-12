"""Declarative rule packs: schema and live semantics.

Every JSON pack under rules/ must validate against the schema in
semantica/rulepacks.py and must run clean: positives ground to
their declared models, negative traps return UNSUPPORTED, and
every mutation is REFUTED by the kernel. A pack is data, but it
declares what the system must accept and refuse, so it is tested
like code.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.rulepacks import load_packs, run_pack, validate_pack  # noqa: E402

PACKS = load_packs()


def test_packs_exist_for_the_brief_constructs():
    ids = {p["rule_id"] for p in PACKS}
    assert ids == {
        "en-age-threshold", "en-calendar-date-threshold",
        "en-durations-and-counts", "en-money-and-percent-thresholds",
        "en-deontic-force", "en-exception-wrappers",
        "fr-age-threshold",
    }


def test_every_pack_validates():
    for pack in PACKS:
        assert validate_pack(pack) == [], pack["rule_id"]


def test_every_pack_runs_clean():
    for pack in PACKS:
        assert run_pack(pack) == [], pack["rule_id"]


def test_cit_s5_five_year_window_is_carried_not_dropped():
    # Step 1 regression, stated at pack level: the day count in
    # Citizenship Act s.5 grounds only with the five-year window
    # carried as a named condition, and the interpretation's notes
    # quote the window's words.
    from semantica.compositional import interpret_source_compositional
    source = ("been physically present in Canada for at least "
              "1,095 days during the five years immediately before "
              "the date of his or her application")
    interp = interpret_source_compositional(source)
    assert "five years" in " ".join(interp.notes)
    assert "days ≥ 1095" in str(interp.expr)
