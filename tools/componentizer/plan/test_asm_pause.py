#!/usr/bin/env python3
"""MC PAUSE lifting: native random inputs and exclusions for real instructions."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
uint64_t relax(volatile uint64_t *value, uint64_t x, uint64_t y) {
  *value = x;
#ifdef MULTIPLE
  __asm__ volatile("  pause ; pause\n\tpause" ::: "memory");
#else
  __asm__ volatile("pause" ::: "memory");
#endif
  return (*value ^ y) + (x * UINT64_C(6364136223846793005));
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t relax(volatile uint64_t *, uint64_t, uint64_t);
extern uint64_t original(volatile uint64_t *, uint64_t, uint64_t);
int main(void) {
 uint64_t seed = 7;
 for (unsigned i=0;i<100000;++i) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
  uint64_t a=99,b=99;
  uint64_t expected=original(&a,seed,~seed), actual=relax(&b,seed,~seed);
  if (a!=b || expected!=actual) return 1;
 }
 puts("PAUSE_NATIVE_PASS comparisons=100000");
}
'''
NEGATIVE = r'''
define void @fence() {
 call void asm sideeffect "pause; lfence", "~{memory}"()
 ret void
}
define void @section() {
 call void asm sideeffect "pause\0A.pushsection __ex_table\0A.popsection", "~{memory}"()
 ret void
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str,args)),check=True,**kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix='p-pause-') as tmp:
        work=Path(tmp)
        plugin=os.environ.get('P_PAUSE_PLUGIN')
        if not plugin:
            plugin=work/'lifter.so'
            flags=subprocess.check_output(['llvm-config','--cxxflags','--ldflags','--libs',
                                            'core','passes','native','x86asmparser','x86desc','x86info'],text=True).split()
            run('clang++','-shared','-fPIC',ROOT/'tools/componentizer/plan/x86_ir_pass.cpp',
                '-o',plugin,*flags,'-Wl,-z,defs')
        table=work/'table.tsv';table.write_text('')
        env=dict(os.environ,P_X86_TABLE=str(table))
        (work/'source.c').write_text(SOURCE);(work/'harness.c').write_text(HARNESS)
        for options in ([],['-DMULTIPLE']):
            run('clang','-O1','-g',*options,'-emit-llvm','-c',work/'source.c','-o',work/'source.bc')
            run('clang','-O1',*options,'-Drelax=original','-c',work/'source.c','-o',work/'original.o')
            result=run('opt','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                       work/'source.bc','-o',work/'lifted.bc',env=env,capture_output=True,text=True)
            if 'changed=1 unmapped=0' not in result.stderr: raise RuntimeError('PAUSE not lifted')
            run('clang','-O2','-c',work/'lifted.bc','-o',work/'lifted.o')
            run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'lifted.bc','-o',work/'bpf.o')
            run('cc','-O2',work/'harness.c',work/'lifted.o',work/'original.o','-o',work/'compare')
            run(work/'compare')
        (work/'negative.ll').write_text(NEGATIVE)
        result=run('opt','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                   '-disable-output',work/'negative.ll',env=env,capture_output=True,text=True)
        if 'changed=0 unmapped=2' not in result.stderr: raise RuntimeError('instruction/section was swallowed')
        print('PAUSE_PASS comparisons=200000 regressions=2 negative=2')


if __name__ == '__main__':
    main()
