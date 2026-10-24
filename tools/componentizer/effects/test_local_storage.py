#!/usr/bin/env python3
"""Source stack objects retain exact effects; no safety or lifetime proof."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE = '''struct cell { unsigned long value, other; };
__attribute__((noinline)) static void fill(struct cell *p, unsigned long x) {
 p->value=x; p->other=3;
}
int entry(struct cell *out, unsigned long x) {
 struct cell buffer;
 fill(&buffer,x);
 __builtin_memcpy(out,&buffer,sizeof(buffer));
 return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(label, argv, data=None, expected=0):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        assert result.returncode == expected, (label, result.returncode, result.stderr)
        return result.stdout

    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                                '--system-libs', '--libs', 'support'], text=True))
    host = out / 'host'
    run('host-build', ['clang++-18', '-O2', ROOT / 'tools/componentizer/effects/test_contract_host.cpp',
                       *flags, '-std=c++17', '-fexceptions', '-o', host])
    cases = {
        'old': (SOURCE, True, True),
        'return-only': (SOURCE.replace('return 0;', 'return 7;'), True, True),
        'source-location': ('\n/* relocated */\n' + SOURCE, True, True),
        'local-name-only': (SOURCE.replace('buffer', 'renamed_buffer'), True, True),
        'typedef-local': (SOURCE.replace('struct cell buffer;',
                                        'typedef struct cell buffer_t; buffer_t buffer;'), False, True),
        'other-value': (SOURCE.replace('p->value=x;', 'p->value=x+1;'), False, True),
        'other-field': (SOURCE.replace('p->value=x; p->other=3;', 'p->other=x; p->value=3;'), False, True),
        'other-layout': (SOURCE.replace('value, other', 'other, value'), False, True),
        'renamed-source-type': (SOURCE.replace('cell', 'renamed'), False, True),
        'short-copy': (SOURCE.replace('sizeof(buffer)', '8'), False, True),
        'long-copy': (SOURCE.replace('sizeof(buffer)', '32'), False, False),
        'extra-local-write': (SOURCE.replace('fill(&buffer,x);', 'fill(&buffer,x); buffer.other=9;'), False, True),
        'volatile-local-write': (SOURCE.replace('fill(&buffer,x);',
                                    'fill(&buffer,x); *(volatile unsigned long *)&buffer=9;'), False, True),
        'local-overflow': (SOURCE.replace('fill(&buffer,x);',
                                        'fill(&buffer,x); ((unsigned long *)&buffer)[2]=9;'), False, False),
        'union-local': (SOURCE.replace('struct cell buffer;',
                                      'union {struct cell cell; unsigned char bytes[16];} storage;')
                       .replace('&buffer', '&storage.cell').replace('sizeof(buffer)', 'sizeof(storage.cell)'), False, False),
        'unknown-callee': (SOURCE.replace('fill(&buffer,x);',
                                         'extern void opaque(struct cell *); opaque(&buffer);'), False, False),
    }
    original = None
    for name, (code, expected, complete) in cases.items():
        source, raw, bitcode = [out / (name + suffix) for suffix in ('.c', '-raw.bc', '.bc')]
        source.write_text(code)
        run(name + '-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                                '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', raw])
        run(name + '-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', raw, '-o', bitcode])
        reports = {}
        for label, reader in [('before', args.before_reader), ('after', args.reader)]:
            path = out / (name + '-' + label + '.json')
            run(name + '-' + label, [reader.resolve(), '--input', bitcode, '--function', 'entry',
                                     '--shared-state', '--output', path])
            reports[label] = json.loads(path.read_text())
        current = reports['after']
        if original is None:
            original = current
        result = compare(original, current)
        actual = json.loads(run(name + '-host', [host], json.dumps(dict(old=original, new=current))))
        own = compare(current, current)
        self_host = json.loads(run(name + '-self-host', [host], json.dumps(dict(old=current, new=current))))
        assert not reports['before']['complete'], name
        assert current['complete'] == complete, (name, current['unresolved'])
        assert result['allowed'] == actual['allowed'] == expected, (name, result, actual)
        assert own['allowed'] == self_host['allowed'] == complete, (name, own, self_host)
        rows.append(dict(case=name, before_complete=0, complete=int(complete), allowed=int(expected),
                         self_allowed=int(own['allowed']), reason=result['reason'], kvm_runs=0))
    # Missing/partial/ambiguous source bindings and variable extents cannot
    # acquire storage merely from a plausible alloca instruction.
    ir = run('disassemble', ['llvm-dis-18', out / 'old.bc', '-o', '-'])
    declaration = next(line for line in ir.splitlines(True)
                       if 'call void @llvm.dbg.declare(metadata ptr %buffer,' in line)
    other_variable = re.search(r'^(!\d+) = !DILocalVariable\(name: "out",', ir, re.MULTILINE).group(1)
    alias = re.sub(r'(metadata ptr %buffer, metadata )!\d+', r'\g<1>' + other_variable, declaration)
    mutations = {
        'missing-declaration': ir.replace(declaration, ''),
        'ambiguous-declaration': ir.replace(declaration, declaration + alias),
        'fragment-declaration': ir.replace(declaration, declaration.replace('!DIExpression()', '!DIExpression(DW_OP_LLVM_fragment, 0, 64)')),
        'wrong-source-extent': ir.replace('size: 128,', 'size: 64,', 1),
        'array-allocation': ir.replace('alloca %struct.cell, align', 'alloca %struct.cell, i64 2, align', 1),
        'dynamic-allocation': ir.replace('alloca %struct.cell, align', 'alloca %struct.cell, i64 %x, align', 1),
    }
    for name, text in mutations.items():
        assert text != ir, name
        path, report = out / (name + '.ll'), out / (name + '.json')
        path.write_text(text)
        run(name + '-read', [args.reader.resolve(), '--input', path, '--function', 'entry',
                            '--shared-state', '--output', report])
        effect = json.loads(report.read_text())
        assert not effect['complete'], (name, effect)
        result = compare(effect, effect)
        actual = json.loads(run(name + '-self-host', [host], json.dumps(dict(old=effect, new=effect))))
        assert not result['allowed'] and not actual['allowed'], name
        rows.append(dict(case=name, before_complete=0, complete=0, allowed=0,
                         self_allowed=0, reason=result['reason'], kvm_runs=0))
    for name, allowed, complete in [('return-only', True, True), ('other-value', False, True),
                                    ('long-copy', False, False)]:
        destination = out / ('runtime-' + name)
        run('runtime-' + name, [sys.executable, ROOT / 'tools/rt.py', 'compatibility',
            '--old', out / 'old.bc', '--new', out / (name + '.bc'), '--reader', args.reader.resolve(),
            '--shared-state', '--function', 'entry', '--out', destination], expected=0 if allowed else 1)
        result = json.loads((destination / 'comparison.json').read_text())
        assert result['allowed'] == allowed
        rows.append(dict(case='runtime-' + name, before_complete=0, complete=int(complete), allowed=int(allowed),
                         self_allowed=int(complete), reason=result['functions'][0]['reason'], kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
