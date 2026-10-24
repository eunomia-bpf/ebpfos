#!/usr/bin/env python3
"""Source protocol observations do not grant a primitive contract or read fact."""
import argparse
import csv
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE = '''
extern void _raw_read_lock(void *);
extern void _raw_read_unlock(void *);
extern int _raw_spin_trylock(void *);
extern int down_read_killable(void *);
extern int refcount_dec_and_mutex_lock(unsigned *,void *);
extern int refcount_add_not_zero(int,unsigned *);
extern int srcu_read_lock_nmisafe(void *);
extern void srcu_read_unlock_nmisafe(void *,int);
extern void unrelated_lock_name(void *);
void refcount_inc(unsigned *) __asm__("refcount_inc.77");
__attribute__((noinline)) void refcount_inc(unsigned *p) { ++*p; }
void unrelated(unsigned *) __asm__("refcount_inc.88");
__attribute__((noinline)) void unrelated(unsigned *p) { ++*p; }
__attribute__((always_inline)) static inline void kref_put_mutex(unsigned *p) { --*p; }
void entry(void *p,unsigned *r) {
 _raw_read_lock(p); _raw_read_unlock(p); _raw_spin_trylock(p); down_read_killable(p);
 refcount_dec_and_mutex_lock(r,p); refcount_add_not_zero(2,r);
 int i=srcu_read_lock_nmisafe(p); srcu_read_unlock_nmisafe(p,i);
 refcount_inc(r); unrelated(r); kref_put_mutex(r); unrelated_lock_name(p);
}
'''

KERNEL = '''
#include <linux/spinlock.h>
#include <linux/rwsem.h>
#include <linux/refcount.h>
#include <linux/srcu.h>
void kernel_rwlock(rwlock_t *p) {
 unsigned long flags;
 read_lock(p); read_unlock(p);
 write_lock_irqsave(p,flags); write_unlock_irqrestore(p,flags);
}
int kernel_reference(refcount_t *r,struct mutex *m) {
 if(refcount_dec_and_mutex_lock(r,m)) { mutex_unlock(m); return 1; }
 return refcount_add_not_zero(2,r);
}
void kernel_srcu(struct srcu_struct *p) {
 int i=srcu_read_lock_nmisafe(p); srcu_read_unlock_nmisafe(p,i);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'baseline', 'out', 'source-command', 'kernel-build'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, controls = [], []

    def run(label, argv, data=None, cwd=ROOT):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, text=True, capture_output=True, cwd=cwd)
        commands.append(dict(label=label, argv=argv, cwd=str(cwd), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert result.returncode == 0, (label, result.returncode, result.stderr)
        return result.stdout

    def check(name, passed):
        assert passed, name
        controls.append(dict(case=name, passed=1, kvm_runs=0))

    def inventory(name, bitcode, reader):
        path = out / (name + '.csv')
        run(name, [reader.resolve(), '--input', bitcode, '--inventory', '--output', path])
        return list(csv.DictReader(path.open()))

    source, bitcode = out / 'source.c', out / 'source.bc'
    source.write_text(SOURCE)
    run('compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-emit-llvm', '-c', source, '-o', bitcode])
    rows = inventory('protocols', bitcode, args.reader)
    before = inventory('protocols-before', bitcode, args.baseline)
    uses = [row for row in rows if row['operation'] == 'observed_api_use']
    def families(name, source=None):
        return {row['kind'] for row in uses if row['callee'] == name and
                (source is None or row['source'] == source)}
    for name in ('_raw_read_lock', '_raw_read_unlock', '_raw_spin_trylock', 'down_read_killable'):
        check(name, families(name) == {'lock'})
    check('combined-reference-and-lock', families('refcount_dec_and_mutex_lock') == {'refcount', 'lock'})
    check('conditional-reference', families('refcount_add_not_zero') == {'refcount'})
    for name in ('srcu_read_lock_nmisafe', 'srcu_read_unlock_nmisafe'):
        check(name, families(name) == {'rcu'})
    check('inlined-combined-reference-and-lock', families('kref_put_mutex', 'inlined_source_scope') == {'lock', 'refcount'})
    check('source-debug-name-for-linked-local', families('refcount_inc.77', 'direct_call_source_name') == {'refcount'})
    check('linked-local-source-name-retained', any(row['callee'] == 'refcount_inc.77' and
          'source_api=refcount_inc;' in row['detail'] for row in uses))
    check('never-guess-numeric-suffix', not families('refcount_inc.88'))
    check('unknown-name-stays-call', not families('unrelated_lock_name') and
          any(row['kind'] == 'call' and row['callee'] == 'unrelated_lock_name' for row in rows))
    for name in ('refcount_inc.77', 'refcount_inc.88'):
        check('actual-callee-' + name, any(row['kind'] == 'call' and row['callee'] == name for row in rows))
    check('all-non-protocol-rows-identical', [r for r in rows if r['kind'] not in ('lock', 'rcu', 'refcount')] ==
          [r for r in before if r['kind'] not in ('lock', 'rcu', 'refcount')])

    effects = []
    for label, reader in [('before', args.baseline), ('after', args.reader)]:
        path = out / ('effects-' + label + '.json')
        run(label + '-effects', [reader.resolve(), '--input', bitcode, '--function', 'entry',
                                '--shared-state', '--linux-primitives', '--output', path])
        effects.append(json.loads(path.read_text()))
    check('source-contract-identical', effects[0] == effects[1])
    check('observations-do-not-close-source-effects', not effects[1]['complete'])
    check('same-unknown-contract-still-refused', not compare(effects[1], effects[1])['allowed'])
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                                '--system-libs', '--libs', 'support'], text=True))
    host = out / 'host-check'
    run('host-build', ['clang++-18', '-O2', ROOT / 'tools/componentizer/effects/test_contract_host.cpp',
                       *flags, '-std=c++17', '-fexceptions', '-o', host])
    actual = json.loads(run('host-refusal', [host], json.dumps(dict(old=effects[1], new=effects[1]))))
    check('RT-host-still-refuses-unknown', not actual['allowed'])

    source, bitcode = out / 'kernel-source.c', out / 'kernel-source.bc'
    source.write_text(KERNEL)
    recipe = json.loads(args.source_command.read_text())
    run('kernel-source-compile', ['clang-18', *recipe, '-O1', '-g', '-fno-discard-value-names',
                                 '-emit-llvm', '-c', source, '-o', bitcode], cwd=args.kernel_build.resolve())
    rows = inventory('kernel-protocols', bitcode, args.reader)
    uses = [row for row in rows if row['operation'] == 'observed_api_use']
    check('kernel-read-lock', families('_raw_read_lock') == {'lock'})
    check('kernel-read-unlock', families('_raw_read_unlock') == {'lock'})
    check('kernel-write-lock-irqsave', families('_raw_write_lock_irqsave') == {'lock'})
    check('kernel-write-unlock-irqrestore', families('_raw_write_unlock_irqrestore') == {'lock'})
    check('kernel-combined-reference-and-lock', families('refcount_dec_and_mutex_lock') == {'lock', 'refcount'})
    check('kernel-inlined-conditional-reference', families('refcount_add_not_zero', 'inlined_source_scope') == {'refcount'})
    for name in ('srcu_read_lock_nmisafe', 'srcu_read_unlock_nmisafe'):
        check('kernel-' + name, families(name, 'inlined_source_scope') == {'rcu'})
    with (out / 'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=['case', 'passed', 'kvm_runs'], lineterminator='\n')
        table.writeheader()
        table.writerows(controls)
    print(json.dumps(dict(controls=len(controls), kvm_runs=0)))


if __name__ == '__main__':
    main()
