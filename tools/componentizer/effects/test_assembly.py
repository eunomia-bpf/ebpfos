#!/usr/bin/env python3
"""MC footprints plus exact assembly contracts; no execution or bounds claim."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

PREFIX = 'struct state {unsigned long value,other;};\n'


def body(text):
    return PREFIX+'int entry(struct state *p,unsigned long x,unsigned long y){'+text+'return 1;}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args();out = args.out.resolve();out.mkdir(parents=True, exist_ok=True)
    reports, rows, commands = {}, [], []

    def run(label, argv, data=None):
        argv = list(map(str, argv));p = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode();return p.stdout

    barrier = body('asm volatile("":::"memory");p->value=x&7;')
    registers = body('unsigned long n;asm("bsrq %1,%0":"=r"(n):"r"(x));p->value=n;')
    write = body('asm volatile("movq %1,%0":"=m"(p->value):"r"(x):"memory");')
    atomic = body('asm volatile("lock; xaddq %0,%1":"+r"(x),"+m"(p->value)::"memory","cc");')
    read = body('unsigned long n;asm volatile("movq %1,%0":"=r"(n):"m"(p->value));p->other=n;')
    references = '''struct node {unsigned refs;};struct state {unsigned index;struct node *slots[8];};
__attribute__((noinline)) static void get_ref(struct node *p){__atomic_fetch_add(&p->refs,1,0);}
__attribute__((noinline)) static void put_ref(struct node *p){__atomic_fetch_sub(&p->refs,1,0);}
int entry(struct state *p,unsigned x){unsigned n;p->index=x&7;
asm volatile("movl %1,%0":"=r"(n):"m"(p->index));
get_ref(p->slots[n^(x&7)]);put_ref(p->slots[0]);return 1;}'''
    cases = [
        ('barrier', 'barrier', barrier, True, True),
        ('barrier-location', 'barrier', '\n/* moved */\n'+barrier, True, True),
        ('barrier-narrow-after', 'barrier', barrier.replace('x&7', 'x&3'), True, True),
        ('barrier-removed', 'barrier', barrier.replace('asm volatile("":::"memory");', ''), False, True),
        ('barrier-clobber', 'barrier', barrier.replace(':::"memory"', ':::"memory","cc"'), False, True),
        ('registers', 'registers', registers, True, True),
        ('register-opcode', 'registers', registers.replace('bsrq', 'bsfq'), False, True),
        ('register-input', 'registers', registers.replace('"r"(x)', '"r"(y)'), False, True),
        ('write', 'write', write, True, True),
        ('write-field', 'write', write.replace('p->value', 'p->other'), False, True),
        ('write-input', 'write', write.replace('"r"(x)', '"r"(y)'), False, True),
        ('write-width', 'write', write.replace('movq %1', 'movl %k1'), False, True),
        ('write-outside', 'write', write.replace('p->value', '((unsigned long *)p)[2]'), False, False),
        ('atomic', 'atomic', atomic, True, True),
        ('atomic-unlocked', 'atomic', atomic.replace('lock; ', ''), False, True),
        ('atomic-field', 'atomic', atomic.replace('p->value', 'p->other'), False, True),
        ('read', 'read', read, True, True),
        ('read-field', 'read', read.replace('"m"(p->value)', '"m"(p->other)'), False, True),
        ('trap', 'trap', body('asm volatile("ud2");'), True, True),
        ('pause', 'pause', body('asm volatile("pause":::"memory");'), True, True),
        ('state', 'state', body('asm volatile("cli":::"memory");'), True, True),
        ('state-change', 'state', body('asm volatile("sti":::"memory");'), False, True),
        ('assembly-loop', 'assembly-loop', body('asm volatile("1: pause; jmp 1b":::"memory");'), True, True),
        ('unbound-read', 'unbound-read', body('asm volatile("movq (%%rax),%%rax":::"rax","memory");'), False, False),
        ('unbound-write', 'unbound-write', body('asm volatile("movq %%rax,(%%rbx)":::"memory");'), False, False),
        ('opaque-call', 'opaque-call', body('asm volatile("call external_target":::"memory");'), False, False),
        ('implicit-copy', 'implicit-copy', body('asm volatile("rep movsb":::"memory");'), False, False),
        ('truncated-bytes', 'truncated-bytes', body('asm volatile(".byte 0xff":::"memory");'), False, False),
        ('dynamic-bit', 'dynamic-bit', body('asm volatile("btsq %1,%0":"+m"(p->value):"r"(x):"memory","cc");'), False, False),
        ('stack-scratch', 'stack-scratch', body('asm volatile("lock; addl $0,-4(%%rsp)":::"memory","cc");'), False, False),
        ('no-red-zone-stack', 'no-red-zone-stack', body('asm volatile("lock; addl $0,-4(%%rsp)":::"memory","cc");'), True, True),
        ('no-red-zone-explicit-stack', 'no-red-zone-explicit-stack', body('register unsigned long sp asm("rsp")=x;asm volatile("lock; addl $0,-4(%%rsp)"::"r"(sp):"memory","cc");'), False, False),
        ('references', 'references', references, True, True),
        ('references-narrow', 'references', references.replace('p->index=x&7', 'p->index=x&3'), False, True),
    ]
    for name, family, code, allowed, complete in cases:
        work = out/name;work.mkdir(exist_ok=True);source = work/'source.c';source.write_text(code)
        run(name+'-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
            '-disable-llvm-passes', *(['-mno-red-zone'] if name.startswith('no-red-zone-') else []),
            '-emit-llvm', '-c', source, '-o', work/'frontend.bc'])
        run(name+'-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', work/'frontend.bc', '-o', work/'source.bc'])
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            run(name+'-'+side, [reader.resolve(), '--input', work/'source.bc', '--function', 'entry',
                '--shared-state', '--linux-primitives', '--output', work/(side+'.json')])
        effect = json.loads((work/'after.json').read_text());prior = json.loads((work/'before.json').read_text())
        reports.setdefault(family, effect)
        result = compare(reports[family], effect);own = compare(effect, effect)
        host = json.loads(run(name+'-host', [args.host.resolve()], json.dumps(dict(old=reports[family], new=effect))))
        assert result['allowed'] == host['allowed'] == allowed, (name, result, host)
        assert effect['complete'] == own['allowed'] == complete, (name, effect['unresolved'])
        rows.append(dict(case=name, before_complete=int(prior['complete']), complete=int(complete),
                         allowed=int(allowed), self_allowed=int(own['allowed']), reason=result['reason'], kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
