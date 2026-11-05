from tests.compiler.ir import nonempty_assembly
from tests.compiler.run_case import case_directory
import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Check parsed XADD old-value and memory results against native x86."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @lift_xadd64(ptr align 8 %p, i64 %n) {
  %old = call i64 asm sideeffect " xaddq $0, $1", "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %old
}
define i64 @lift_lock_xadd64(ptr align 8 %p, i64 %n) {
  %old = call i64 asm sideeffect "lock xaddq $0, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %old
}
define i32 @lift_xadd32(ptr align 4 %p, i32 %n) {
  %old = call i32 asm sideeffect "xaddl $0, $1", "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret i32 %old
}
define i32 @lift_lock_xadd32(ptr align 4 %p, i32 %n) {
  %old = call i32 asm sideeffect "lock xaddl $0, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret i32 %old
}
'''
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @different_memory(ptr %write, ptr %read, i64 %n) {
  %old = call i64 asm sideeffect "xaddq $0, $1", "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %write, i64 %n, ptr elementtype(i64) %read)
  ret i64 %old
}
define i64 @segment_memory(ptr %p, i64 %n) {
  %old = call i64 asm sideeffect "xaddq $0, %gs:$1", "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %old
}
define i64 @section_memory(ptr %p, i64 %n) {
  %old = call i64 asm sideeffect ".pushsection .smp_locks,\22a\22\0A.popsection\0Axaddq $0, $1", "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %old
}
'''
HARNESS = r'''
#include <stdio.h>
typedef unsigned long long u64;
typedef unsigned u32;
extern u64 lift_xadd64(u64 *, u64), native_xadd64(u64 *, u64);
extern u64 lift_lock_xadd64(u64 *, u64), native_lock_xadd64(u64 *, u64);
extern u32 lift_xadd32(u32 *, u32), native_xadd32(u32 *, u32);
extern u32 lift_lock_xadd32(u32 *, u32), native_lock_xadd32(u32 *, u32);
static u64 seed = 0x38fa746d15c023abULL;
static u64 random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
#define CHECK64(name) do { u64 a=initial,b=initial; \
  u64 x=lift_##name(&a,delta),y=native_##name(&b,delta); \
  if(a!=b || x!=y) { fprintf(stderr,#name" mismatch at %u\n",i); return 1; } } while(0)
#define CHECK32(name) do { u32 a=(u32)initial,b=(u32)initial; \
  u32 x=lift_##name(&a,(u32)delta),y=native_##name(&b,(u32)delta); \
  if(a!=b || x!=y) { fprintf(stderr,#name" mismatch at %u\n",i); return 1; } } while(0)
int main(void) {
  for (unsigned i=0; i<100000; ++i) {
    u64 initial=random_word(), delta=random_word();
    CHECK64(xadd64); CHECK64(lock_xadd64);
    CHECK32(xadd32); CHECK32(lock_xadd32);
  }
  puts("XADD32rm/XADD64rm locked and unlocked: 100000 native differential inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with case_directory() as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        shutil.copy2(build('plan/x86_ir_pass.cpp', plugin=True), out / 'pass.so')
        (out / "native.ll").write_text(IR.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(IR)
        (out / "table.tsv").write_text("")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        # Without the unlocked descriptor, preserve those source effects as
        # explicit unbound assembly. A LOCK atomic is not an unlocked XADD.
        text = (out / "lifted.ll").read_text()
        if len(nonempty_assembly(text)) != 2 or text.count("atomicrmw volatile add") != 2:
            raise RuntimeError("LOCK distinction or unbound local XADD was lost")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        if len(nonempty_assembly((out / "negative-lifted.ll").read_text())) != 3:
            raise RuntimeError("a guarded XADD form was lifted")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llvm-extract', '--func=lift_lock_xadd32', '--func=lift_lock_xadd64', out / 'lifted.ll', '-o', out / 'locked.bc')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'locked.bc', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
