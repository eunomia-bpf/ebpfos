#!/usr/bin/env python3
"""Differential test for the section-convention pass (U).

The pass rewrites an inline-asm template by stripping metadata-only sections
(`.smp_locks`, `.discard.*`) while keeping the executable text.  This runs the
*original* template and the *pass-processed* template natively in userspace on
the same random memory values and compares the observed effect, so a strip that
drops or reorders an executable instruction is reported with its input.
"""
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/sections/pass.cpp"
FIXTURE = r'''
source_filename = "sections.c"
target triple = "x86_64-unknown-linux-gnu"
define void @lift_lock_dec(ptr %p) {
entry:
  call void asm sideeffect ".pushsection .smp_locks,\22a\22\0A.balign 4\0A.long 671f - .\0A.popsection\0A671:\0A\09lock decl $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
define void @lift_annotated_inc(ptr %p) {
entry:
  call void asm sideeffect "911: .pushsection .discard.annotate_insn, \22M\22, @progbits, 8; .long 911b - ., 1; .popsection\0A\09incl $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
define void @lift_plain_add(ptr %p) {
entry:
  call void asm sideeffect "addl $$7, $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
'''
HARNESS = r'''
#include <stdio.h>
extern void lift_lock_dec(int *), native_lock_dec(int *);
extern void lift_annotated_inc(int *), native_annotated_inc(int *);
extern void lift_plain_add(int *), native_plain_add(int *);
static unsigned long long seed = 0x9e3779b97f4a7c15ULL;
static unsigned long long random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
static int check(const char *name, void (*lifted)(int *), void (*native)(int *)) {
  int in = (int)random_word(), a = in, b = in;
  lifted(&a); native(&b);
  if (a != b) {
    fprintf(stderr, "%s mismatch: in=0x%08x lift=0x%08x native=0x%08x\n",
            name, (unsigned)in, (unsigned)a, (unsigned)b);
    return 1;
  }
  return 0;
}
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    if (check("lock_dec", lift_lock_dec, native_lock_dec)) return 1;
    if (check("annotated_inc", lift_annotated_inc, native_annotated_inc)) return 1;
    if (check("plain_add", lift_plain_add, native_plain_add)) return 1;
  }
  puts("3 section-convention templates x 100000 inputs: match");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="sections-") as folder:
        folder = Path(folder)
        plugin = folder / "sections.so"
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
            text=True).split()
        run("clang++", "-fPIC", "-shared", SOURCE, "-o", plugin,
            *flags, "-Wl,-z,defs")
        (folder / "fixture.ll").write_text(FIXTURE)
        # Native side: the identical template with the function renamed and no
        # pass applied, so any divergence is the pass dropping semantics.
        (folder / "native.ll").write_text(FIXTURE.replace("@lift_", "@native_"))
        lifted = subprocess.check_output([
            "opt", "-load-pass-plugin=" + str(plugin),
            "-passes=u-section-conventions,verify", "-S", str(folder / "fixture.ll"),
            "-o", "-"], text=True)
        (folder / "lifted.ll").write_text(lifted)
        # The pass must strip metadata but keep the executable text.
        assert 'call void asm sideeffect "671: \\0A\\09lock decl $0"' in lifted
        assert 'call void asm sideeffect "911: \\09incl $0"' in lifted
        assert "!u.original.asm" in lifted
        assert lifted.count(".smp_locks") == 1  # saved original metadata only
        assert lifted.count(".discard.annotate_insn") == 1
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "native.ll", "-o", folder / "native.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "lifted.ll", "-o", folder / "lifted.o")
        (folder / "harness.c").write_text(HARNESS)
        run("clang", "-O2", folder / "harness.c", folder / "native.o",
            folder / "lifted.o", "-o", folder / "compare")
        run(folder / "compare")


if __name__ == "__main__":
    main()
