#!/usr/bin/env python3
"""ABI prologues preserve entry allocas; genuinely dynamic allocas stay dynamic."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
IR = '''
target triple = "x86_64-pc-linux-gnu"
define internal i64 @wide(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f) {
entry:
  %scratch = alloca i64
  store volatile i64 %a, ptr %scratch
  %value = load volatile i64, ptr %scratch
  %ab = add i64 %value, %b
  %cd = add i64 %c, %d
  %ef = add i64 %e, %f
  %abcd = add i64 %ab, %cd
  %result = add i64 %abcd, %ef
  ret i64 %result
}
define i64 @entry(i64 %x) {
entry:
  %r = call i64 @wide(i64 %x, i64 1, i64 2, i64 3, i64 4, i64 5)
  ret i64 %r
}
'''
HARNESS = '''
#include <stdint.h>
#include <stdio.h>
extern uint64_t native_entry(uint64_t), entry(uint64_t);
int main(void) {
  uint64_t x = 0x49b6e375c12d80afULL;
  for (unsigned i = 0; i < 100000; ++i) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    if (native_entry(x) != entry(x)) return 1;
  }
  puts("ABI entry allocas: 100000 native differential inputs");
}
'''


def run(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory(prefix="abi-static-alloca-") as temporary:
        out = Path(temporary)
        flags = run("llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes").stdout.split()
        plugin = out / "abi.so"
        run("clang++", "-shared", "-fPIC", ROOT / "tools/componentizer/arena_abi_pass.cpp",
            "-o", plugin, *flags, "-Wl,-z,defs")
        dynamic = IR.replace("%scratch = alloca i64", "%scratch = alloca i64, i64 %a")
        for name, source in (("static", IR), ("dynamic", dynamic)):
            original = out / (name + ".ll")
            lowered = out / (name + "-packed.ll")
            original.write_text(source)
            run("opt", "-load-pass-plugin=" + str(plugin),
                "-passes=ebpfos-pack-defined-abi,verify", "-S", original, "-o", lowered)
            wide = lowered.read_text().split("define internal i64 @wide(", 1)[1].split("\n}", 1)[0]
            first, body = wide.split("br label", 1)
            if name == "static":
                assert "%scratch = alloca i64" in first
                assert "alloca" not in body
            else:
                assert "alloca" not in first
                assert "%scratch = alloca i64, i64" in body
        run("llc", "-mtriple=bpf", "-filetype=obj", out / "static-packed.ll", "-o", out / "packed.o")
        (out / "native.ll").write_text(IR.replace("@entry(", "@native_entry("))
        for name, source in (("native", out / "native.ll"), ("packed", out / "static-packed.ll")):
            run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj", source, "-o", out / (name + "-native.o"))
        (out / "harness.c").write_text(HARNESS)
        run("clang", out / "harness.c", out / "native-native.o", out / "packed-native.o", "-o", out / "compare")
        print(run(out / "compare").stdout.strip())
        print("fixed allocations stay static; dynamic allocations remain in the source body; BPF ELF emitted")


if __name__ == "__main__":
    main()
