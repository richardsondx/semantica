"""Rerun the public fixtures. No inference about unseen judgments."""
import json
from collections import Counter
from pathlib import Path

from benchmark_sclb import hypotheticals
from benchmark_sclb.run_sclb import evaluate_fixture
from .checks import require

HERE = Path(__file__).resolve().parents[1] / 'benchmark_sclb'


def legal():
    cases = json.loads((HERE / 'manifest.json').read_text())['cases']
    registry = {c['id']: c for c in cases}
    fixtures = {p.stem: p for p in (HERE / 'cases').glob('*.json')}
    require(len(registry) == len(cases) == 100, 'SCLB registry')
    require(set(fixtures) == {k for k, c in registry.items() if c['fixture']}, 'fixture drift')
    results = {}
    for key, path in sorted(fixtures.items()):
        fx = json.loads(path.read_text())
        require(fx['id'] == key and registry[key]['fixture'] == f'cases/{path.name}', key)
        result = evaluate_fixture(fx)
        require(result['stage1'] is True and result['stage4'] is True and all(result[f'stage{i}'] in (True, None)
                                                 for i in range(1, 5)), (key, result))
        results[key] = result
    stages = [sum(r[f'stage{i}'] is True for r in results.values()) for i in range(1, 5)]
    scenarios = {k: hypotheticals.evaluate(v) for k,v in hypotheticals.load(cases).items()}
    require(set(scenarios).isdisjoint(results) and set(scenarios) | set(results) == set(registry),
            'Incomplete or overlapping tracks')
    return dict(scenarios=scenarios, worlds=sum(r['worlds'] for r in scenarios.values()),
                total=len(registry), completed=len(results), stages=stages,
                refusals=sum(registry[k]['expected_regime'] == 'EXPECT_REFUSE' for k in results),
                split=dict(Counter(registry[k]['split'] for k in results)),
                planned=dict(Counter(c['split'] for c in cases)), results=results)


def scope(rows):
    fixed = [r for r in rows if r['slice'] == 'deterministic']
    passed = [r for r in fixed if r['local'] == 'grounded']
    return dict(fixed=len(fixed), passed=len(passed), flagged=sum(r['scope_marker'] for r in passed),
                nonnumeric=sum(r['compositional'] == 'no_comparison' for r in passed),
                groups=dict(Counter(r['slice'] for r in rows)))


def ledger(rows):
    lines = ['# What remains to check in the 139 excerpts', '',
             'Each row is one public development excerpt. The first column links to the '
             'source listed in the corpus. A local pass compares the supplied model and '
             'its edits with the extracted expression. It cannot settle an external dependency. '
             'A missing scope flag is not a completeness guarantee.', '',
             '## How to improve coverage', '',
             '1. Recover complete source text and supply missing reference models. '
             'Resolve calendar durations and quantities without approximating dates.',
             '2. Compare failed readings with the text. Test negation, eligibility, alternatives, '
             'exceptions and cross-references on fresh examples before extending any rule.',
             '3. Link priority provisions to their dated targets. Check both a case where the '
             'exception applies and a case where it does not.',
             '4. Separate mechanical clauses from disputed judgments. For a phrase such as '
             '“reasonable”, record the premise, test rival readings or leave judgment open. '
             'Do not invent a numeric cutoff.', '',
             '| Excerpt | Corpus classification | Local check | Priority marker | Next check |',
             '|---|---|---|---|---|']
    for r in rows:
        state = r['local']
        if r['slice'] != 'deterministic':
            action = 'Separate testable conditions from judgment' if r['slice'] == 'mixed' else 'Obtain external rule or record judgment'
        elif not r['model']:
            action = 'Recover missing text or model'
        elif state == 'grounded':
            action = 'Resolve the referenced provision' if r['scope_marker'] else 'Test on new wording'
        elif state == 'refused':
            action = 'Check unsupported clause structure'
        elif r['missing_quantity']:
            action = 'Check quantities and units'
        else:
            action = 'Review disagreement and missing conditions'
        label = {'grounded': 'Local pass', 'not-verified': 'Mismatch',
                 'grounded-no-model': 'No model', 'refused': 'Declined'}.get(state, state)
        group = {'mixed': 'Mixed', 'deterministic': 'Rule-based', 'open_or_delegated': 'Judgment or delegation'}[r['slice']]
        lines.append(f'| [{r["id"]}]({r["url"]}) | {group} | {label} | '
                     f'{"Yes" if r["scope_marker"] else "—"} | {action} |')
    return ('\n'.join(lines)+'\n').encode()


def election():
    from .checks import ROOT, interpret_source, parse
    corpus = json.loads((ROOT / 'benchmark100/provisions100.json').read_text())
    item = next(p for p in corpus['provisions'] if p['id'] == 'cea-s3')
    source = interpret_source(item['text_en']).expr
    correct = parse(item['faithful_model'])
    rival = parse(item['mutations'][0])
    grid = []
    for age in range(16, 21):
        world = dict(age=age, citizen=True, on_polling_day=True)
        pair = [source.evaluate(world), rival.evaluate(world)]
        require(pair == [age >= 18, age > 18] and correct.evaluate(world) == pair[0], world)
        grid.append(pair)
    return grid
