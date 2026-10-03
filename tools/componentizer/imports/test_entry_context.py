#!/usr/bin/env python3
"""Check caller-context lowering and conservative refusal using LLVM 18.

Pass a built entry_context.cpp plugin as the only argument. This host compiler
regression is not an execution or verifier-admission test.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

SOURCE = r"""
extern void bpf_preempt_disable(void), bpf_preempt_enable(void);
#define FN __attribute__((noinline))
FN void consumes(void) { bpf_preempt_enable(); }
FN void produces(void) { bpf_preempt_disable(); }
FN void balanced(void) { bpf_preempt_disable(); bpf_preempt_enable(); }
FN void nested(void) { consumes(); consumes(); }
FN void mixed(int x) { if (x) bpf_preempt_disable(); }
FN int keyed(int x) {
  bpf_preempt_disable();
  if (!x) { bpf_preempt_enable(); return 0; }
  return 1;
}
FN void repeated(int n) { for (int i = 0; i < n; i++) bpf_preempt_disable(); }
FN void callback(void (*fn)(void)) { fn(); }
int f_probe_entry(int n, void (*fn)(void)) {
  consumes(); produces(); balanced(); nested(); mixed(n); repeated(n);
  callback(fn); return keyed(n);
}
"""


def functions(ir):
    return dict(re.findall(r"(?m)^define\b[^\n]*@([\w.]+)\([^\n]*\) [^\n]*\{\n(.*?)^\}",
                           ir, re.S | re.M))


def instructions(body):
    # Serialization can reorder predecessor comments and renumber metadata.
    body = re.sub(r";[^\n]*", "", body)
    return re.sub(r"!\d+\b", "!metadata", body)


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="entry-context-") as directory:
        work = pathlib.Path(directory)
        source, original, lowered = (work / name for name in ("input.c", "before.ll", "after.ll"))
        source.write_text(SOURCE)
        subprocess.run(["clang-18", "-target", "bpf", "-O1", "-g", "-S", "-emit-llvm",
                        str(source), "-o", str(original)], check=True)
        subprocess.run(["opt-18", "-load-pass-plugin=" + str(plugin),
                        "-passes=u-entry-context,verify", "-S", str(original),
                        "-o", str(lowered)], check=True)
        before, after = functions(original.read_text()), functions(lowered.read_text())
        assert set(before) == set(after)
        for name in before.keys() - {"f_probe_entry"}:
            assert instructions(before[name]) == instructions(after[name]), "source callee changed: " + name
        calls = re.findall(r"\bcall\b[^\n]*@([\w.]+)\(", after["f_probe_entry"])
        calls = [name for name in calls if not name.startswith("llvm.")]
        assert calls == [
            "bpf_preempt_disable", "consumes", "produces", "bpf_preempt_enable",
            "balanced", "bpf_preempt_disable", "bpf_preempt_disable", "nested",
            "mixed", "repeated", "callback", "keyed", "bpf_preempt_enable",
        ], calls
        assert re.search(r"icmp eq i32 [^\n]+, 1", after["f_probe_entry"])
        print("PASS: uniform and return-keyed context; ambiguous paths, loops and callbacks unchanged; all source bodies preserved")


if __name__ == "__main__":
    main()
