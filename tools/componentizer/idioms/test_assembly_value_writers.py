#!/usr/bin/env python3
"""Assembly value effects require a complete machine proof, never memory attributes."""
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

    common = ('struct cell { unsigned long value; }; struct links { '
              'struct cell *value; unsigned long index; }; struct cell target;\n')
    cases = {
        'empty-barrier': ('', 'asm volatile("":::"memory");return 0;', False),
        'comment-barrier': ('', 'asm volatile("# barrier":::"memory");return 0;', False),
        'register': ('', 'asm volatile("movq %rax,%rbx":::"rbx","memory");return 0;', False),
        'load': ('', 'asm volatile("movq (%rax),%rbx":::"rbx","memory");return 0;', False),
        'gs-load': ('', 'asm volatile("movq %gs:(%rax),%rbx":::"rbx","memory");return 0;', False),
        'store': ('', 'asm volatile("movq %rax,(%rbx)":::"memory");return 0;', True),
        'mixed-store': ('', 'asm volatile("movq %rax,%rbx;movq %rax,(%rbx)":::"memory");return 0;', True),
        'atomic': ('', 'asm volatile("lock;orl $1,(%rax)":::"memory");return 0;', True),
        'call': ('', 'asm volatile("callq concealed_writer");return 0;', True),
        'assembly-attribute': ('', 'asm volatile("movq %rax,(%rbx)");return 0;', True),
        'literal-store': ('', 'asm volatile(".byte 0x48,0x89,0x03":::"memory");return 0;', True),
        'branch': ('', 'asm volatile("jmp 1f;1:nop":::"memory");return 0;', True),
        'stack': ('', 'asm volatile("pushfq;popq %rax":::"memory");return 0;', True),
        'opaque-read': ('extern unsigned opaque(void) __attribute__((pure));', 'return opaque();', True),
    }
    reference = out / 'reference.c'
    reference.write_text(common + 'unsigned set(struct links*p,unsigned long x)'
                         '{p->value=&target;p->index=x;return 0;}')
    run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', reference,
                      '-o', out / 'reference.o'])
    for name, (declarations, tail, opened) in cases.items():
        if ':::' in tail:
            tail = tail.replace('%', '%%')
        source, raw, ir = (out / (name + extension) for extension in ('.c', '-raw.bc', '.bc'))
        source.write_text(common + declarations + '\nunsigned set(struct links*p,unsigned long x)'
                          '{p->value=&target;p->index=x&3;' + tail + '}')
        run(name + '-source', ['clang-18', '-O1', '-g', '-Xclang',
                              '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', raw])
        run(name + '-promote', ['opt-18', '-passes=function(mem2reg),verify', raw, '-o', ir])
        if name == 'assembly-attribute':
            text = subprocess.check_output(['llvm-dis-18', str(ir), '-o', '-'], text=True)
            text = '\n'.join(line.split(' #', 1)[0] + ' memory(none)'
                             if 'call void asm sideeffect' in line else line
                             for line in text.splitlines())
            assembly = out / (name + '.ll')
            assembly.write_text(text + '\n')
            run(name + '-attribute', ['opt-18', '-passes=verify', assembly, '-o', ir])
        results = {}
        for arm, tool in (('before', args.baseline), ('after', args.tool)):
            prefix = str(out / (name + '-' + arm))
            run(name + '-' + arm, [tool.resolve(), '--input', ir, '--btf', out / 'reference.o',
                '--table', prefix + '.scalar', '--report', prefix + '.sites',
                '--load-table', prefix + '.load', '--pointer-table', prefix + '.pointers',
                '--nullability', prefix + '.facts', '--complete-image'])
            hints = rows(Path(prefix + '.facts.hints.tsv'))
            unknown = rows(Path(prefix + '.facts.hints.tsv.writers.tsv.unknown.tsv'))
            assert all(row['read_promotion'] == '0' for row in hints)
            results[arm] = dict(inferred=sum(row['source'] == '1' for row in hints),
                                unknown=len(unknown))
        assert results['before']['inferred'] == 0, (name, results)
        assert results['after']['inferred'] == (0 if opened else 2), (name, results)
        assert results['after']['unknown'] == int(opened), (name, results)
        for suffix in ('scalar', 'sites', 'load', 'pointers'):
            assert (out / (name + '-before.' + suffix)).read_bytes() == (
                out / (name + '-after.' + suffix)).read_bytes(), (name, suffix)
        summary.append(dict(case=name, before=results['before'], after=results['after'],
                            unchanged_authority_tables=4, read_promotions=0))
    (out / 'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
    print('ASSEMBLY_VALUE_WRITER_CONTROLS', len(summary))


if __name__ == '__main__':
    main()
