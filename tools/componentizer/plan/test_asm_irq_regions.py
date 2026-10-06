#!/usr/bin/env python3
"""MC IRQ region binding; native builds, host state model and exclusions.

CLI/STI are privileged. The host state model is a diagnostic, not native
execution of those opcodes; live stock-verifier/composition evidence is KVM.
"""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BODY = r'''
target triple = "x86_64-pc-linux-gnu"
declare void @observe()
define i64 @region(ptr %p, i64 %x) {
entry:
 %flags = call i64 asm sideeffect "# __raw_save_flags\0A\09pushf ; pop $0", "=r,~{memory},~{dirflag},~{fpsr},~{flags}"()
 call void asm sideeffect "cli", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 call void @observe()
 %old = load volatile i64, ptr %p
 %next = xor i64 %old, %x
 store volatile i64 %next, ptr %p
 %masked = and i64 %flags, 512
 %off = icmp eq i64 %masked, 0
 br i1 %off, label %done, label %enable
enable:
 call void asm sideeffect "sti", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 br label %done
done:
 ret i64 %next
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
static unsigned enabled, saved, restored;
void bpf_local_irq_save(uint64_t *slot) { *slot=enabled; enabled=0; ++saved; }
void bpf_local_irq_restore(uint64_t *slot) { enabled=*slot; ++restored; }
void observe(void) { if(enabled || saved!=1 || restored) __builtin_trap(); }
extern uint64_t region(uint64_t *,uint64_t);
int main(void) {
 uint64_t s=17;
 for (unsigned i=0;i<100000;++i) {
  s^=s<<13;s^=s>>7;s^=s<<17;
  uint64_t p=~s;
  enabled=i&1;saved=restored=0;
  uint64_t v=region(&p,s);
  if(v!=(~s^s)||p!=v||enabled!=(i&1)||saved!=1||restored!=1)return 1;
 }
 puts("IRQ_STATE_MODEL_PASS comparisons=100000 (host diagnostic)");
}
'''


def run(*args, **kw):
    return subprocess.run(list(map(str, args)), check=True, **kw)


def main():
    with tempfile.TemporaryDirectory(prefix='p-irq-') as tmp:
        work = Path(tmp)
        plugin = os.environ.get('P_IRQ_PLUGIN')
        if not plugin:
            plugin = work/'lifter.so'
            flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags',
                    '--libs','core','passes','mc','mcparser'],text=True).split()
            run('clang++','-shared','-fPIC',ROOT/'tools/componentizer/plan/x86_ir_pass.cpp',
                '-o',plugin,*flags,'-Wl,-z,defs')
        (work/'table.tsv').write_text('')
        env = dict(os.environ,P_X86_TABLE=str(work/'table.tsv'))
        for n, text in enumerate([BODY,
                BODY.replace('pushf ; pop $0','pushfq; popq $0')
                    .replace('"cli"','" # disable\\0A cli "')
                    .replace('"sti"','" sti # enable "'),
                BODY.replace('icmp eq','icmp ne')
                    .replace('br i1 %off, label %done, label %enable',
                             'br i1 %off, label %enable, label %done'),
                BODY.replace('done:\n ret i64 %next',
                             'done:\n %same = phi i64 [%next, %entry], [%next, %enable]\n ret i64 %same')]):
            (work/'input.ll').write_text(text)
            # Compile the actual privileged template; do not execute it on host.
            run('llc','-mtriple=x86_64','-filetype=obj',work/'input.ll','-o',work/'original.o')
            run('opt','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                '-S',work/'input.ll','-o',work/'lifted.ll',env=env)
            lifted=(work/'lifted.ll').read_text()
            assert ' asm ' not in lifted
            assert lifted.count('call void @bpf_local_irq_save(')==1
            assert lifted.count('call void @bpf_local_irq_restore(')==1
            run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'lifted.ll','-o',work/'bpf.o')
            run('llc','-mtriple=x86_64','-filetype=obj',work/'lifted.ll','-o',work/'lifted.o')
            (work/'harness.c').write_text(HARNESS)
            run('cc','-O2',work/'harness.c',work/'lifted.o','-o',work/'model')
            run(work/'model')
        negatives = [
            BODY.replace('ret i64 %next','ret i64 %flags'), # exported flags
            BODY.replace('and i64 %flags, 512','and i64 %flags, 1024'),
            BODY.replace('"cli"','"cli; nop"'),
            BODY.replace('"sti"','"sti; nop"'),
            BODY.replace('"cli"','".pushsection __ex_table\\0Acli\\0A.popsection"'),
            BODY.replace('%old = load volatile i64, ptr %p',
                         '%escape = icmp eq i64 %x, 0\n br i1 %escape, label %early, label %body\n'
                         'early:\n ret i64 0\nbody:\n %old = load volatile i64, ptr %p'),
            BODY.replace('done:\n ret i64 %next',
                         'done:\n %different = phi i64 [1, %entry], [2, %enable]\n ret i64 %different'),
        ]
        for text in negatives:
            (work/'negative.ll').write_text(text)
            run('opt','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                '-S',work/'negative.ll','-o',work/'negative-out.ll',env=env)
            assert '@bpf_local_irq_save' not in (work/'negative-out.ll').read_text()
        print('IRQ_REGIONS_PASS forms=4 model=400000 exclusions=7; privileged native execution not claimed')


if __name__ == '__main__':
    main()
