#!/usr/bin/env python3
"""Host layout checks for opaque leaves; stock admission requires KVM."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + """
define i32 @target(ptr %object) {
  %a = load ptr, ptr %object, align 8
  %b.slot = getelementptr i8, ptr %object, i64 8
  %b = load ptr, ptr %b.slot, align 8
  %c.slot = getelementptr i8, ptr %object, i64 16
  %c = load ptr, ptr %c.slot, align 8
  %child.slot = getelementptr i8, ptr %object, i64 24
  %child = load ptr, ptr %child.slot, align 8
  %value = load i32, ptr %child, align 4
  %equal = icmp eq ptr %a, %b
  %null = icmp eq ptr %c, null
  %both = and i1 %equal, %null
  %result = select i1 %both, i32 %value, i32 0
  ret i32 %result
}
define i32 @f_probe_entry() {
  %value = call i32 @target(ptr null)
  ret i32 %value
}
"""

NESTED = SOURCE.replace(
    "  %value = load i32, ptr %child, align 4",
    "  %grand = load ptr, ptr %child, align 8\n"
    "  %value = load i32, ptr %grand, align 4",
)

WIDE = SOURCE.replace(
    "  %value = load i32, ptr %child, align 4",
    "  %counter = getelementptr i8, ptr %object, i64 720\n"
    "  %value = load i32, ptr %counter, align 4",
)


def main():
    plugin = Path(sys.argv[1]).resolve()
    cases = {
        "fits": (SOURCE, 16, 1, 4),
        "tight": (SOURCE, 2, 1, 1),
        "nested": (NESTED, 3, 2, 2),
        "opaque-only-wide": (WIDE, 16, 0, 0),
        "real-keys-exhausted": (NESTED, 2, 0, 0),
        "no-child-key": (SOURCE, 1, 0, 0),
        "oversized": (SOURCE.replace("ptr %object, i64 24", "ptr %object, i64 512"), 16, 0, 0),
    }
    with tempfile.TemporaryDirectory(prefix="root-opaque-leaf-") as directory:
        work = Path(directory)
        for name, (ir, entries, objects, fields) in cases.items():
            before, after = work / (name + ".ll"), work / (name + "-after.ll")
            before.write_text(ir)
            env = dict(os.environ, P_ROOT_TARGET="target", P_ROOT_ARG_INDEX="all-bounded",
                       P_ROOT_BYTES="4096", P_ROOT_ENTRIES=str(entries), P_ROOT_INTERNALIZE_TARGET="0",
                       P_ROOT_POINTER_FIELDS="1", P_ROOT_POINTER_GRAPH="1", P_ROOT_GRAPH_ARGUMENTS="1")
            subprocess.run(["opt-18", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-entry-root,verify", "-S", str(before), "-o", str(after)],
                           env=env, check=True, capture_output=True)
            original, rewritten = bodies(ir), bodies(after.read_text())
            assert instructions(original["target"]) == instructions(rewritten["target"]), name
            entry = rewritten["f_probe_entry"]
            assert entry.count("alloca [") == objects, name
            assert entry.count("store ptr %root.") == fields, name
            assert entry.count("@llvm.memcpy") == objects, name
            if objects:
                assert "alloca [32 x i8]" in entry, name
            if name == "tight":
                assert "store i32 2, ptr %root.key" not in entry, "must use the existing two keys"
                assert "i64 24" in entry, "the accessed child slot keeps its typed pointer"
            if name == "nested":
                assert "alloca [8 x i8]" in entry, name
                assert "store i32 2, ptr %root.key" in entry, "the accessed grandchild needs its own key"
            if name == "opaque-only-wide":
                assert "@target(ptr %root.value" in entry, "a scalar-only wide object can remain in the checked map"
        print("PASS: fitting graphs unchanged; opaque comparison leaves stay unknown when keys run out; "
              "accessed children stay typed; real key/stack exhaustion retains fallback; source body preserved")


if __name__ == "__main__":
    main()
