#!/usr/bin/env python3
"""Strict source atomic footprints retain new-word and phase obligations."""
import argparse
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[3]

HEADER = 'struct leaf {unsigned long n;}; struct leaf target; struct cell {unsigned long word; unsigned n; struct leaf *next;};\n'
COMMON = 'p->word=x&3; p->next=&target;'
XADD = 'unsigned long v=x&3; asm volatile("lock xaddq %0,%1":"+r"(v),"+m"(p->word)::"memory","cc");'
CMP = 'unsigned long old=255,desired=x&3; asm volatile("lock cmpxchgq %2,%1":"+a"(old),"+m"(p->word):"r"(desired):"memory","cc");'
SMP = '.pushsection .smp_locks,\\"a\\"\\n.balign 4\\n.long 671f-.\\n.popsection\\n671: '


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tool', 'baseline', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--lowering-plugin', type=Path, help='also check the existing atomic lowering controls')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, checks = [], []

    def run(label, argv):
        q = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=q.returncode,
                             stdout=q.stdout, stderr=q.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        q.check_returncode()

    def check(name, passed):
        assert passed, name
        checks.append(dict(check=name, passed=1, kvm_runs=0))

    reference = out / 'reference.c'
    reference.write_text(HEADER + 'void set(struct cell *p,unsigned long x){' + COMMON + 'p->n=3;}')
    run('reference', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', reference, '-o', out / 'reference.o'])
    cases = [
        ('xadd64', XADD, 'atomic_read_modify_write', None, False),
        ('local-xadd64', XADD.replace('lock ', ''), 'atomic_read_modify_write', None, False),
        ('smp-xadd64', XADD.replace('lock xaddq', SMP + 'lock xaddq'), 'atomic_read_modify_write', None, False),
        ('xadd32', 'unsigned v=x&3; asm volatile("lock xaddl %0,%1":"+r"(v),"+m"(p->n)::"memory","cc");', 'atomic_read_modify_write', None, False),
        ('cmp64', CMP, 'atomic_compare_exchange', 3, False),
        ('local-cmp64', CMP.replace('lock ', ''), 'atomic_compare_exchange', 3, False),
        ('smp-cmp64', CMP.replace('lock cmpxchgq', SMP + 'lock cmpxchgq'), 'atomic_compare_exchange', 3, False),
        ('cmp-unknown-new', CMP.replace('desired=x&3', 'desired=x'), 'atomic_compare_exchange', None, False),
        ('cmp-literal-new', CMP.replace('desired=x&3', 'desired=2'), 'atomic_compare_exchange', 2, False),
        ('cmp32', 'unsigned old=255,desired=x&7; asm volatile("lock cmpxchgl %2,%1":"+a"(old),"+m"(p->n):"r"(desired):"memory","cc");', 'atomic_compare_exchange', 7, False),
        ('locked-bit', 'asm volatile("lock btsq $5,%0":"+m"(p->word)::"memory","cc");', 'atomic_bit_update', None, False),
        ('gs-xadd', XADD.replace('lock xaddq %0,%1', 'xaddq %0,%%gs:%1'), None, None, True),
        ('extra-instruction', XADD.replace('lock xaddq %0,%1', 'lock xaddq %0,%1; movq $0,%1'), None, None, True),
        ('extra-clobber', XADD.replace('"memory","cc"', '"memory","cc","r10"'), None, None, True),
        ('wrong-smp-record', XADD.replace('lock xaddq', SMP.replace('.long', '.quad') + 'lock xaddq'), None, None, True),
        ('literal-code-byte', XADD.replace('lock xaddq %0,%1', 'lock xaddq %0,%1; .byte 0x90'), None, None, True),
        ('dynamic-bit', 'asm volatile("lock btsq %1,%0":"+m"(p->word):"r"(x):"memory","cc");', None, None, True),
        ('adjacent-bit-word', 'unsigned long bit=70;asm volatile("lock btsq %1,%0":"+m"(p->word):"r"(bit):"memory","cc");', None, None, True),
        ('dynamic-address', XADD.replace('p->word', '*(unsigned long *)((char *)p+x)'), None, None, True),
        ('partial-word', 'unsigned v=x&3;asm volatile("lock xaddl %0,%1":"+r"(v),"+m"(*(unsigned *)&p->word)::"memory","cc");', None, None, True),
        ('pointer-update', XADD.replace('p->word', '*(unsigned long *)&p->next'), 'atomic_read_modify_write', None, True),
        ('conditional-null', CMP.replace('p->word', '*(unsigned long *)&p->next').replace('desired=x&3', 'desired=0'), 'atomic_compare_exchange', 0, False),
    ]
    for name, body, operation, bound, unknown in cases:
        source, bitcode = out / (name + '.c'), out / (name + '.bc')
        source.write_text(HEADER + 'void set(struct cell *p,unsigned long x){' + COMMON + body + '}')
        run(name + '-compile', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', bitcode])
        for arm, tool in [('before', args.baseline), ('after', args.tool)]:
            prefix = out / (name + '-' + arm)
            run(name + '-' + arm, [tool.resolve(), '--input', bitcode, '--btf', out / 'reference.o',
                '--table', str(prefix) + '.scalar', '--report', str(prefix) + '.sites',
                '--load-table', str(prefix) + '.load', '--pointer-table', str(prefix) + '.pointers',
                '--nullability', str(prefix) + '.nulls', '--field-hints', str(prefix) + '.hints', '--complete-image'])
        for suffix in ('scalar', 'sites', 'load'):
            check(name + '-' + suffix + '-unchanged',
                  (out / (name + '-before.' + suffix)).read_bytes() == (out / (name + '-after.' + suffix)).read_bytes())
        prefix = str(out / (name + '-after.hints.writers.tsv'))
        effects = rows(Path(prefix + '.effects.tsv'))
        decoded = [row for row in effects if row['effect'].startswith('atomic_')]
        check(name + '-exact-decoding', bool(decoded) == bool(operation) and
              all(row['effect'] == operation and row['phase_obligation'] == '1' for row in decoded))
        unresolved = rows(Path(prefix + '.unknown.tsv'))
        check(name + '-unresolved-obligations', bool(unresolved) == unknown)
        scalar = rows(Path(prefix))
        pointers = rows(Path(prefix + '.pointers.tsv'))
        if operation and name not in ('pointer-update', 'conditional-null'):
            actual = [row for row in scalar if row['function'] == 'set'][-1]
            check(name + '-new-word-range', actual['maximum'] == ('' if bound is None else str(bound)))
            check(name + '-width', actual['bytes'] == ('4' if name in ('xadd32', 'cmp32') else '8'))
        if name == 'pointer-update':
            check('pointer-update-is-not-a-pointee', any(row['value_obligation'] == 'unproved_atomic_new_value' for row in pointers))
        if name == 'conditional-null':
            check('conditional-null-write-retained', any(row['value_obligation'] == 'null' and row['conditional'] == '1' for row in pointers))
        hints = rows(out / (name + '-after.hints'))
        check(name + '-no-read-promotion', all(row['read_promotion'] == '0' for row in hints))
    if args.lowering_plugin:
        os.environ['ASM_INLINE_PLUGIN'] = str(args.lowering_plugin.resolve())
        temporary = out / 'tmp'
        temporary.mkdir(exist_ok=True)
        os.environ['TMPDIR'] = str(temporary)
        spec = importlib.util.spec_from_file_location('atomic_lowering_controls',
            ROOT / 'tools/componentizer/plan/test_asm_inline_constraints.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        selected = ['test_unproved_lock_cmpxchg_binds_scalar_descriptor_and_zero_flag',
                    'test_unproved_lock_xadd32_uses_the_fetch_add_descriptor_variant',
                    'test_xadd_width_modifiers_preserve_the_constraint_register',
                    'test_unproved_lock_xadd64_uses_only_its_exact_descriptor',
                    'test_xadd_preserves_source_alignment_volatility_and_clobbers',
                    'test_locked_bit_updates_use_the_atomic_old_word']
        for name in selected:
            log = io.StringIO()
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.TestSuite([module.InlineConstraints(name)]))
            with (out / 'lowering.log').open('a') as stream:
                stream.write(log.getvalue())
            check('lowering-' + name, result.wasSuccessful())
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['check', 'passed', 'kvm_runs'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps(dict(cases=len(cases), controls=len(checks), kvm_runs=0)))


if __name__ == '__main__':
    main()
