#!/usr/bin/env python3
"""Every write contributes its new value, including decoded/atomic stores."""
import argparse
import csv
import gzip
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tool', 'baseline', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, summary = [], []

    def run(label, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        commands.append(dict(label=label, argv=command, rc=result.returncode))
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()

    def rows(path):
        with path.open() as stream:
            return list(csv.DictReader(stream, delimiter='\t'))

    common = 'struct cell { unsigned long n; };\n'
    signature = 'void set(struct cell*p,unsigned long x)'
    reference = out / 'reference.c'
    reference.write_text(common + signature + '{p->n=x;}')
    run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', reference,
                      '-o', out / 'reference.o'])
    cases = {
        'exchange': ('__atomic_exchange_n(&p->n,7,0);', 7),
        'and': ('__atomic_fetch_and(&p->n,7,0);', 7),
        'guarded-and': ('if(x<8)__atomic_fetch_and(&p->n,x,0);', 7),
        'unknown-and': ('__atomic_fetch_and(&p->n,x,0);', None),
        'add-amount': ('__atomic_fetch_add(&p->n,7,0);', None),
        'or-amount': ('__atomic_fetch_or(&p->n,7,0);', None),
        'xor-amount': ('__atomic_fetch_xor(&p->n,7,0);', None),
        'decoded-move': ('asm volatile("movq %1,%0":"=m"(p->n):"r"(x&7));', 7),
        'decoded-constant': ('asm volatile("movq %1,%0":"=m"(p->n):"r"(7UL));', 7),
        'decoded-unknown': ('asm volatile("movq %1,%0":"=m"(p->n):"r"(x));', None),
        'other-writer': ('__atomic_fetch_and(&p->n,7,0);p->n=x;', None),
        'larger-initializer': ('__atomic_fetch_and(&p->n,7,0);', 1024),
    }
    for name, (body, expected) in cases.items():
        source, raw, ir = (out / (name + extension) for extension in ('.c', '-raw.bc', '.bc'))
        initializer = 'struct cell original={1024};' if name == 'larger-initializer' else ''
        source.write_text(common + initializer + signature + '{' + body + '}')
        run(name + '-source', ['clang-18', '-O1', '-g', '-Xclang', '-disable-llvm-passes',
                              '-emit-llvm', '-c', source, '-o', raw])
        run(name + '-promote', ['opt-18', '-passes=function(mem2reg),verify', raw, '-o', ir])
        for arm, tool in (('before', args.baseline), ('after', args.tool)):
            prefix = str(out / (name + '-' + arm))
            run(name + '-' + arm, [tool.resolve(), '--input', ir, '--btf', out / 'reference.o',
                '--table', prefix + '.scalar', '--report', prefix + '.sites',
                '--load-table', prefix + '.load', '--pointer-table', prefix + '.pointers',
                '--nullability', prefix + '.facts', '--complete-image'])
        prefix = str(out / (name + '-after'))
        fields = rows(Path(prefix + '.facts.hints.tsv.writers.tsv.fields.tsv'))
        assert len(fields) == 1, (name, fields)
        field = fields[0]
        actual = None if field['unproved_value'] == '1' else int(field['maximum'])
        assert actual == expected, (name, field, expected)
        for suffix in ('scalar', 'sites', 'load', 'pointers', 'facts'):
            assert (out / (name + '-before.' + suffix)).read_bytes() == (
                out / (name + '-after.' + suffix)).read_bytes(), (name, suffix)
        summary.append(dict(case=name, maximum=actual, unchanged_tables=5,
                            read_promotions=0))
    (out / 'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
    print('STORED_VALUE_FIELD_CONTROLS', len(summary))


if __name__ == '__main__':
    main()
