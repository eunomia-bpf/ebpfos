#!/usr/bin/env python3
"""Host regression for diagnostic pointer fields; KVM admission is separate.

Usage: test_pointer_fields.py PATH_TO_ROOT_PLUGIN
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

PREFIX = """
target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "bpf"
@p_entry_root = global [4096 x i8] zeroinitializer
"""
BODY = """
  %count = load i64, ptr %object, align 8
  %field = getelementptr i8, ptr %object, i64 8
  %child = load ptr, ptr %field, align 8
  %empty = icmp eq i64 %count, 0
  br i1 %empty, label %done, label %read
read:
  %value = load i32, ptr %child, align 4
  ret i32 %value
done:
  ret i32 0
"""


def bodies(ir):
    return dict(re.findall(r"(?m)^define[^\n]*@([\w.]+)\([^\n]*\)[^\n]*\{\n(.*?)^\}",
                           ir, re.S | re.M))


def instructions(body):
    return "\n".join(line.strip() for line in re.sub(r";[^\n]*", "", body).splitlines() if line.strip())


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    # Unknown extents and pointer spills that cannot fit an aligned BPF slot
    # must retain the ordinary map root rather than construct a stack object.
    cases = {
        "fields": (BODY, True, 16),
        "disabled": (BODY, False, 16),
        "no-child-keys": (BODY, True, 2),
        "dynamic": (BODY.replace("  %count = load i64, ptr %object, align 8",
            "  %address = getelementptr i8, ptr %object, i64 %index\n"
            "  %count = load i64, ptr %address, align 1"), True, 16),
        "oversized": (BODY.replace("  %count = load i64, ptr %object, align 8",
            "  %address = getelementptr i8, ptr %object, i64 512\n"
            "  %count = load i64, ptr %address, align 8"), True, 16),
        "unaligned-field": (BODY.replace("i64 8", "i64 1").replace(
            "load ptr, ptr %field, align 8", "load ptr, ptr %field, align 1"), True, 16),
    }
    with tempfile.TemporaryDirectory(prefix="root-pointer-fields-") as directory:
        work = pathlib.Path(directory)
        for name, (body, enabled, entries) in cases.items():
            source, output = work / (name + ".ll"), work / (name + "-after.ll")
            source.write_text(PREFIX + "define i32 @target(ptr %object, i64 %index) {\n" + body +
                "}\ndefine i32 @f_probe_entry(i64 %index) {\n"
                "  %result = call i32 @target(ptr null, i64 %index)\n"
                "  ret i32 %result\n}\n")
            env = dict(os.environ, P_ROOT_TARGET="target",
                       P_ROOT_ARG_INDEX="all-bounded" if name == "fields" else "0",
                       P_ROOT_BYTES="4096", P_ROOT_ENTRIES=str(entries),
                       P_ROOT_POINTER_FIELDS=str(int(enabled)), P_ROOT_INTERNALIZE_TARGET="0")
            subprocess.run(["opt-18", "-load-pass-plugin=" + str(plugin),
                "-passes=p-entry-root,verify", "-S", str(source), "-o", str(output)],
                env=env, check=True, capture_output=True)
            before, after = bodies(source.read_text()), bodies(output.read_text())
            assert instructions(before["target"]).strip() == instructions(after["target"]).strip(), name
            entry = after["f_probe_entry"]
            assert ("root.object = alloca" in entry) == (name == "fields"), name
            if name == "fields":
                assert "@llvm.memcpy" in entry, "scalar contents must come from the map"
                assert "store ptr %root.field" in entry
                assert "icmp ne ptr %root.field, null" in entry
                assert "store i32 2, ptr %root.key" in entry
                assert "@target(ptr %root.object" in entry
            else:
                assert "@target(ptr %root.value" in entry, name
        print("PASS: callee bodies and scalar branches preserved; aligned pointer spills; "
              "disabled, exhausted keys, dynamic, oversized and unaligned roots retain map binding")


if __name__ == "__main__":
    main()
