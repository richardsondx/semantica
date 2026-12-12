"""Check the reporter itself, including outcomes that must block publication."""
import json
from xml.etree import ElementTree

import pytest

from assurance import run
from assurance.charts import render


def sample():
    rows = [json.loads(line) for line in (run.SNAPSHOT / 'candidates.jsonl').read_text().splitlines()]
    excerpts = json.loads((run.SNAPSHOT / 'provisions.json').read_text())
    return rows, excerpts


def test_evidence_matches_public_tables_and_charts():
    data = json.loads((run.SNAPSHOT / 'summary.json').read_text())
    rows, excerpts = sample()
    for key, value in run.summary(rows, excerpts).items():
        assert data[key] == value
    for path, svg in render(data, excerpts).items():
        assert path.read_bytes() == svg
        assert ElementTree.fromstring(svg).find('{http://www.w3.org/2000/svg}title') is not None
    assert data['scope'] == run.evidence.scope(excerpts)
    assert data['election'] == run.evidence.election()
    assert data['legal'] == run.evidence.legal()
    hashes = json.loads((run.BASE / 'social/hashes.json').read_text())
    for svg in render(data, excerpts):
        if svg.stem != 'baseline':
            for name in (f'results/{svg.name}', f'social/{svg.stem}.png'):
                assert run.digest((run.BASE / name).read_bytes()) == hashes[name]
    run.publish({p.name: p.read_bytes() for p in run.SNAPSHOT.glob('*.json*')}, False)


@pytest.mark.parametrize('change', ['always_accept', 'always_abstain', 'skip', 'duplicate',
                                    'bad_replay', 'solver', 'lost_coverage', 'false_accept'])
def test_report_rejects_corruption(change):
    rows, excerpts = sample()
    if change in ('always_accept', 'always_abstain'):
        for r in rows:
            r['verdict'] = 'VERIFIED' if change == 'always_accept' else 'UNSUPPORTED'
    elif change == 'skip':
        rows.pop()
    elif change == 'duplicate':
        rows[1] = rows[0]
    elif change == 'bad_replay':
        rows[0]['replay'] = False
    elif change == 'solver':
        rows[0]['smt'] = 'INCONSISTENT'
    elif change == 'lost_coverage':
        for row in excerpts:
            row['strict_outcomes'] = ['UNSUPPORTED'] * len(row['strict_outcomes'])
    else:
        next(x for x in excerpts if x['strict_outcomes'] and not x['strict'])['strict_outcomes'][1] = 'VERIFIED'
    with pytest.raises(ValueError):
        run.summary(rows, excerpts)
