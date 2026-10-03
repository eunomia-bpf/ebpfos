#!/usr/bin/env python3
"""Host regression for recursive diagnostic layouts, not verifier evidence."""
import os
import pathlib
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + """
define i32 @reader(ptr %object, i64 %index) {
  %slot = getelementptr i8, ptr %object, i64 32
  %leaf = load ptr, ptr %slot, align 8
  %scalar = load i32, ptr %object, align 4
  %empty = icmp eq i32 %scalar, 0
  br i1 %empty, label %done, label %read
read:
  %value = load i32, ptr %leaf, align 4
  ret i32 %value
done:
  ret i32 0
}
define i32 @tail(ptr %object) {
  %address = getelementptr i8, ptr %object, i64 48
  %scalar = load i64, ptr %address, align 8
  %value = trunc i64 %scalar to i32
  ret i32 %value
}
define i32 @target(ptr %object, i64 %index) {
  %slot = getelementptr i8, ptr %object, i64 8
  %child = load ptr, ptr %slot, align 8
  %a = call i32 @reader(ptr %child, i64 %index)
  %interior = getelementptr i8, ptr %object, i64 16
  %b = call i32 @tail(ptr %interior)
  %sum = add i32 %a, %b
  ret i32 %sum
}
define i32 @f_probe_entry(i64 %index) {
  %value = call i32 @target(ptr null, i64 %index)
  ret i32 %value
}
"""

CONTEXT_SOURCE = SOURCE.replace(
    "define i32 @reader(ptr %object, i64 %index) {\n",
    "define i32 @reader(ptr %object, i64 %index) {\n"
    "  %skip = icmp eq i64 %index, 0\n"
    "  br i1 %skip, label %done, label %active\nactive:\n"
).replace(
    "  %a = call i32 @reader(ptr %child, i64 %index)",
    "  %masked = and i64 %index, 1\n"
    "  %a = call i32 @reader(ptr %child, i64 %masked)"
)

ARRAY_SOURCE = PREFIX + """
%struct.box = type { i64, [3 x ptr] }
define i32 @target(ptr %object, i64 %index) {
  %choice = icmp eq i64 %index, 0
  %slot.index = select i1 %choice, i64 1, i64 2
  %slot = getelementptr %struct.box, ptr %object, i64 0, i32 1, i64 %slot.index
  %child = load ptr, ptr %slot, align 8
  %value = load i32, ptr %child, align 4
  ret i32 %value
}
define i32 @f_probe_entry(i64 %index) {
  %value = call i32 @target(ptr null, i64 %index)
  ret i32 %value
}
"""


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    cases = {
        "graph": (SOURCE, True, 16),
        "negative-child": (SOURCE.replace(
            "%slot = getelementptr i8, ptr %object, i64 32",
            "%slot = getelementptr i8, ptr %object, i64 -16"), True, 16),
        "bounded-array": (ARRAY_SOURCE, True, 16),
        "array-oob": (ARRAY_SOURCE.replace(
            "select i1 %choice, i64 1, i64 2",
            "select i1 %choice, i64 1, i64 3"), True, 16),
        "shallow": (SOURCE, False, 16),
        "unknown-context": (CONTEXT_SOURCE, True, 16),
        "mixed-context": (CONTEXT_SOURCE.replace(
            "  %a = call i32 @reader(ptr %child, i64 %masked)",
            "  %unused = call i32 @reader(ptr %child, i64 0)\n"
            "  %a = call i32 @reader(ptr %child, i64 %masked)"), True, 16),
        "constant-context": (CONTEXT_SOURCE.replace(
            "@target(ptr null, i64 %index)", "@target(ptr null, i64 0)"), True, 16),
        "keys": (SOURCE, True, 3),
        "oversized": (SOURCE.replace("i64 48", "i64 496"), True, 16),
        "dynamic": (SOURCE.replace("%scalar = load i32, ptr %object, align 4",
            "%address = getelementptr i8, ptr %object, i64 %index\n"
            "  %scalar = load i32, ptr %address, align 1"), True, 16),
        "recursive": (SOURCE.replace("  ret i32 0\n}",
            "  %again = call i32 @reader(ptr %object, i64 %index)\n"
            "  ret i32 %again\n}", 1), True, 16),
    }
    with tempfile.TemporaryDirectory(prefix="root-pointer-graph-") as directory:
        work = pathlib.Path(directory)
        for name, (ir, graph, entries) in cases.items():
            source, output = work / (name + ".ll"), work / (name + "-after.ll")
            source.write_text(ir)
            env = dict(os.environ, P_ROOT_TARGET="target", P_ROOT_ARG_INDEX="all-bounded",
                P_ROOT_BYTES="4096", P_ROOT_ENTRIES=str(entries), P_ROOT_INTERNALIZE_TARGET="0",
                P_ROOT_POINTER_FIELDS="1", P_ROOT_POINTER_GRAPH=str(int(graph)))
            subprocess.run(["opt-18", "-load-pass-plugin=" + str(plugin),
                "-passes=p-entry-root,verify", "-S", str(source), "-o", str(output)],
                env=env, check=True, capture_output=True)
            before, after = bodies(ir), bodies(output.read_text())
            for function in before.keys() - {"f_probe_entry"}:
                assert instructions(before[function]) == instructions(after[function]), (name, function)
            entry = after["f_probe_entry"]
            if name == "bounded-array":
                assert entry.count("alloca [") == 1, name
                assert entry.count("store ptr %root.field") == 2, name
                assert "@llvm.memcpy" in entry, name
                continue
            if name == "array-oob":
                assert "alloca [" not in entry, name
                assert "@target(ptr %root.value" in entry, name
                continue
            nested = name in {"graph", "negative-child", "unknown-context", "mixed-context"}
            assert entry.count("alloca [") == (2 if nested else 1), name
            if nested:
                assert "alloca [72 x i8]" in entry, "constant-offset call access must extend the parent"
                child_bytes = 24 if name == "negative-child" else 40
                assert f"alloca [{child_bytes} x i8]" in entry, "child layout must follow the direct callee"
                if name == "negative-child":
                    assert "getelementptr i8, ptr %root.object" in entry, "negative child needs a prefix"
                if name != "negative-child":
                    assert "store ptr %root.object" in entry, "parent must hold the typed stack child"
                assert entry.count("@llvm.memcpy") == 2, "each object's scalars must stay unknown"
                assert "store i32 3, ptr %root.key" in entry, "grandchild needs an independent map key"
            elif name == "constant-context":
                assert "alloca [72 x i8]" in entry, "reachable direct callee still extends the parent"
                assert "alloca [40 x i8]" not in entry, "actual zero argument bypasses the child pointer field"
                assert entry.count("@llvm.memcpy") == 1
                assert "store i32 3, ptr %root.key" not in entry, "unreachable grandchild must consume no key"
            else:
                assert "alloca [16 x i8]" in entry, "unsupported graphs must preserve the shallow root"
        print("PASS: bounded array slots, direct-call extents and nested spills; source bodies preserved; "
              "out-of-bounds, dynamic, recursive, oversized and exhausted-key graphs retain shallow binding")


if __name__ == "__main__":
    main()
