#!/usr/bin/env python3
"""Check scope placement, unequal exits and source-body preservation."""
import csv
from pathlib import Path
import subprocess
import tempfile

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
LINK = ROOT / '.build/lk-component-linker/link'
INVENTORY = ROOT / '.build/lk-component-linker/scope-inventory'
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    source = (ROOT / 'experiments/lk-component-linker/scope-fixture.bpf.c').read_text()
    source += '''
__attribute__((noinline)) int conditional(unsigned long value) {
  if (value) lk_scope_open();
  return 0;
}
extern void bpf_rcu_read_lock(void) __attribute__((section(".ksyms")));
extern void bpf_rcu_read_unlock(void) __attribute__((section(".ksyms")));
__attribute__((noinline)) void rcu_open(void) { bpf_rcu_read_lock(); }
SEC("syscall") int rcu_entry(void *ctx) { rcu_open(); bpf_rcu_read_unlock(); return 0; }
'''
    (work/'fixture.c').write_text(source)
    subprocess.run(['clang','-target','bpf','-O2','-g','-emit-llvm','-c',work/'fixture.c','-o',work/'input.bc'],check=True)
    (work/'members').write_text('lk_scope_open\nlk_scope_use\nrcu_open\n')
    subprocess.run([LINK,'--input',work/'input.bc','--members',work/'members',
                    '--entry','lk_scope_entry','--entry','rcu_entry','--scope-joins',work/'joins.tsv',
                    '--layout',work/'layout.tsv','--out',work/'linked.bc','--graph',work/'calls.tsv'],check=True)
    joins = list(csv.DictReader((work/'joins.tsv').open(),delimiter='\t'))
    assert {(r['scope'],r['open_function'],r['close_function']) for r in joins} == {
        ('preempt','lk_scope_open','lk_scope_use'),('rcu','rcu_open','rcu_entry')}
    layout = {r['function']:r for r in csv.DictReader((work/'layout.tsv').open(),delimiter='\t')}
    assert layout['lk_scope_open']['policy']==layout['rcu_open']['policy']=='static'
    assert layout['lk_scope_use']['policy']=='global'
    assert layout['lk_scope_open']['entry_programs']=='1'
    # Scope placement must not synthesize balancing operations or inline bodies.
    ir = subprocess.check_output(['llvm-dis',work/'linked.bc','-o','-'],text=True)
    assert ir.count('call void @bpf_preempt_disable(')==1
    assert ir.count('call void @bpf_preempt_enable(')==1
    assert 'call void @lk_scope_open(' in ir
    (work/'inventory-members').write_text('lk_scope_open\nlk_scope_entry\nconditional\n')
    subprocess.run([INVENTORY,'--input',work/'input.bc','--members',work/'inventory-members',
                    '--effects',work/'effects.tsv','--pairs',work/'pairs.tsv'],check=True)
    effects = {r['function']:r for r in csv.DictReader((work/'effects.tsv').open(),delimiter='\t')}
    assert effects['lk_scope_open']['status']=='caller-held-explicit-effects'
    assert effects['conditional']['status']=='unresolved'
    assert effects['lk_scope_entry']['status']=='balanced-explicit-effects'
print('LK_SCOPES_HOST_PASS cross-function preempt/RCU, static policy, unequal exits unresolved, no synthetic balancing')
