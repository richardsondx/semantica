"""Fail closed on mechanical disagreement. Keep error paths out of published counts."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from semantica.certificate import build_certificate, verify_certificate, certificate_id
from semantica.compositional import interpret_source_compositional
from semantica.grounding import interpret_source, UnsupportedSource
from semantica.kernel import check_equivalence, check_ambiguity
from semantica.parser import parse_model_text as parse
from semantica.priority import unresolved_scope
from semantica.sir import Expr
from semantica.smt import check_equivalence_smt
from tools.lean_bridge import verify_lean_result
from .oracle import cases, worlds

ROOT = Path(__file__).resolve().parents[1]


def require(condition, evidence):
    if not condition:
        raise ValueError(evidence)


def native():
    project = ROOT / 'lean/export'
    toolchain = (project / 'lean-toolchain').read_text().strip()
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, ELAN_TOOLCHAIN=toolchain)
        subprocess.run(['lake', 'build', 'semantica_export'], cwd=project,
                       check=True, env=env, stdout=subprocess.DEVNULL, timeout=480)
        env['LEAN_PATH'] = folder
        shutil.copy(ROOT / 'assurance/Oracle.lean', folder)

        def run(*cmd):
            return subprocess.check_output(cmd, env=env, cwd=folder, timeout=180, text=True)

        run('lean', '-o', 'Oracle.olean', 'Oracle.lean')
        grid = run('lean', '--run', 'Oracle.lean').splitlines()
        require(len(grid) == 4096 and all(re.fullmatch('[0-9a-f]{64}', row) for row in grid),
                'bad Lean grid')
        rows = {}
        for bit, name in enumerate(['diff', 'nested', 'shifted', 'signed']):
            payload = json.loads(run(project / '.lake/build/bin/semantica_export',
                                     '--module', 'Oracle', name))
            require(payload['status'] == 'ok', payload)
            expr = Expr.from_json(payload['sir'])
            offset = 32 if name == 'signed' else 0
            tally = Counter()
            for x, y, k in product(range(64), repeat=3):
                world = dict(x=x-offset, y=y-offset, k=k-offset)
                expected = bool(int(grid[64*x+y][k], 16) & (1 << bit))
                actual = expr.evaluate(world)
                require(expected == actual, (name, world, expected, actual))
                tally[str(actual)] += 1
            require(len(tally) == 2, name)
            rows[name] = dict(counts=dict(tally), expression=str(expr))
        return dict(toolchain=toolchain, grid_sha256=sha256(''.join(grid).encode()).hexdigest(),
                    predicates=rows, comparisons=sum(sum(r['counts'].values()) for r in rows.values()))


def controlled():
    for family, n, quantity, flags, source, models in cases():
        ref = interpret_source(source)
        domain = list(worlds(quantity, flags))
        def keys(values):
            return {tuple(sorted(w.items())) for w in values}
        require(ref.domain.size() == len(domain) and
                keys(ref.domain.worlds()) == keys(domain), source)
        truth = models[0][1]
        require(ref.modality == ('obligation' if family == 'hours' else None), source)
        require(all(ref.expr.evaluate(w) == truth(**w) for w in domain), source)
        reference = Expr.modal(ref.modality, ref.expr) if ref.modality else ref.expr
        for idx, (text, rule) in enumerate(models):
            key = f'{family}-{n}-{idx}'
            candidate = parse(text)
            different = [w for w in domain if rule(**w) != truth(**w)]
            require(bool(different) == (idx >= 2), key)
            require(all(candidate.evaluate(w) == rule(**w) for w in domain), key)
            target = 'REFUTED' if different else 'VERIFIED'
            cert = build_certificate(source, ref, candidate, text)
            smt = check_equivalence_smt(reference, candidate, ref.domain)
            result = cert['result']
            require(smt.state == result['state'] == target, (key, result, smt))
            if different:
                for w in (result['counterexample'], smt.counterexample):
                    require(w in different, (key, w))
            ok, errors = verify_certificate(cert, source)
            require(ok, (key, errors))
            yield dict(id=key, family=family, source=source, candidate=text,
                       expected=target, verdict=result['state'], smt=smt.state,
                       witness=result['counterexample'], replay=ok,
                       baseline_accepts=set(re.findall(r'\d+', source)) == set(re.findall(r'\d+', text)))


def statutory():
    from benchmark100.run_climb import evaluate
    data = json.loads((ROOT / 'benchmark100/provisions100.json').read_text())['provisions']
    require(len(set(p['id'] for p in data)) == len(data) == 139, 'corpus drift')
    for p in data:
        source = p['text_en']
        try:
            ref = interpret_source(source)
        except UnsupportedSource:
            ref = None
        try:
            comp = interpret_source_compositional(source)
            if any(node.kind == 'compare' for node in comp.expr.walk()):
                category = 'partial' if any('Opaque clause' in s for s in comp.notes) else 'comparison'
            else:
                category = 'no_comparison'
        except UnsupportedSource:
            category = 'refused'
        outcomes = []
        if p.get('faithful_model') and p.get('mutations'):
            for i, model in enumerate([p['faithful_model'], *p['mutations']]):
                state = 'UNSUPPORTED'
                if ref:
                    cert = build_certificate(source, ref, parse(model), model)
                    require(verify_certificate(cert, source)[0], p['id'])
                    state = cert['result']['state']
                    require(state == ('VERIFIED' if i == 0 else 'REFUTED'), (p['id'], model, state))
                outcomes.append(state)
        local = evaluate(p)
        yield dict(id=p['id'], slice=p['slice'], url=p['url'], local=local['status'],
                   model=bool(p.get('faithful_model')),
                   missing_quantity=local.get('reason', '').startswith('numeric variable'),
                   strict=ref is not None, compositional=category,
                   scope_marker=unresolved_scope(source), strict_outcomes=outcomes)


def proof_replays():
    folder = ROOT / 'examples/lean-condition'
    source = (folder / 'source.txt').read_text()
    results = {}
    for label, state in [('Model', 'VERIFIED'), ('Fault', 'REFUTED')]:
        record = json.loads((folder / (label + '.json')).read_text())
        require(record['verdict'] == state and
                verify_lean_result(record, source, folder / (label + '.lean'), 'elector'), label)
        results[label] = dict(verdict=state, witness=record['counterexample'])
    return results


def certificate_attacks():
    outcomes = Counter()
    for n in range(16, 56):
        source = f'A person is {n} years of age or older.'
        text = f'age > {n}'
        cert = build_certificate(source, interpret_source(source), parse(text), text)
        require(verify_certificate(cert, source)[0] and
                cert['result']['counterexample'] == {'age': n}, source)
        for name, group, key, replacement in [
                ('source', 'source', 'text', source.replace(str(n), str(n+1))),
                ('verdict', 'result', 'state', 'VERIFIED'),
                ('witness', 'result', 'counterexample', {'age': n-1}),
                ('assumptions', None, 'assumptions', [parse(f'age > {n}').to_json()]),
                ('candidate', None, 'candidate_source', f'age >= {n}'),
                ('reference', None, 'reference', parse(text).to_json()),
                ('domain', 'domain', 'variables', {'age': {'type': 'int', 'values': [n]}}),
                ('spans', None, 'evidence_spans', [])]:
            bad = deepcopy(cert)
            (bad[group] if group else bad)[key] = replacement
            bad['certificate_id'] = certificate_id(bad)
            ok, problems = verify_certificate(bad, source)
            require(not ok and problems and not any('malformed certificate' in p for p in problems),
                    (name, n, problems))
            outcomes[name] += 1
    return dict(outcomes)


def sensitivities():
    from semantica.authority import AuthorityGraph, resolve
    from semantica.rizzo import rizzo_graph, rizzo_context, PROVISION, READINGS
    from semantica.agency import RIZZO_WORLD

    ref = interpret_source('A person is 18 years of age or older.')
    alt = parse('age > 18')
    base = check_ambiguity([ref.expr, alt], ref.domain)
    require(base.state == 'AMBIGUOUS' and base.counterexample == {'age': 18}, base)
    changes = {}
    for assumption, expected in [(None, 'REFUTED'), ('age != 18', 'VERIFIED'),
                                 ('age >= 1', 'REFUTED'), ('age < 0', 'INCONSISTENT')]:
        result = check_equivalence(ref.expr, alt, ref.domain, [parse(assumption)] if assumption else [])
        require(result.state == expected, result)
        changes[assumption or 'none'] = result.state
    outside = check_equivalence(ref.expr, parse('unknown'), ref.domain)
    source = 'Subject to section 9, an officer shall be at least 16 years of age.'
    interp = interpret_source_compositional(source)
    cert = build_certificate(source, interp, interp.expr, str(interp.expr))
    require(outside.state == 'UNSUPPORTED' and cert['result']['state'] == 'INSUFFICIENT'
            and verify_certificate(cert, source)[0], 'scope control')
    graph = rizzo_graph()
    without = AuthorityGraph(nodes=[v for v in graph.nodes if v.id != 'rizzo-scc-1998'])
    selections = {}
    for label, g, date, expected in [
            ('before', graph, '1996-06-01', None),
            ('after', graph, '1998-02-01', 'SCC-contextual'),
            ('remove_highest', without, '1998-02-01', 'ONCA-narrow')]:
        selected = resolve(g, PROVISION, date)['selected']
        require(selected == expected, (label, selected))
        selections[label] = selected
    readings = {k: v.evaluate(RIZZO_WORLD) for k, v in READINGS.items()}
    require(readings == {'ONCA-narrow': False, 'SCC-contextual': True}, readings)
    canons = ['Canon-Expressio-Unius', 'Canon-Remedial-Liberal']
    outcomes = {}
    for group in [[], canons[:1], canons[1:], canons]:
        expr = interpret_source_compositional(PROVISION, context=rizzo_context(), canons=group).expr
        outcomes[' + '.join(group) or 'default expression'] = expr.evaluate(RIZZO_WORLD)
        require(expr.evaluate(RIZZO_WORLD) == bool(group), group)
    return dict(boundary_witness=base.counterexample, boundary_state=base.state,
                assumptions=changes, authority=selections, bankruptcy=readings,
                canon_effects=outcomes, unresolved=cert['result']['state'], unknown=outside.state)
