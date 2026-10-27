#!/usr/bin/env python3
"""Host source-analysis controls; no kernel binding or KVM execution credit."""
import argparse
import csv
import gzip
import json
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = '''
struct spinlock { unsigned held; };
struct state { struct spinlock lock, other_lock; unsigned refs; unsigned long value, other; };
static unsigned readers;
__attribute__((noinline)) static void spin_lock(struct spinlock *l) {
 while (__atomic_exchange_n(&l->held, 1, __ATOMIC_ACQUIRE)) {}
}
__attribute__((noinline)) static void spin_unlock(struct spinlock *l) {
 __atomic_store_n(&l->held, 0, __ATOMIC_RELEASE);
}
/* These two fixture counters expose ordered calls; they are not Linux RCU. */
__attribute__((noinline)) static void rcu_read_lock(void) {
 __atomic_add_fetch(&readers, 1, __ATOMIC_RELAXED);
}
__attribute__((noinline)) static void rcu_read_unlock(void) {
 __atomic_sub_fetch(&readers, 1, __ATOMIC_RELAXED);
}
__attribute__((noinline)) static void refcount_inc(unsigned *r) {
 __atomic_add_fetch(r, 1, __ATOMIC_RELAXED);
}
__attribute__((noinline)) static void update(struct state *s, unsigned long x) {
 spin_lock(&s->lock);
 s->value = x;
 spin_unlock(&s->lock);
}
unsigned long entry(struct state *s, unsigned long x) {
 rcu_read_lock();
 refcount_inc(&s->refs);
 update(s, x);
 rcu_read_unlock();
 return x;
}
unsigned long stable(struct state *s, unsigned long x) { return s->other + x; }
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv, *, cwd=ROOT, expected=0):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True, cwd=cwd)
        commands.append(dict(label=label, argv=list(map(str, argv)), cwd=str(cwd),
                             rc=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        assert result.returncode == expected, (label, result.returncode, result.stderr[-3000:])
        return result

    reader = work/'source-effects'
    command('build', ['python3', str(ROOT / 'tools/compiler.py'), 'effects', 'build', reader])
    command('clang-identity', ['clang-18', '--version'])
    command('llvm-identity', ['llvm-config-18', '--version'])
    cases = {
        'unchanged': (SOURCE, True),
        'source-location-only': ('\n\n/* source relocation is not a field effect */\n'+SOURCE, True),
        'different-field': (SOURCE.replace('s->value = x;', 's->other = x;'), False),
        'different-lock': (SOURCE.replace('spin_lock(&s->lock);', 'spin_lock(&s->other_lock);')
                           .replace('spin_unlock(&s->lock);', 'spin_unlock(&s->other_lock);'), False),
        'write-after-unlock': (SOURCE.replace('s->value = x;\n spin_unlock(&s->lock);',
                                             'spin_unlock(&s->lock);\n s->value = x;'), False),
        'no-rcu-read-section': (SOURCE.replace(' rcu_read_lock();', '').replace(' rcu_read_unlock();', ''), False),
        'no-reference': (SOURCE.replace(' refcount_inc(&s->refs);', ''), False),
        'reference-order': (SOURCE.replace('__ATOMIC_RELAXED);\n}\n__attribute__((noinline)) static void update',
                                            '__ATOMIC_ACQ_REL);\n}\n__attribute__((noinline)) static void update'), False),
        'reference-amount': (SOURCE.replace('__atomic_add_fetch(r, 1,', '__atomic_add_fetch(r, 2,'), False),
        'layout-change': (SOURCE.replace('unsigned refs;', 'unsigned long refs;')
                         .replace('refcount_inc(unsigned *r)', 'refcount_inc(unsigned long *r)'), False),
        'unknown-external': (SOURCE.replace('static void update(struct state *s, unsigned long x) {',
                                           'static void update(struct state *s, unsigned long x) {\n extern void opaque(void *); opaque(s);'), False),
        'compiler-barrier': (SOURCE.replace('s->value = x;', 'asm volatile("" ::: "memory"); s->value = x;'), False),
        'dynamic-field': (SOURCE.replace('s->value = x;', '((unsigned long *)&s->value)[x] = x;'), False),
        'erased-pointer': (SOURCE.replace('s->value = x;', '*(volatile unsigned long *)(x | 4096UL) = x;'), False),
        'indirect-call': (SOURCE.replace('s->value = x;', '((void (*)(void *))x)(s); s->value = x;'), False),
        'helper-result': (SOURCE.replace('static void update(', 'static unsigned long update(')
                         .replace('spin_unlock(&s->lock);', 'spin_unlock(&s->lock); return x+1;')
                         .replace(' update(s, x);', ' x = update(s, x);'), False),
    }
    rows = []
    for name, (source, expected) in cases.items():
        path = work/(name+'.c')
        path.write_text(source)
        (out/(name+'.c.gz')).write_bytes(gzip.compress(source.encode()))
        command(name+'-compile', ['clang-18', '-O1', '-g', '-fno-inline', '-fno-discard-value-names',
                '-emit-llvm', '-c', path, '-o', work/(name+'.bc')])
        destination = out/name
        command(name+'-compare', ['python3', ROOT/'tools/rt.py', 'compatibility',
                '--old', work/'unchanged.bc', '--new', work/(name+'.bc'),
                '--reader', reader, '--function', 'entry', '--function', 'stable',
                '--out', destination], expected=0 if expected else 1)
        receipt = json.loads((destination/'comparison.json').read_text())
        assert receipt['allowed'] == expected
        by_name = {row['function']: row for row in receipt['functions']}
        # An incompatible entry never publishes the otherwise unchanged export.
        if name != 'layout-change':
            assert by_name['stable']['allowed']
        rows.append(dict(case=name, expected=int(expected), actual=int(receipt['allowed']),
                         exports=2, changed_paths=len(by_name['entry']['differences']),
                         reason=by_name['entry']['reason'], kind='host_control'))
        # Unknown effects must also refuse comparison with the identical unknown.
        if by_name['entry']['reason'] == 'unresolved_source_effects':
            command(name+'-self', ['python3', ROOT/'tools/rt.py', 'compatibility',
                    '--old', work/(name+'.bc'), '--new', work/(name+'.bc'),
                    '--reader', reader, '--function', 'entry', '--out', out/(name+'-self')], expected=1)
            rows.append(dict(case=name+'-self', expected=0, actual=0, exports=1,
                             changed_paths=0, reason='unresolved_source_effects', kind='host_control'))
        elif name in ('dynamic-field', 'compiler-barrier'):
            command(name+'-self', ['python3', ROOT/'tools/rt.py', 'compatibility',
                    '--old', work/(name+'.bc'), '--new', work/(name+'.bc'),
                    '--reader', reader, '--function', 'entry', '--out', out/(name+'-self')])
            own = json.loads((out/(name+'-self')/'comparison.json').read_text())
            assert own['allowed']
            rows.append(dict(case=name+'-self', expected=1, actual=1, exports=1,
                             changed_paths=0, reason='source_effects_equal', kind='host_control'))

    # Equal operand lists do not identify an extracted aggregate member.
    aggregate = '''
