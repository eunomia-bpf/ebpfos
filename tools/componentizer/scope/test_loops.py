#!/usr/bin/env python3
"""Complete loop forests must support the experimental E declaration."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse
import csv
import json
from pathlib import Path
import subprocess

SOURCE = '''
struct node {struct node *next,*alternate; unsigned value;};
void observed(volatile unsigned *p){while(*p){}}
__attribute__((btf_decl_tag("source:kept"))) void kept(volatile unsigned *p __attribute__((btf_decl_tag("arg:untrusted")))){while(*p){}}
void atomic_read(unsigned *p){while(__atomic_load_n(p,2)){}}
void retry(unsigned *p){unsigned old=0;while(!__atomic_compare_exchange_n(p,&old,1,0,5,5)){}}
unsigned walk(struct node *p){unsigned n=0;while(p){++n;p=p->next;}return n;}
unsigned joined_walk(struct node *p,unsigned which){unsigned n=0;while(p){++n;p=which?p->next:p->alternate;}return n;}
unsigned stalled_walk(struct node *p,unsigned which){unsigned n=0;while(p){++n;p=which?p->next:p;}return n;}
unsigned unrelated_walk(struct node *p,struct node *q,unsigned which){unsigned n=0;while(p){++n;p=which?p->next:q->next;}return n;}
unsigned opaque_walk(struct node *p,unsigned which){extern struct node *next_node(struct node *);unsigned n=0;while(p){++n;p=which?p->next:next_node(p);}return n;}
unsigned finite(unsigned *p){unsigned n=0;for(unsigned i=0;i<8;++i)n+=p[i];return n;}
unsigned counter(unsigned n){unsigned x=0;while(n--)x+=n;return x;}
void ordinary(unsigned *p){while(*p){}}
void forever(void){for(;;)__asm__ volatile("pause");}
void mixed_unknown(volatile unsigned *p,unsigned n){while(*p){};while(n--)__asm__ volatile("pause");}
unsigned mixed_finite(volatile unsigned *p,unsigned *q){while(*p){};unsigned n=0;for(unsigned i=0;i<8;++i)n+=q[i];return n;}
void opaque(volatile unsigned *p){extern unsigned native(void);while(native()){} (void)p;}
void assembly_exit(void){unsigned x;do {__asm__ volatile("" : "=r"(x));}while(x);}
unsigned asm_retry32(unsigned *p){unsigned old=0;for(;;){unsigned expected=old;__asm__ volatile("lock; cmpxchgl %2,%1":"+a"(old),"+m"(*p):"r"(1):"memory","cc");if(old==expected)return old;}}
unsigned long asm_retry64(unsigned long *p){unsigned long old=0;for(;;){unsigned long expected=old;__asm__ volatile("lock; cmpxchgq %2,%1":"+a"(old),"+m"(*p):"r"(1UL):"memory","cc");if(old==expected)return old;}}
void asm_flag_retry(unsigned *p){unsigned old=0;for(;;){_Bool success;__asm__ volatile("lock; cmpxchgl %3,%2":"=@ccz"(success),"+a"(old),"+m"(*p):"r"(1):"memory");if(success)return;}}
void asm_xadd32(unsigned *p){unsigned old;do{old=1;__asm__ volatile("lock; xaddl %0,%1":"+r"(old),"+m"(*p)::"memory","cc");}while(old);}
void asm_local_retry(unsigned *p){unsigned old=0;for(;;){unsigned expected=old;__asm__ volatile("cmpxchgl %2,%1":"+a"(old),"+m"(*p):"r"(1):"memory","cc");if(old==expected)return;}}
void asm_local_xadd(unsigned *p){unsigned old;do{old=1;__asm__ volatile("xaddl %0,%1":"+r"(old),"+m"(*p)::"memory","cc");}while(old);}
void asm_multi_retry(unsigned *p){unsigned old=0;for(;;){unsigned expected=old;__asm__ volatile("lock; cmpxchgl %2,%1; xorl %%eax,%%eax":"+a"(old),"+m"(*p):"r"(1):"memory","cc");if(old==expected)return;}}
void asm_narrow_retry(unsigned short *p){unsigned short old=0;for(;;){unsigned short expected=old;__asm__ volatile("lock; cmpxchgw %2,%1":"+a"(old),"+m"(*p):"r"((unsigned short)1):"memory","cc");if(old==expected)return;}}
void asm_gs_retry(unsigned *p){unsigned old=0;for(;;){unsigned expected=old;__asm__ volatile("lock; cmpxchgl %2,%%gs:%1":"+a"(old),"+m"(*p):"r"(1):"memory","cc");if(old==expected)return;}}
void asm_unrelated_atomic(unsigned *p,unsigned *n){while(*n){unsigned old=0;__asm__ volatile("lock; cmpxchgl %2,%1":"+a"(old),"+m"(*p):"r"(1):"memory","cc");}}
void assembly_branch_exit(void){again:__asm__ goto("" : : : : done);goto again;done:;}
void mixed_exit_loops(volatile unsigned *p,unsigned n){while(*p){unsigned x;__asm__ volatile("" : "=r"(x));if(x)break;}while(n--)__asm__ volatile("pause");}
__attribute__((btf_decl_tag("loop:other"))) void explicit_contract(volatile unsigned *p){while(*p){}}
void irreducible(volatile unsigned *p,unsigned x){if(x)goto a;goto b;a:if(*p)goto b;return;b:if(*p)goto a;}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        argv = list(map(str, argv)); result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
    run = partial(run_logged, commands=commands, record_output=True, rc_key='exit', text=True)

    (out / 'source.c').write_text(SOURCE)
    run(['clang-18', '-g', '-O1', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'frontend.bc'], record=out / 'commands.json')
    run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', out / 'frontend.bc', '-o', out / 'source.bc'], record=out / 'commands.json')
    for mode in ['inventory', 'E']:
        run([args.tool.resolve(), '--input', out / 'source.bc', '--mode', mode, '--original', out / 'source.bc', '--report', out / (mode + '.jsonl'), '--output', out / (mode + '.bc')], record=out / 'commands.json')
    data = {r['function']: r for r in map(json.loads, (out / 'E.jsonl').read_text().splitlines())}
    expected = {'observed': True, 'kept': True, 'atomic_read': True, 'retry': True, 'walk': True,
                'joined_walk': True, 'stalled_walk': False, 'unrelated_walk': False, 'opaque_walk': False,
                'finite': False, 'counter': False, 'ordinary': False, 'forever': False,
                'mixed_unknown': False, 'mixed_finite': True, 'opaque': False,
                'assembly_exit': False, 'assembly_branch_exit': False,
                'asm_retry32': True, 'asm_retry64': True, 'asm_flag_retry': True,
                'asm_xadd32': True, 'asm_local_retry': False, 'asm_local_xadd': False,
                'asm_multi_retry': False, 'asm_narrow_retry': False, 'asm_gs_retry': False,
                'asm_unrelated_atomic': False,
                'mixed_exit_loops': False,
                'explicit_contract': False, 'irreducible': False}
    rows = []
    for name, selected in expected.items():
        assert data[name]['E_declared'] == selected, (name, data[name])
        assert data[name]['E_present'] == selected, (name, data[name])
        assert data[name]['instructions_unchanged']
        rows.append(dict(case=name,expected_E=int(selected),passed=1))
    assert data['irreducible']['irreducible']
    for name in ['asm_retry32', 'asm_retry64', 'asm_flag_retry', 'asm_xadd32']:
        assert data[name]['assembly_atomic_loops'] == 1, data[name]
        assert data[name]['atomic'] == 1, data[name]
    assert data['asm_unrelated_atomic']['assembly_atomic_loops'] == 0
    assert data['opaque']['call_exit_loops'] == 1
    assert data['opaque']['assembly_exit_loops'] == 0
    assert data['opaque']['unknown_call_exit_loops'] == 1
    for name in ['assembly_exit', 'assembly_branch_exit']:
        assert data[name]['call_exit_loops'] == 1, data[name]
        assert data[name]['assembly_exit_loops'] == 1, data[name]
        assert data[name]['unknown_assembly_exit_loops'] == 1, data[name]
    rows.append(dict(case='opaque_and_assembly_exits_remain_unqualified',expected_E=0,passed=1))
    assert data['mixed_exit_loops']['assembly_exit_loops'] == 1
    assert data['mixed_exit_loops']['unknown_assembly_exit_loops'] == 0
    rows.append(dict(case='known_loop_exit_does_not_explain_another_unknown_loop',expected_E=0,passed=1))
    run(['llvm-dis-18', out / 'E.bc', '-o', out / 'E.ll'], record=out / 'commands.json')
    text = (out / 'E.ll').read_text()
    assert 'btf_decl_tag", !"source:kept"' in text
    assert 'btf_decl_tag", !"arg:untrusted"' in text
    rows.append(dict(case='other_function_and_argument_tags_preserved',expected_E=1,passed=1))
    run([args.tool.resolve(), '--input', out / 'E.bc', '--mode', 'E', '--original', out / 'source.bc', '--report', out / 'repeated.jsonl', '--output', out / 'repeated.bc'], record=out / 'commands.json')
    assert not any(r['E_declared'] for r in map(json.loads, (out / 'repeated.jsonl').read_text().splitlines()))
    repeated = {r['function']: r for r in map(json.loads, (out / 'repeated.jsonl').read_text().splitlines())}
    assert all(repeated[name]['E_present'] == selected for name, selected in expected.items())
    rows.append(dict(case='no_duplicate_or_replaced_contract',expected_E=0,passed=1))
    run(['opt-18', '-passes=strip', out / 'source.bc', '-o', out / 'no-debug.bc'], record=out / 'commands.json')
    run([args.tool.resolve(), '--input', out / 'no-debug.bc', '--mode', 'E', '--original', out / 'no-debug.bc', '--report', out / 'no-debug.jsonl', '--output', out / 'no-debug-E.bc'], record=out / 'commands.json')
    assert not any(r['E_declared'] for r in map(json.loads, (out / 'no-debug.jsonl').read_text().splitlines()))
    rows.append(dict(case='no_debug_no_declaration',expected_E=0,passed=1))
    run([args.tool.resolve(), '--input', out / 'source.bc', '--mode', 'inventory', '--report', out / 'unbound-inventory.jsonl'], record=out / 'commands.json')
    assert not any(r['native_progress_preserved'] or r['E_declared']
                   for r in map(json.loads, (out / 'unbound-inventory.jsonl').read_text().splitlines()))
    rows.append(dict(case='inventory_without_original_claims_no_progress',expected_E=0,passed=1))
    with (out / 'results.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=True, kvm_runs=0)))
