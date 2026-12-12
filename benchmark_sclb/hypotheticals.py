"""Public synthetic comparisons, kept outside the historical fixture and blind tracks."""
import ast
from itertools import product
from pathlib import Path
import re

from semantica.kernel import check_ambiguity, check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain
from semantica.smt import check_equivalence_smt

DIRECTORY = Path(__file__).parent / 'scenarios'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(cases, directory=DIRECTORY):
    expected = {c['number']: c['id'] for c in cases if not c['fixture']}
    result = {}
    questions = set()
    for path in sorted(directory.glob('*.tsv')):
        for line in path.read_text(encoding='utf-8').splitlines():
            number, question, a, b, facts, x, y = line.split('\t')
            require(int(number) in expected, f'Unexpected scenario {number}')
            key = expected[int(number)]
            require(key not in result and question.strip() and question not in questions, key)
            questions.add(question)
            require({x, y} == {'0', '1'}, key)
            world = {}
            for pair in facts.split(','):
                name, bit = pair.strip().split('=')
                require(name not in world and bit in ('0','1') and
                        re.fullmatch('[a-z][a-z_0-9]*', name), (key, pair))
                world[name] = bit == '1'
            require(2 <= len(world) <= 5, key)
            result[key] = dict(question=question, readings=[a,b], facts=world,
                               expected=[x == '1', y == '1'])
    require(set(result) == set(expected.values()), 'Missing scenarios')
    return result


def _truth(node, facts):
    # Separate Boolean semantics, no evaluation of arbitrary Python code.
    if isinstance(node, ast.Name):
        return facts[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _truth(node.operand, facts)
    if isinstance(node, ast.BoolOp):
        values = [_truth(n, facts) for n in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    raise ValueError('Outside the Boolean scenario language')


def evaluate(case):
    facts = case['facts']
    names = sorted(facts)
    expressions = [parse_model_text(t) for t in case['readings']]
    trees = [ast.parse(t.replace('∧', ' and ').replace('∨', ' or ').replace('¬', ' not ').strip(),
                       mode='eval').body for t in case['readings']]
    require(set.union(*(e.variables() for e in expressions)) == set(names), case)
    domain = Domain({k: dict(type='bool', values=[False, True]) for k in names})
    different = []
    for bits in product((False, True), repeat=len(names)):
        world = dict(zip(names, bits))
        pair = [_truth(t, world) for t in trees]
        require(pair == [e.evaluate(world) for e in expressions], (case, world))
        if world == facts:
            require(pair == case['expected'], case)
        if pair[0] != pair[1]:
            different.append(world)
    require(facts in different and len(different) < 2**len(names), case)
    for check in (check_equivalence, check_equivalence_smt):
        verdict = check(*expressions, domain)
        require(verdict.state == 'REFUTED' and verdict.counterexample in different, (case, verdict))
    result = check_ambiguity(expressions, domain)
    require(result.state == 'AMBIGUOUS' and result.counterexample in different, (case, result))
    # Remove one premise from the declared domain. Neither reading may be
    # certified equivalent when a referenced fact has no declared values.
    incomplete = Domain({k:v for k,v in domain.variables.items() if k != names[0]})
    require(check_equivalence(*expressions, incomplete).state == 'UNSUPPORTED', case)
    changes = [k for k in names if dict(facts, **{k: not facts[k]}) not in different]
    return dict(**case, interventions=stages(case, expressions, domain), worlds=2**len(names), disagreements=len(different),
                single_changes_restoring_agreement=changes)


def report(cases, results):
    lines = ['## Case explorer', '',
             'Each entry links to a staged fixture or shows a hypothetical. '
             'A and B are alternatives supplied for testing, not the views of any named court. '
             'The last line identifies facts that restore agreement when flipped individually, '
             'leaving the remaining facts fixed. Combinations are exhaustive within the model '
             'and have no frequency interpretation.', '']
    for case in cases:
        key = case['id']
        lines.extend([f"### {key} · {case['name']} ({case['year']})", '',
                      f"{case['challenge']} · {case['split']}", ''])
        if case['fixture']:
            lines.extend([f"[Staged test inputs]({case['fixture']}) · {case['text_status']}", ''])
            continue
        row = results[key]
        lines.extend([f"**Hypothetical** · {row['question']}", ''])
        for letter, rule, answer in zip('AB', row['readings'], row['expected']):
            lines.append(f"- {letter} · `{rule}` → **{'Yes' if answer else 'No'}**")
        for value, label in [(True, 'Present'), (False, 'Absent')]:
            items = [k.replace('_', ' ') for k,v in row['facts'].items() if v == value]
            if items:
                lines.append(f"- {label} · {', '.join(items)}")
        flips = [k.replace('_', ' ') for k in row['single_changes_restoring_agreement']]
        lines.extend([f"- Different answers in {row['disagreements']} of {row['worlds']} combinations",
                      f"- Single changes restoring agreement · {', '.join(flips) or 'none'}", ''])
        steps = row['interventions']
        lines.extend([f"- Simulated exception · exclude the facts above → reading {steps['scheme']}",
                      f"- Fictional higher authority → {steps['higher']}. Remove it → {steps['removed']}.",
                      "- Both changes to the recorded evidence were detected.", ""])
    return lines[:-1]


def stages(case, expressions, domain):
    """Counterfactual interventions only. No inference about an actual holding."""
    from semantica.authority import AuthorityGraph, PrecedentNode, chain_for, replay_chain, resolve
    from semantica.canons import apply_canons
    from semantica.context import ContextSection, StatutoryContext

    topic = case['question']
    readings = dict(zip('AB', expressions))
    # A hypothetical sibling excludes the declared witness and only that world.
    # Its expected effect follows from the hand-written answers, not kernel output.
    facts = case['facts']
    exception = ' ∧ '.join(k if v else '¬ '+k for k,v in facts.items())
    expected = 'AB'[case['expected'].index(False)]
    opposite = 'B' if expected == 'A' else 'A'
    ctx = StatutoryContext(ContextSection('question', topic, '', 'primary'),
                           [ContextSection('limit', 'Exclude '+exception, '', 'scheme')],
                           scheme_scope=parse_model_text('¬ ('+exception+')'))
    data = ctx.to_json()
    pinned = StatutoryContext.from_json(data)
    require(not pinned.validation_problems(), topic)
    def select(canons):
        return apply_canons(pinned, readings, canons, domain)['selected']
    require(select([]) is None, topic)
    chosen = select(['Canon-Statutory-Scheme'])
    require(chosen == expected, topic)
    # Stipulate conflicting authorities and then remove the higher one.
    lower = PrecedentNode('low', 'fictional lower', 'TrialCourt', topic, expected, '2000-01-01')
    upper = PrecedentNode('high', 'fictional higher', 'SupremeCourt', topic, opposite, '2001-01-01')
    graph = AuthorityGraph([lower,upper])
    date = '2001-01-01'
    require(resolve(graph, topic, '2000-12-31')['selected'] is None, topic)
    chain = chain_for(graph, topic, date)
    removed = resolve(AuthorityGraph([lower]), topic, date)['selected']
    require(chain['selected'] == opposite and removed == expected, topic)
    require(not replay_chain(chain) and replay_chain(dict(chain, selected=expected)), topic)
    data['siblings'][0]['text'] += ' changed'
    require(StatutoryContext.from_json(data).validation_problems(), topic)
    return dict(excluded=exception, scheme=chosen, higher=chain['selected'], removed=removed,
                context_tamper_rejected=True, authority_tamper_rejected=True)
