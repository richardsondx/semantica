"""Run the full evidence suite. By default compare with the committed snapshot."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform

import z3

from . import checks, faults, evidence
from .checks import ROOT, require

BASE = ROOT / 'assurance'
SNAPSHOT = BASE / 'results'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()


def inputs():
    patterns = ['transfer100/*.py', 'transfer100/*.json', 'assurance/*.py', 'assurance/*.lean', 'assurance/PROTOCOL.md', 'assurance/requirements.txt',
                'semantica/**/*.py', 'semantica/**/*.lean.in', 'semantica/**/*.json', 'rules/**/*.json',
                'lean/export/*.lean', 'lean/export/lake-manifest.json', 'lean/export/lean-toolchain', 'tools/lean_bridge.py',
                'examples/lean-condition/*', 'benchmark100/run_climb.py',
                'benchmark_sclb/run_sclb.py', 'benchmark_sclb/hypotheticals.py',
                'benchmark_sclb/scenarios/*.tsv', 'benchmark_sclb/arm_outputs/pilot_v2_rescore.json', 'benchmark_sclb/cases/*.json',
                'benchmark_sclb/manifest.json', 'examples/bell-expressvu-2002/bell_data.py', 'benchmark100/provisions100.json']
    return {str(p.relative_to(ROOT)): digest(p.read_bytes())
            for pattern in patterns for p in sorted(ROOT.glob(pattern)) if p.is_file()}


def summary(rows, excerpts):
    families = Counter(r['family'] for r in rows)
    require(len(families) == 5 and set(families.values()) == {200}, families)
    require(len({r['id'] for r in rows}) == 1000, 'missing or duplicate candidates')
    for r in rows:
        require(r['verdict'] == r['expected'] == r['smt'] and r['replay'], r['id'])
    matrix = {}
    for state in ('VERIFIED', 'REFUTED'):
        group = [r for r in rows if r['expected'] == state]
        require(len(group) == (400 if state == 'VERIFIED' else 600), state)
        matrix[state] = dict(total=len(group), accepted=sum(r['verdict'] == 'VERIFIED' for r in group),
                             baseline_accepted=sum(r['baseline_accepts'] for r in group))
    require(len(excerpts) == len({r['id'] for r in excerpts}) == 139, 'missing or duplicate excerpt')
    paired = [r['strict_outcomes'] for r in excerpts if r['strict_outcomes']]
    require(len(paired) == 78 and sum(len(v)-1 for v in paired) == 232, 'paired sample drift')
    require(sum(v[0] == 'VERIFIED' for v in paired) >= 2 and
            sum(v[1:].count('REFUTED') for v in paired) >= 6, 'strict coverage regression')
    require(all(v[0] in ('VERIFIED', 'UNSUPPORTED') and
                set(v[1:]) <= {'UNSUPPORTED', 'REFUTED'} for v in paired), 'wrong statutory verdict')
    return dict(templates=dict(families), controlled=matrix, excerpts=len(excerpts),
                strict=sum(r['strict'] for r in excerpts),
                compositional=dict(Counter(r['compositional'] for r in excerpts)),
                original=dict(Counter(v[0] for v in paired)),
                edits=dict(Counter(x for v in paired for x in v[1:])))


def measure():
    before = inputs()
    report = {}
    for name, check in [('faults', faults.run), ('attacks', checks.certificate_attacks),
                        ('interventions', checks.sensitivities), ('bridges', checks.proof_replays),
                        ('native', checks.native)]:
        print(f'Checking {name}', flush=True)
        report[name] = check()
    print('Checking candidates, witnesses, SMT and excerpts', flush=True)
    rows = list(checks.controlled())
    excerpts = list(checks.statutory())
    report.update(summary(rows, excerpts))
    from transfer100.run import measure as transfer
    from transfer100.timing import audit
    report['timing'] = audit()
    external = transfer()
    require(external == json.loads((ROOT/'transfer100/first.json').read_text()), 'transfer drift')
    report['transfer'] = external['totals']
    report.update(election=evidence.election(), legal=evidence.legal(), scope=evidence.scope(excerpts))
    require(len(report['attacks']) == 8 and sum(report['attacks'].values()) == 320,
            'missing attacks')
    require(len(report['faults']) == 5 and report['native']['comparisons'] == 4*64**3,
            'incomplete fault or arithmetic suite')
    require(before == inputs(), 'inputs changed during measurement')
    data = {'candidates.jsonl': ''.join(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n'
                                         for r in rows).encode(),
            'provisions.json': encode(excerpts), 'summary.json': encode(report)}
    data['manifest.json'] = encode(dict(inputs=before, results={k: digest(v) for k, v in data.items()}))
    return data


def publish(data, update):
    from .charts import render, readme
    files = {SNAPSHOT / k: v for k, v in data.items()}
    files.update(render(json.loads(data['summary.json']), json.loads(data['provisions.json'])))
    files[SNAPSHOT / 'roadmap.md'] = evidence.ledger(json.loads(data['provisions.json']))
    page = ROOT / 'README.md'
    before, start, rest = page.read_text().partition('<!-- assurance:start -->')
    _, end, after = rest.partition('<!-- assurance:end -->')
    require(start and end and start not in rest and end not in after, 'README delimiters')
    block = readme(json.loads(data['summary.json']))
    files[page] = f'{before}{start}\n{block}{end}{after}'.encode()
    previous = SNAPSHOT / 'summary.json'
    if previous.exists():
        old = json.loads(previous.read_bytes())
        current = json.loads(data['summary.json'])
        for k in ('excerpts', 'strict', 'compositional', 'original', 'edits', 'controlled'):
            if old.get(k) != current[k]:
                print(f'{k} changed from {old.get(k)} to {current[k]}')
    changed = [p for p, v in files.items() if not p.exists() or p.read_bytes() != v]
    if not update and changed:
        raise SystemExit('Snapshot drift: ' + ', '.join(str(p.relative_to(ROOT)) for p in changed))
    for p in changed:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(files[p])
    print('Updated' if update else 'Matched', len(files), 'artifacts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--update', action='store_true', help='write new evidence only after success')
    parser.add_argument('--output', type=Path, help='additional run directory for CI artifacts')
    args = parser.parse_args()
    metadata = dict(python=platform.python_version(), platform=platform.platform(),
                    z3=z3.get_version_string())
    if args.output:
        require(not args.output.exists(), 'use a new output directory')
        args.output.mkdir(parents=True)
        (args.output / 'runtime.json').write_bytes(encode(metadata))
    try:
        data = measure()
        if args.output:
            for k, v in data.items():
                (args.output / k).write_bytes(v)
        publish(data, args.update)
    except (Exception, SystemExit) as error:
        if args.output:
            (args.output / 'failure.txt').write_text(repr(error))
        raise


if __name__ == '__main__':
    main()
