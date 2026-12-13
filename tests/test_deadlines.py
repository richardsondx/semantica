from dataclasses import replace
from datetime import date
from semantica.deadlines import PeriodDecision, check_period, extract_time_clauses
from semantica.kernel import sha256_text

import json
from pathlib import Path

import pytest

from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional

SAMPLE = json.loads((Path(__file__).parents[1]/'transfer100/sample.json').read_text())


@pytest.mark.parametrize('index', [6, 43, 99])
def test_shorter_period_cannot_self_certify(index):
    text = SAMPLE[index]['text']
    ref = interpret_source_compositional(text)
    cert = build_certificate(text, ref, ref.expr, str(ref.expr))
    assert cert['result']['state'] == 'INSUFFICIENT'
    assert verify_certificate(cert, text)[0]


DAY = date(2026, 1, 1)
END = date(2027, 1, 1)


def order(text, authority='Court', days=45):
    return PeriodDecision(sha256_text(text), authority, 'Hypothetical decision', DAY, END, days)


@pytest.mark.parametrize('index,authority,limit,old,witness', [
    (97, 'Court', 45, 30, 31), (39, 'Federal Court', 60, 30, 31),
    (6, 'court or tribunal', 7, 14, 7)])
def test_declared_adjustment_changes_boundary(index, authority, limit, old, witness):
    text = SAMPLE[index]['text']
    decision = order(text, authority, limit)
    assert check_period(text, DAY, [], old).state == 'INSUFFICIENT'
    assert check_period(text, DAY, [decision], limit).state == 'VERIFIED'
    wrong = check_period(text, DAY, [decision], old)
    assert wrong.state == 'REFUTED'
    actual = wrong.counterexample['days']
    assert witness <= actual <= limit if limit > old else limit <= actual < old


def test_wrong_version_date_or_conflicting_decisions():
    text = SAMPLE[97]['text']
    d = order(text)
    for choices in ([d,d], [replace(d, authority='Minister')], [replace(d, evidence='')],
                    [replace(d, days=29)], [replace(d, effective=END)], [replace(d, expires=DAY)],
                    [order(text+' amended')]):
        assert check_period(text, DAY, choices, 45).state == 'INSUFFICIENT'


def test_local_span_sitting_days_and_negation():
    text = 'Lay it on any of the first 12 days on which that House is sitting after receipt.'
    clause, = extract_time_clauses(text)
    assert text[slice(*clause.span)] == text[7:-1]
    assert clause.quantity == 'sitting_day_index' and clause.dependencies
    assert not list(extract_time_clauses('Do not file within 5 days after service.'))
    assert check_period(text, DAY, [order(text)], 45).state != 'VERIFIED'


def test_unrelated_extension_and_multiple_clocks():
    text = 'File within 10 days after receipt. Pay a fee or within a longer period that the Court allows.'
    for source in [text, text+' Appeal within 5 days after notice.']:
        assert check_period(source, DAY, [order(source)], 45).state != 'VERIFIED'


def test_extension_prevents_local_certificate():
    text = 'File within 10 days after receipt, or within a longer period that the Court allows.'
    ref = interpret_source_compositional(text)
    cert = build_certificate(text, ref, ref.expr, str(ref.expr))
    assert cert['result']['state'] == 'INSUFFICIENT'
    assert verify_certificate(cert, text)[0]


def test_sclb_025_extension_changes_the_answer():
    # Numerical instantiation of the public hypothetical, not a historical deadline.
    from benchmark_sclb import hypotheticals, run_sclb
    from semantica.parser import parse_model_text
    cases = json.loads((run_sclb.HERE / 'manifest.json').read_text())['cases']
    scenario = hypotheticals.load(cases)['sclb-025']
    text = 'File within 30 days after service, or within a longer period that the Court allows.'
    extended = order(text)
    result = check_period(text, DAY, [extended], 30)
    assert result.state == 'REFUTED'
    days = result.counterexample['days']
    facts = dict(fixed_deadline_passed=days > 30, extension_granted=days <= extended.days)
    assert facts == scenario['facts']
    assert [parse_model_text(s).evaluate(facts) for s in scenario['readings']] == [True, False]
    assert check_period(text, DAY, [replace(extended, days=30)], 30).state == 'VERIFIED'
