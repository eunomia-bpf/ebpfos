#!/usr/bin/env python3
"""Compare MC CALL user reads with the x86 thunk ABI on random inputs."""
from pathlib import Path
import base64
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CONSTRAINTS = "={ax},={rdx},={rsp},0,i,{rsp},~{dirflag},~{fpsr},~{flags}"


def module():
    functions = []
    for width in (8, 16, 32, 64):
        size = width // 8
        functions.append(f'''
define i64 @lift_read{width}(ptr %p) {{
entry:
  %sp = call i64 @llvm.read_register.i64(metadata !0)
  %v = call {{ ptr, i{width}, i64 }} asm sideeffect
       "call __get_user_nocheck_${{4:c}}", "{CONSTRAINTS}"
       (ptr %p, i64 {size}, i64 %sp)
  %err = extractvalue {{ ptr, i{width}, i64 }} %v, 0
  %val = extractvalue {{ ptr, i{width}, i64 }} %v, 1
  %e = ptrtoint ptr %err to i64
  %wide = zext i{width} %val to i64
  %ret = xor i64 %wide, %e
  ret i64 %ret
}}
'''.replace("%wide = zext i64 %val to i64", "%wide = add i64 %val, 0"))
    return ('target triple = "x86_64-pc-linux-gnu"\n'
            'declare i64 @llvm.read_register.i64(metadata)\n'
            + ''.join(functions) + '\n!0 = !{!"rsp"}\n')


THUNKS = r'''
.text
.macro thunk bytes, insn, dest
.globl __get_user_nocheck_\bytes
__get_user_nocheck_\bytes:
  testq %rax, %rax
  jz 1f
  \insn (%rax), %\dest
  xorl %eax, %eax
  ret
1: xorl %edx, %edx
  movq $-14, %rax
  ret
.endm
thunk 1, movzbq, rdx
thunk 2, movzwq, rdx
thunk 4, movl, edx
thunk 8, movq, rdx
.section .note.GNU-stack,"",@progbits
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern uint64_t native_read8(const void *), native_read32(const void *), native_read64(const void *);
extern uint64_t native_read16(const void *), lift_read16(const void *);
extern uint64_t lift_read8(const void *), lift_read32(const void *), lift_read64(const void *);
uint64_t probe_read_user(void *dst, unsigned size, const void *src) {
  if (!src) return -14;
  memcpy(dst, src, size);
  return 0;
}
int main(void) {
  uint64_t x = 0x49b6e375c12d80afULL;
  for (unsigned i = 0; i < 100000; ++i) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    const void *p = i % 97 ? &x : 0;
    if (native_read8(p) != lift_read8(p) ||
        native_read16(p) != lift_read16(p) ||
        native_read32(p) != lift_read32(p) ||
        native_read64(p) != lift_read64(p)) {
      fprintf(stderr, "user read mismatch at %u\n", i);
      return 1;
    }
  }
  puts("CALL64pcrel32 user read: 100000 native differential inputs per width");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-user-read-") as name:
        out = Path(name)
        source = module()
        (out / "input.ll").write_text(source)
        (out / "native.ll").write_text(source.replace("@lift_read", "@native_read"))
        (out / "table.tsv").write_text("")
        flags = subprocess.check_output(
            ["llvm-config-18", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser", "native"], text=True).split()
        # The parser's MCContext owns symbolic operands. This actual lifter
        # call previously read a freed symbol, despite release builds passing.
        run("g++", "-O1", "-g", "-fsanitize=address", "-fno-omit-frame-pointer",
            ROOT / "tools/componentizer/plan/test_asm_mc_lifetime.cpp",
            "-o", out / "lifetime", *flags)
        run(out / "lifetime", env={**os.environ, "ASAN_OPTIONS": "detect_leaks=0"})
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/x86_ir_pass.cpp",
            "-o", out / "pass.so", *flags, "-Wl,-z,defs")
        run("clang++", ROOT / "tools/componentizer/plan/mc_form_probe.cpp",
            "-o", out / "probe", *flags, "-Wl,-z,defs")
        def encoded(text):
            return base64.b64encode(text.encode()).decode()
        probe_rows = ["\t".join((str(bits), encoded(
            "call __get_user_nocheck_${4:c}"), encoded(CONSTRAINTS),
            encoded(f"{{ ptr, i{bits}, i64 }} (ptr, i64, i64)"), "1", "call"))
            for bits in (8, 16, 32, 64)]
        probe = subprocess.run([str(out / "probe")],
            input="\n".join(probe_rows) + "\n", text=True,
            capture_output=True, check=True)
        if probe.stdout.splitlines() != [
            f"{bits}\tyes\tCALL64pcrel32" for bits in (8, 16, 32, 64)]:
            raise AssertionError("MC preflight did not recognize user reads")
        env = {**os.environ, "P_X86_TABLE": str(out / "table.tsv")}
        run("opt-18", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "input.ll",
            "-o", out / "lifted.ll", env=env)
        lifted = (out / "lifted.ll").read_text()
        if lifted.count("i64 112 to ptr") != 4 or "__get_user_nocheck" in lifted:
            raise AssertionError("MC user-read calls were not all lifted")
        negative = source.replace("__get_user_nocheck_", "__other_call_")
        (out / "negative.ll").write_text(negative)
        run("opt-18", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "negative.ll",
            "-o", out / "negative-out.ll", env=env)
        if (out / "negative-out.ll").read_text().count("__other_call_") != 4:
            raise AssertionError("unrelated MC call was changed")
        run("llc-18", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native.ll", "-o", out / "native.o")
        disassembly = subprocess.check_output(
            ["llvm-objdump-18", "-dr", str(out / "native.o")], text=True)
        for size in (1, 2, 4, 8):
            if "__get_user_nocheck_" + str(size) not in disassembly:
                raise AssertionError("native oracle omitted a user-read thunk")
        (out / "lifted-native.ll").write_text(
            lifted.replace("inttoptr (i64 112 to ptr)", "@probe_read_user")
            + "\ndeclare i64 @probe_read_user(ptr, i32, ptr)\n")
        run("llc-18", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "lifted-native.ll", "-o", out / "lifted.o")
        run("opt-18", "-passes=default<O2>", out / "lifted.ll",
            "-o", out / "optimized.bc")
        run("llc-18", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "optimized.bc", "-o", out / "lifted-bpf.o")
        (out / "getuser.S").write_text(THUNKS)
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", out / "harness.c", out / "getuser.S",
            out / "native.o", out / "lifted.o", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
