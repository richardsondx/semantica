"""Every registered ID gets one executable test. Fixture depth remains visible."""
import json

import pytest

from benchmark_sclb import hypotheticals, run_sclb

cases = json.loads((run_sclb.HERE / 'manifest.json').read_text())['cases']
models = hypotheticals.load(cases)


@pytest.mark.parametrize('case', cases, ids=[c['id'] for c in cases])
def test_registered_case(case):
    if case['fixture']:
        fx = json.loads((run_sclb.HERE / case['fixture']).read_text())
        assert fx['id'] == case['id']
        result = run_sclb.evaluate_fixture(fx)
        assert result['stage1'] is True and result['stage4'] is True
        assert all(result[f'stage{i}'] in (True, None) for i in (2, 3))
    else:
        row = hypotheticals.evaluate(models[case['id']])
        assert 0 < row['disagreements'] < row['worlds']


@pytest.mark.parametrize('error', ['wrong_answer', 'same_reading', 'missing_fact', 'extra_fact'])
def test_reject_bad_scenario(error):
    case = dict(readings=['a ∧ b', 'a'], facts=dict(a=True, b=False), expected=[False, True])
    if error == 'wrong_answer':
        case['expected'].reverse()
    elif error == 'same_reading':
        case['readings'][1] = 'b ∧ a'
    elif error == 'missing_fact':
        del case['facts']['a']
    else:
        case['facts']['unused'] = True
    with pytest.raises(ValueError):
        hypotheticals.evaluate(case)
