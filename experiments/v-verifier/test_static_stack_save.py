#!/usr/bin/env python3
"""Check that static stack snapshots disappear and dynamic ones remain."""

from pathlib import Path
import subprocess
import sys
import tempfile


IR = """
declare ptr @llvm.stacksave.p0()
declare void @llvm.stackrestore.p0(ptr)

define i32 @static() {
entry:
  %slot = alloca i32
  %save = call ptr @llvm.stacksave.p0()
  store i32 7, ptr %slot
  %result = load i32, ptr %slot
  call void @llvm.stackrestore.p0(ptr %save)
  ret i32 %result
}

define i32 @dynamic(i64 %count) {
entry:
  %save = call ptr @llvm.stacksave.p0()
  %slot = alloca i8, i64 %count
  store i8 7, ptr %slot
  %result = load i8, ptr %slot
  call void @llvm.stackrestore.p0(ptr %save)
  %wide = zext i8 %result to i32
  ret i32 %wide
}
"""


def main():
    plugin = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as temporary:
        source = Path(temporary) / "source.ll"
        source.write_text(IR)
        result = subprocess.run(
            ["opt", "-S", "-load-pass-plugin=" + str(plugin),
             "-passes=ebpfos-static-stack-save,verify", str(source)],
            text=True, capture_output=True, check=True)
    static = result.stdout.split("define i32 @static()", 1)[1].split(
        "define i32 @dynamic", 1)[0]
    dynamic = result.stdout.split("define i32 @dynamic", 1)[1].split(
        "declare ptr @llvm.stacksave", 1)[0]
    assert "call ptr @llvm.stacksave" not in static
    assert "call void @llvm.stackrestore" not in static
    assert "call ptr @llvm.stacksave" in dynamic
    assert "call void @llvm.stackrestore" in dynamic
    assert "V_STATIC_STACK_REMOVED\tstatic\t1\t1" in result.stderr
    print("static snapshots removed; dynamic snapshots retained")


if __name__ == "__main__":
    main()
