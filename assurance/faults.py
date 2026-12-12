"""Run a small known-answer suite on one isolated source mutation at a time."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

MUTANTS = {
    'inclusive boundary': ('sir.py', '">=": lhs >= rhs', '">=": lhs > rhs'),
    'lost alternative': ('sir.py', 'return any(a.evaluate(world) for a in self.args)',
                         'return self.args[0].evaluate(world)'),
    'signed subtraction': ('sir.py', 'return vals[0] - vals[1]', 'return max(0, vals[0] - vals[1])'),
    'disabled digest': ('certificate.py', 'if cert.get("certificate_id") != certificate_id(cert):',
                        'if False:'),
}


def probe():
    from semantica.certificate import build_certificate, verify_certificate
    from semantica.grounding import interpret_source
    from semantica.parser import parse_expression as parse

    text = 'A person is 18 years of age or older.'
    expr = parse('age >= 18')
    cert = build_certificate(text, interpret_source(text), expr, str(expr))
    if not verify_certificate(cert)[0]:
        raise RuntimeError('valid control failed')
    cert['certificate_id'] = '0' * 64
    return {
        'inclusive boundary': expr.evaluate({'age': 18}),
        'lost alternative': parse('parent ∨ guardian').evaluate({'parent': False, 'guardian': True}),
        'signed subtraction': parse('(x - y) < 0').evaluate({'x': 0, 'y': 1}),
        'disabled digest': not verify_certificate(cert)[0],
    }


def run():
    rows = {}
    for name in ['unchanged', *MUTANTS]:
        with TemporaryDirectory() as d:
            pkg = Path(d) / 'semantica'
            shutil.copytree(Path(__file__).resolve().parents[1] / 'semantica', pkg,
                            ignore=shutil.ignore_patterns('__pycache__'))
            if name in MUTANTS:
                file, before, after = MUTANTS[name]
                text = (pkg / file).read_text()
                if text.count(before) != 1:
                    raise RuntimeError(f'Mutant target missing or ambiguous: {name}')
                (pkg / file).write_text(text.replace(before, after))
            shutil.copy(__file__, Path(d) / 'probe.py')
            output = subprocess.check_output([sys.executable, '-E', '-S', 'probe.py'],
                                             cwd=d, timeout=30, text=True)
            rows[name] = json.loads(output)
            if rows[name] != {key: key != name for key in MUTANTS}:
                raise RuntimeError((name, rows[name]))
    return rows


if __name__ == '__main__':
    print(json.dumps(probe()))
