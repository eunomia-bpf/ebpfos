#!/usr/bin/env python3
"""Constant caller context for pointer layouts; host checks, not admission."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + """
define i32 @reader(ptr %object, ptr %other, i1 %choose) {
  %left = getelementptr i8, ptr %object, i64 8
  %right = getelementptr i8, ptr %object, i64 64
  %slot = select i1 %choose, ptr %left, ptr %right
  %child = load ptr, ptr %slot, align 8
  %value = load i32, ptr %child, align 4
  ret i32 %value
}
define i32 @target(ptr %object, ptr %other, i64 %index) {
  %choose = icmp eq i64 %index, 0
  %value = call i32 @reader(ptr %object, ptr %other, i1 %choose)
  ret i32 %value
}
define i32 @f_probe_entry(i64 %index) {
  %value = call i32 @target(ptr null, ptr null, i64 0)
  ret i32 %value
}
"""

CALL_SOURCE = SOURCE.replace(
    "  %child = load ptr, ptr %slot, align 8\n"
    "  %value = load i32, ptr %child, align 4",
    "  %value = call i32 @leaf(ptr %slot)",
) + """
define i32 @leaf(ptr %slot) {
  %child = load ptr, ptr %slot, align 8
  %value = load i32, ptr %child, align 4
  ret i32 %value
}
"""


def main():
    plugin = Path(sys.argv[1]).resolve()
    cases = {
        "true": (SOURCE, 16),
        "false": (SOURCE.replace("ptr null, i64 0)", "ptr null, i64 1)"), 72),
        "other-root": (SOURCE.replace(
            "%right = getelementptr i8, ptr %object", "%right = getelementptr i8, ptr %other"), 16),
        "negative": (SOURCE.replace("ptr %object, i64 8", "ptr %object, i64 -16"), 16),
        "call": (CALL_SOURCE, 16),
        "call-false": (CALL_SOURCE.replace("ptr null, i64 0)", "ptr null, i64 1)"), 72),
        "unknown": (SOURCE.replace("ptr null, i64 0)", "ptr null, i64 %index)"), None),
        "map-condition": (SOURCE.replace(
            "  %choose = icmp eq i64 %index, 0",
            "  %input = load i64, ptr %object, align 8\n"
            "  %choose = icmp eq i64 %input, 0"), None),
        "oversized": (SOURCE.replace("ptr %object, i64 8", "ptr %object, i64 512"), None),
    }
    with tempfile.TemporaryDirectory(prefix="root-pointer-select-") as directory:
        work = Path(directory)
        for name, (source, size) in cases.items():
            before, after = work / (name + ".ll"), work / (name + "-after.ll")
            before.write_text(source)
            env = dict(os.environ, P_ROOT_TARGET="target", P_ROOT_ARG_INDEX="0",
                       P_ROOT_BYTES="4096", P_ROOT_ENTRIES="16",
                       P_ROOT_INTERNALIZE_TARGET="0", P_ROOT_POINTER_FIELDS="1",
                       P_ROOT_POINTER_GRAPH="1", P_ROOT_GRAPH_ARGUMENTS="1")
            subprocess.run(["opt-18", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-entry-root,verify", "-S", str(before), "-o", str(after)],
                           env=env, check=True, capture_output=True)
            original, rewritten = bodies(source), bodies(after.read_text())
            for function in original.keys() - {"f_probe_entry"}:
                assert instructions(original[function]) == instructions(rewritten[function]), (name, function)
            entry = rewritten["f_probe_entry"]
            assert entry.count("alloca [") == (0 if size is None else 1), name
            if size is not None:
                assert f"alloca [{size} x i8]" in entry, name
                assert "store ptr %root.field" in entry, name
                assert "@llvm.memcpy" in entry, "scalar bytes must remain map inputs"
                if name == "negative":
                    assert "getelementptr i8, ptr %root.object" in entry, name
        print("PASS: constant pointer selects across direct calls, distinct roots and negative offsets; "
              "unknown/map conditions and oversized graphs retain the map root; source bodies unchanged")


if __name__ == "__main__":
    main()