struct state { unsigned long value; };
struct pair { unsigned long first, second; };
__attribute__((noinline)) struct pair load_pair(struct state *s, unsigned long x) {
 return (struct pair){s->value, x};
}
unsigned long entry(struct state *s, unsigned long x) {
 struct pair pair = load_pair(s,x); return pair.first;
}
'''
    for label, source in [('old', aggregate), ('new', aggregate.replace('return pair.first;', 'return pair.second;'))]:
        path = work/('aggregate-'+label+'.c'); path.write_text(source)
        (out/('aggregate-'+label+'.c.gz')).write_bytes(gzip.compress(source.encode()))
        command('aggregate-'+label+'-compile', ['clang-18', '-O1', '-g', '-fno-inline',
                '-emit-llvm', '-c', path, '-o', work/('aggregate-'+label+'.bc')])
    command('aggregate-index-compare', ['python3', ROOT/'tools/rt.py', 'compatibility',
            '--old', work/'aggregate-old.bc', '--new', work/'aggregate-new.bc', '--reader', reader,
            '--function', 'entry', '--out', out/'aggregate-index'], expected=1)
    verdict = json.loads((out/'aggregate-index/comparison.json').read_text())['functions'][0]
    assert verdict['reason'] == 'source_effects_differ'
    assert any('index=0' in str(item['old']) and 'index=1' in str(item['new'])
               for item in verdict['differences']), verdict
    rows.append(dict(case='aggregate-index', expected=0, actual=0, exports=1,
                     changed_paths=len(verdict['differences']), reason=verdict['reason'], kind='host_control'))

    # Match against every co-running source, not just the first matched version.
    command('all-co-running-versions', ['python3', ROOT/'tools/rt.py', 'compatibility',
            '--old', work/'unchanged.bc', '--old', work/'different-field.bc',
            '--new', work/'unchanged.bc', '--reader', reader, '--function', 'entry',
            '--function', 'stable', '--out', out/'all-co-running-versions'], expected=1)
    receipt = json.loads((out/'all-co-running-versions/comparison.json').read_text())
    assert receipt['compared_versions'] == 2
    checks = receipt['functions'][0]['co_running']
    assert [item['allowed'] for item in checks] == [True, False]
    assert receipt['functions'][1]['allowed']
    rows.append(dict(case='all-co-running-versions', expected=0, actual=0, exports=2,
                     changed_paths=len(checks[1]['differences']), reason='source_effects_differ', kind='host_control'))

    # Compile actual unmodified Linux sources with the retained configured
    # include environment. This is source analysis, not admission or execution.
    base = ROOT/'.build/kernel-x86_64'
    saved = (base/'lib/.refcount.o.cmd').read_text().splitlines()[0].split(':=', 1)[1]
    original = shlex.split(saved)
    includes = []
    i = 1
    while i < len(original):
        item = original[i]
        if item.startswith(('-I', '-D')):
            includes.append(item)
        elif item == '-include':
            includes.extend(original[i:i+2]); i += 1
        i += 1
    linux = work/'linux-refcount.bc'
    linux_command = ['clang-18', '-O1', '-g', '-fno-inline', '-emit-llvm', '-c',
            '-nostdinc', '-fno-builtin', '-mno-red-zone', '-mno-sse', '-mno-mmx',
            *includes, str(ROOT/'kernel/lib/refcount.c'), '-o', str(linux)]
    result = subprocess.run(linux_command,
            cwd=base, capture_output=True, text=True)
    commands.append(dict(label='linux-source-compile', argv=linux_command, rc=result.returncode, stdout=result.stdout,
                         stderr=result.stderr, source='kernel/lib/refcount.c', cwd=str(base)))
    (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
    if not result.returncode:
        command('linux-refcount-read', [reader, '--input', linux, '--function', 'refcount_dec_if_one',
                '--output', out/'linux-refcount.json'])
        report = json.loads((out/'linux-refcount.json').read_text())
        rows.append(dict(case='linux-refcount_dec_if_one', expected='', actual=int(report['complete']),
                         exports=1, changed_paths='', reason=';'.join(report['unresolved']), kind='linux_source_diagnostic'))
    else:
        rows.append(dict(case='linux-refcount-source-build', expected='', actual=0, exports=0,
                         changed_paths='', reason='source_compile_failed', kind='linux_source_diagnostic'))
    with (out/'results.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(host_controls=sum(row['kind']=='host_control' for row in rows),
                          linux_source_diagnostics=sum(row['kind']=='linux_source_diagnostic' for row in rows),
                          kvm_boots=0, output=str(out))))


if __name__ == '__main__':
    main()
