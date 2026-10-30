import shutil
from tests.toolchain import build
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
# One saved IF test reaches two mutually exclusive restore sites. LLVM can
# share its mask/comparison across the guards or duplicate them per exit.
MULTI = r'''
target triple = "x86_64-pc-linux-gnu"
declare void @observe()
define i64 @region(ptr %p, i64 %x) {
entry:
 %flags = call i64 asm sideeffect "pushfq; popq $0", "=r,~{memory},~{dirflag},~{fpsr},~{flags}"()
 call void asm sideeffect "cli", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 call void @observe()
 %old = load volatile i64, ptr %p
 %next = xor i64 %old, %x
 store volatile i64 %next, ptr %p
 %masked = and i64 %flags, 512
 %off = icmp eq i64 %masked, 0
 %path = and i64 %x, 1
 %left = icmp eq i64 %path, 0
 br i1 %left, label %restore.left, label %restore.right
restore.left:
 br i1 %off, label %done, label %enable.left
enable.left:
 call void asm sideeffect "sti", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 br label %done
restore.right:
 br i1 %off, label %done, label %enable.right
enable.right:
 call void asm sideeffect "sti", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 br label %done
done:
 ret i64 %next
}
'''
EFFECTFUL = MULTI.replace('declare void @observe()',
    'declare void @observe()\ndeclare void @conditional_effect()').replace(
    ' call void asm sideeffect "sti"',
    ' call void @conditional_effect()\n call void asm sideeffect "sti"')
