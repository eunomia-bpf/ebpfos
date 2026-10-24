#!/usr/bin/env python3
"""A stack construction write cannot disappear from all-field inference."""
import argparse
import csv
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tool', 'baseline', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, command):
        command = list(map(str, command))
        process = subprocess.run(command, capture_output=True)
        commands.append(dict(label=label, argv=command, rc=process.returncode))
        (out / (label + '.log')).write_bytes(process.stdout + process.stderr)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        process.check_returncode()
    source = out / 'reference.c'
    source.write_text('struct cell { unsigned long n; }; struct links { struct cell *value; }; '
                      'struct cell target; void set(struct links *p, unsigned long x) { p->value=&target; }\n')
    run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', source, '-o', out / 'reference.o'])
    variants = {
        'no-stack': ('', 0, True),
        'allocation-only': ('%scratch=alloca %struct.links', 0, True),
        'null-field': ('%scratch=alloca %struct.links\n'
                       '%slot=getelementptr %struct.links,ptr %scratch,i32 0,i32 0\n'
                       'store ptr null,ptr %slot', 1, True),
        'volatile-null': ('%scratch=alloca ptr\nstore volatile ptr null,ptr %scratch', 1, True),
        'scalar-store': ('%scratch=alloca i64\nstore i64 %x,ptr %scratch', 1, True),
        'atomic-exchange': ('%scratch=alloca i64\n%old=atomicrmw xchg ptr %scratch,i64 %x monotonic', 1, True),
        'compare-exchange': ('%scratch=alloca ptr\n'
                             '%old=cmpxchg ptr %scratch,ptr @target,ptr null monotonic monotonic', 1, True),
        'bulk-already-retained': ('%scratch=alloca %struct.links\n'
                                  'call void @llvm.memset.p0.i64(ptr %scratch,i8 0,i64 8,i1 false)', 0, False),
        'two-writes': ('%scratch=alloca ptr\nstore ptr @target,ptr %scratch\n'
                       'store ptr null,ptr %scratch', 2, True),
    }
    summary = []
    def rows(path):
        with path.open() as file:
            return list(csv.DictReader(file, delimiter='\t'))
    for name, (body, expected, was_closed) in variants.items():
        ir = out / (name + '.ll')
        ir.write_text('target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
                      'target triple = "bpf"\n%struct.cell=type {i64}\n%struct.links=type {ptr}\n'
                      '@target=global %struct.cell zeroinitializer\n'
                      'declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n'
                      'define void @set(ptr %p,i64 %x) {\n' + body + '\n'
                      'store ptr @target,ptr %p\nret void\n}\n')
        original = ir.read_bytes()
        for arm, tool in [('before', args.baseline), ('after', args.tool)]:
            prefix = out / (name + '-' + arm)
            run(name + '-' + arm, [tool.resolve(), '--input', ir, '--btf', out / 'reference.o',
                                   '--table', str(prefix) + '.scalar', '--report', str(prefix) + '.sites',
                                   '--pointer-table', str(prefix) + '.pointers', '--nullability', str(prefix) + '.nulls',
                                   '--field-hints', str(prefix) + '.hints', '--complete-image'])
        assert ir.read_bytes() == original
        before, after = (out / (name + '-' + arm) for arm in ('before', 'after'))
        for suffix in ('.scalar', '.sites', '.pointers', '.hints.writers.tsv', '.hints.writers.tsv.arguments.tsv'):
            assert Path(str(before) + suffix).read_bytes() == Path(str(after) + suffix).read_bytes(), (name, suffix)
        old_hints, new_hints = (rows(Path(str(prefix) + '.hints')) for prefix in (before, after))
        old_nonnull = any(r['property'] == 'nonnull' and r['source'] == '1' for r in old_hints)
        new_nonnull = any(r['property'] == 'nonnull' and r['source'] == '1' for r in new_hints)
        assert old_nonnull == was_closed, (name, old_hints)
        assert new_nonnull == (was_closed and expected == 0), (name, new_hints)
        effects = rows(Path(str(after) + '.hints.writers.tsv.effects.tsv'))
        stack = [r for r in effects if r['effect'] == 'stack_construction_write']
        assert len(stack) == expected and all(r['bytes'] == '8' and r['phase_obligation'] == '1' for r in stack), (name, stack)
        old_unknown, new_unknown = (rows(Path(str(prefix) + '.hints.writers.tsv.unknown.tsv')) for prefix in (before, after))
        assert len(new_unknown) - len(old_unknown) == expected
        assert sum(r['reason'] == 'stack_construction_write' for r in new_unknown) == expected
        assert all(r['read_promotion'] == '0' for r in new_hints + stack)
        summary.append(dict(case=name, retained_stack_writers=expected,
                            before_candidate=old_nonnull, after_candidate=new_nonnull,
                            unchanged_tables=5, read_promotions=0))
    (out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print('STACK_FIELD_WRITER_CONTROLS', len(summary), 'retained_writers', sum(r['retained_stack_writers'] for r in summary),
          'withdrawn_candidates', sum(r['before_candidate'] and not r['after_candidate'] for r in summary),
          'unchanged_tables', 5 * len(summary))


if __name__ == '__main__':
    main()
