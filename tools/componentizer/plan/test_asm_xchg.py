from tests.compiler.ir import nonempty_assembly
from tests.compiler.run_case import case_directory
import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Compare MC-lifted XCHG memory exchanges with native x86 instructions."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define ptr @lift_xchg_ptr(ptr align 8 %p, ptr %n) {
  %old = call ptr asm sideeffect "xchgq ${0:q}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(ptr) %p, ptr %n, ptr elementtype(ptr) %p)
  ret ptr %old
}
define i64 @lift_xchg64(ptr align 8 %p, i64 %n) {
  %old = call i64 asm sideeffect "xchgq ${0:q}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %old
}
define i64 @lift_lock_xchg64(ptr align 8 %p, i64 %n) {
  %old = call i64 asm sideeffect "lock xchgq ${0:q}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %old
}
define i32 @lift_xchg32(ptr align 4 %p, i32 %n) {
  %old = call i32 asm sideeffect "xchgl ${0:k}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret i32 %old
}
'''
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define ptr @wrong_pointee(ptr %p, ptr %n) {
  %old = call ptr asm sideeffect "xchgq ${0:q}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, ptr %n, ptr elementtype(i32) %p)
  ret ptr %old
}
define ptr @different_memory(ptr align 8 %write, ptr align 8 %read, ptr %n) {
  %old = call ptr asm sideeffect "xchgq ${0:q}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(ptr) %write, ptr %n, ptr elementtype(ptr) %read)
  ret ptr %old
}
define ptr @segment_memory(ptr align 8 %p, ptr %n) {
  %old = call ptr asm sideeffect "xchgq ${0:q}, %gs:$1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(ptr) %p, ptr %n, ptr elementtype(ptr) %p)
  ret ptr %old
}
define ptr @section_memory(ptr align 8 %p, ptr %n) {
  %old = call ptr asm sideeffect ".pushsection .smp_locks,\22a\22\0A.popsection\0Axchgq ${0:q}, $1", "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(ptr) %p, ptr %n, ptr elementtype(ptr) %p)
  ret ptr %old
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
typedef void *pointer;
extern void *lift_xchg_ptr(void **, void *), *native_xchg_ptr(void **, void *);
extern uint64_t lift_xchg64(uint64_t *, uint64_t), native_xchg64(uint64_t *, uint64_t);
extern uint64_t lift_lock_xchg64(uint64_t *, uint64_t), native_lock_xchg64(uint64_t *, uint64_t);
extern uint32_t lift_xchg32(uint32_t *, uint32_t), native_xchg32(uint32_t *, uint32_t);
static uint64_t seed = 0x4311c5ec8af376b9ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
#define CHECK(name, type, start, next) do { \
  type a=(start), b=(start); \
  type x=lift_##name(&a,(next)), y=native_##name(&b,(next)); \
  if (a!=b || x!=y) { fprintf(stderr,#name " mismatch at %u: memory %llx/%llx old %llx/%llx\n",i, (unsigned long long)(uintptr_t)a, (unsigned long long)(uintptr_t)b, (unsigned long long)(uintptr_t)x, (unsigned long long)(uintptr_t)y); return 1; } \
} while(0)
int main(void) {
  uint64_t pool[16] = {0};
  for (unsigned i=0; i<100000; ++i) {
    uint64_t initial=random_word(), next=random_word();
    CHECK(xchg_ptr, pointer, &pool[initial & 15], &pool[next & 15]);
    CHECK(xchg64, uint64_t, initial, next);
    CHECK(lock_xchg64, uint64_t, initial, next);
    CHECK(xchg32, uint32_t, (uint32_t)initial, (uint32_t)next);
  }
  puts("XCHG64rm pointer/integer/LOCK and XCHG32rm: 100000 native differential inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with case_directory() as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config-18", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        shutil.copy2(build('plan/x86_ir_pass.cpp', plugin=True), out / 'pass.so')
        (out / "native.ll").write_text(IR.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(IR)
        (out / "table.tsv").write_text("")
        subprocess.run([str(arg) for arg in ('llc-18', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        env = dict(os.environ, P_X86_TABLE=str(out / "table.tsv"))
        subprocess.run([str(arg) for arg in ('opt-18', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lifted.ll')], check=True, env=env)
        lifted = (out / "lifted.ll").read_text()
        if nonempty_assembly(lifted) or lifted.count("atomicrmw volatile xchg") != 4:
            raise RuntimeError("XCHG did not become four atomic exchanges")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        subprocess.run([str(arg) for arg in ('opt-18', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=env)
        if len(nonempty_assembly((out / "negative-lifted.ll").read_text())) != 3:
            raise RuntimeError("a guarded XCHG form was lifted")
        subprocess.run([str(arg) for arg in ('llc-18', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang-18', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