CFG = EFFECTFUL.replace('enable.left:\n call void @conditional_effect()',
    'enable.left:\n %kind = and i64 %x, 2\n %special = icmp eq i64 %kind, 0\n'
    ' br i1 %special, label %effect.left, label %effect.right\n'
    'effect.left:\n call void @conditional_effect()\n br label %enable.finish\n'
    'effect.right:\n call void @conditional_effect()\n br label %enable.finish\n'
    'enable.finish:')
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
static unsigned enabled, saved, restored, effects, initial;
uint64_t saved_flags(void) { if(saved || restored) __builtin_trap(); return enabled ? 512 : 0; }
void conditional_effect(void) { if(enabled || saved != 1 || restored) __builtin_trap(); ++effects; }
void bpf_local_irq_save(uint64_t *slot) { *slot=enabled; enabled=0; ++saved; }
void bpf_local_irq_restore(uint64_t *slot) { enabled=*slot; ++restored; }
void observe(void) { if(enabled || saved!=1 || restored) __builtin_trap(); }
extern uint64_t region(uint64_t *,uint64_t);
int main(void) {
 uint64_t s=17;
 for (unsigned i=0;i<100000;++i) {
  s^=s<<13;s^=s>>7;s^=s<<17;
  uint64_t p=~s;
  enabled=initial=i&1;saved=restored=effects=0;
  uint64_t v=region(&p,s);
  if(v!=(~s^s)||p!=v||enabled!=(i&1)||saved!=1||restored!=1||effects!=(EXPECT_EFFECTS ? initial : 0))return 1;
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
            shutil.copy2(build('plan/x86_ir_pass.cpp', plugin=True), plugin)
        (work/'table.tsv').write_text('')
        env = dict(os.environ,P_X86_TABLE=str(work/'table.tsv'))
        forms = [BODY,
                BODY.replace('pushf ; pop $0','pushfq; popq $0')
                    .replace('"cli"','" # disable\\0A cli "')
                    .replace('"sti"','" sti # enable "'),
                BODY.replace('icmp eq','icmp ne')
                    .replace('br i1 %off, label %done, label %enable',
                             'br i1 %off, label %enable, label %done'),
                BODY.replace('done:\n ret i64 %next',
                             'done:\n %same = phi i64 [%next, %entry], [%next, %enable]\n ret i64 %same'),
                MULTI,
                MULTI.replace('restore.right:\n br i1 %off',
                    'restore.right:\n %masked.right = and i64 %flags, 512\n'
                    ' %off.right = icmp eq i64 %masked.right, 0\n br i1 %off.right'), EFFECTFUL, CFG]
        flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags',
                    '--libs','core','irreader'],text=True).split()
        run('clang++',ROOT/'tools/componentizer/plan/test_asm_irq_flags.cpp',
            '-o',work/'mock-flags',*flags)
        for n, text in enumerate(forms):
            (work/'input.ll').write_text(text)
            # Compile the actual privileged template; do not execute it on host.
            run('llc','-mtriple=x86_64','-filetype=obj',work/'input.ll','-o',work/'original.o')
            run('opt','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                '-S',work/'input.ll','-o',work/'lifted.ll',
                env={**env, **({'P_X86_KOP_PUSHF64_BTF_ID': '128'} if n >= 6 else {})})
            lifted=(work/'lifted.ll').read_text()
            assert (' asm ' in lifted)==(n >= 6)
            assert lifted.count('call void @bpf_local_irq_save(')==1
            assert lifted.count('call void @bpf_local_irq_restore(')==(4 if n >= 6 else 2 if n >= 4 else 1)
            run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'lifted.ll','-o',work/'bpf.o')
            if n >= 6:
                run(work/'mock-flags',work/'lifted.ll',work/'model.ll')
            else:
                (work/'model.ll').write_text(lifted)
            run('llc','-mtriple=x86_64','-filetype=obj',work/'model.ll','-o',work/'lifted.o')
            (work/'harness.c').write_text(HARNESS.replace('EXPECT_EFFECTS',str(int(n >= 6))))
            run('cc','-O2',work/'harness.c',work/'lifted.o','-o',work/'model')
            run(work/'model')
        negatives = [
            BODY.replace('ret i64 %next','ret i64 %flags'), # exported flags
            BODY.replace('and i64 %flags, 512','and i64 %flags, 1024'),
            # Data bytes are executable effects, not a flags-only snapshot.
            BODY.replace('pushf ; pop $0','pushf ; pop $0; .byte 0xfa'),
            BODY.replace('"cli"','"cli; nop"'),
            BODY.replace('"sti"','"sti; nop"'),
            BODY.replace('"cli"','".pushsection __ex_table\\0Acli\\0A.popsection"'),
            BODY.replace('%old = load volatile i64, ptr %p',
                         '%escape = icmp eq i64 %x, 0\n br i1 %escape, label %early, label %body\n'
                         'early:\n ret i64 0\nbody:\n %old = load volatile i64, ptr %p'),
            BODY.replace('done:\n ret i64 %next',
                         'done:\n %different = phi i64 [1, %entry], [2, %enable]\n ret i64 %different'),
            MULTI.replace('label %restore.left, label %restore.right',
                          'label %restore.left, label %done'), # unclosed exit
            MULTI.replace('ret i64 %next','ret i64 %flags'), # exported flags
            # Both guards on one path would consume the same token twice.
            MULTI.replace('restore.left:\n br i1 %off, label %done, label %enable.left',
                          'restore.left:\n br i1 %off, label %restore.right, label %enable.left')
                 .replace('enable.left:\n call void asm sideeffect "sti", "~{memory},~{dirflag},~{fpsr},~{flags}"()\n br label %done',
                          'enable.left:\n call void asm sideeffect "sti", "~{memory},~{dirflag},~{fpsr},~{flags}"()\n br label %restore.right'),
            EFFECTFUL, # conditional effects need an image-bound IF read
            # The enabled path may not bypass its STI or leave the region.
            CFG.replace('br label %enable.finish', 'br label %done'),
        ]
        for text in negatives:
            (work/'negative.ll').write_text(text)
            run('opt','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                '-S',work/'negative.ll','-o',work/'negative-out.ll',
                env={**env, **({'P_X86_KOP_PUSHF64_BTF_ID':'128'}
                    if text is negatives[-1] else {})})
            assert '@bpf_local_irq_save' not in (work/'negative-out.ll').read_text()
        print('IRQ_REGIONS_PASS; privileged native execution not claimed')
