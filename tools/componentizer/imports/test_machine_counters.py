#!/usr/bin/env python3
"""LLVM 18 regression for per-CPU counter address preservation.

Pass a built machine.cpp plugin. This is a host compiler check; matching-image
stock-verifier outcomes are recorded separately in the BusyBox set report.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

SOURCE = r"""
typedef unsigned long u64;
struct counters { u64 first, second; };
struct counters named __attribute__((section(".data..percpu")));
struct counters *volatile runtime;
void named_field(void) {
  asm volatile("incq %%gs:%0" : "+m" (named.second));
}
void loaded_field(void) {
  struct counters *p = runtime;
  asm volatile("decq %%gs:%0" : "+m" (p->second));
}
void loaded_base(void) {
  struct counters *p = runtime;
  asm volatile("incq %%gs:%0" : "+m" (p->first));
}
void unknown(u64 *p) {
  asm volatile("incq %%gs:%0" : "+m" (*p));
}
void mismatched(void) {
  asm volatile("incq %%gs:%0" : "=m" (named.first) : "m" (named.second));
}
"""


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="machine-counters-") as directory:
        work = pathlib.Path(directory)
        source, original, lowered = (work / name for name in ("input.c", "before.ll", "after.ll"))
        source.write_text(SOURCE)
        subprocess.run(["clang-18", "-target", "x86_64-linux-gnu", "-O1", "-g",
                        "-S", "-emit-llvm", str(source), "-o", str(original)], check=True)
        subprocess.run(["opt-18", "-load-pass-plugin=" + str(plugin),
                        "-passes=u-machine-imports,verify", "-S", str(original),
                        "-o", str(lowered)], check=True)
        ir = lowered.read_text()
        functions = dict(re.findall(r"(?m)^define\b[^\n]*@([\w.]+)\([^\n]*\) [^\n]*\{\n(.*?)^\}",
                                    ir, re.S | re.M))
        for name, operation in (("named_field", "add"), ("loaded_field", "sub"),
                                ("loaded_base", "add")):
            body = functions[name]
            assert "asm sideeffect" not in body, (name, body)
            assert "inttoptr (i64 154 to ptr)" in body, (name, body)
            assert re.search(r"atomicrmw " + operation + r" ptr .*i64 1 seq_cst, align 8", body), body
        for name in ("named_field", "loaded_field"):
            assert "getelementptr %struct.counters" in functions[name], functions[name]
            assert "i32 1" in functions[name], functions[name]
        for name in ("loaded_field", "loaded_base"):
            assert "load volatile ptr, ptr @runtime" in functions[name], functions[name]
        for name in ("unknown", "mismatched"):
            assert "asm sideeffect" in functions[name], (name, functions[name])
            assert "atomicrmw" not in functions[name], (name, functions[name])
        assert re.search(r"@named = external .*section \".ksyms\"", ir), ir
        print("PASS: named and runtime-loaded counters retain base/field addresses; unknown bases and mismatched operands remain unchanged")


if __name__ == "__main__":
    main()
