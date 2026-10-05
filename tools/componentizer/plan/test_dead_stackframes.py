#!/usr/bin/env python3
"""Keep stack restoration when it can affect a dynamic frame or escape."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
IR = '''
target triple = "x86_64-pc-linux-gnu"
declare ptr @llvm.stacksave.p0()
declare void @llvm.stackrestore.p0(ptr)

define i64 @static_frame(i64 %x) {
entry:
  %slot = alloca i64
  store i64 %x, ptr %slot
  %save = call ptr @llvm.stacksave.p0()
  %value = load i64, ptr %slot
  call void @llvm.stackrestore.p0(ptr %save)
  ret i64 %value
}

define i64 @dynamic_frame(i64 %x, i64 %n) {
entry:
  %save = call ptr @llvm.stacksave.p0()
  %slot = alloca i8, i64 %n
  store i8 1, ptr %slot
  call void @llvm.stackrestore.p0(ptr %save)
  ret i64 %x
}

define ptr @escaped_save() {
entry:
  %save = call ptr @llvm.stacksave.p0()
  ret ptr %save
}

define i64 @unused_save(i64 %x) {
entry:
  %save = call ptr @llvm.stacksave.p0()
  ret i64 %x
}

define ptr @mixed_saves() {
entry:
  %escaped = call ptr @llvm.stacksave.p0()
  %matched = call ptr @llvm.stacksave.p0()
  call void @llvm.stackrestore.p0(ptr %matched)
  ret ptr %escaped
}
'''
HARNESS = '''
#include <stdint.h>
#include <stdio.h>
extern uint64_t native_frame(uint64_t), static_frame(uint64_t);
int main(void) {
  uint64_t x = 0x49b6e375c12d80afULL;
  for (unsigned i = 0; i < 100000; ++i) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    if (native_frame(x) != static_frame(x)) return 1;
  }
  puts("dead stack frame: 100000 native differential inputs");
}
'''


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def function(text, name):
    return text.split(f"define ", 1)[1].split(f"@{name}", 1)[1].split("}", 1)[0]


def main():
    with tempfile.TemporaryDirectory(prefix="dead-stackframes-") as name:
        out = Path(name)
        (out / "input.ll").write_text(IR)
        flags = subprocess.check_output(
            ["llvm-config-18", "--cxxflags", "--ldflags", "--libs",
             "core", "passes"], text=True).split()
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/dead_stackframes.cpp",
            "-o", out / "pass.so", *flags, "-Wl,-z,defs")
        run("opt-18", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-dead-stackframes,verify", "-S", out / "input.ll",
            "-o", out / "lifted.ll")
        text = (out / "lifted.ll").read_text()
        assert "llvm.stacksave" not in function(text, "static_frame")
        assert "llvm.stackrestore" not in function(text, "static_frame")
        assert "llvm.stacksave" in function(text, "dynamic_frame")
        assert "llvm.stackrestore" in function(text, "dynamic_frame")
        assert "llvm.stacksave" in function(text, "escaped_save")
        assert "llvm.stacksave" not in function(text, "unused_save")
        assert function(text, "mixed_saves").count("call ptr @llvm.stacksave") == 1
        assert "llvm.stackrestore" not in function(text, "mixed_saves")
        run("llvm-extract-18", "-func=static_frame", out / "lifted.ll",
            "-o", out / "static.bc")
        run("llc-18", "-mtriple=bpf", "-filetype=obj", out / "static.bc",
            "-o", out / "lifted.o")
        run("llc-18", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "static.bc", "-o", out / "lifted-native.o")
        run("llvm-extract-18", "-func=static_frame", out / "input.ll",
            "-S", "-o", out / "original.ll")
        # Exercise the driver's actual final lowering with unoptimized input
        # and both the ELF and assembly backend paths used by retries.
        sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
        import run as driver
        for form in ("obj", "asm"):
            destination = out / ("final." + form)
            rc = driver.codegen_command(
                ["llc", "-mtriple=bpf", "-filetype=" + form,
                 out / "original.ll", "-o", destination],
                out / ("final-" + form + ".log"), out / "pass.so")
            assert rc == 0
            if form == "asm":
                assert "r11" not in destination.read_text()
        # A module without snapshots must use its exact original input.
        for suffix, plugin in (("plain", None), ("lowered", out / "pass.so")):
            assert driver.codegen_command(
                ["llc", "-mtriple=bpf", "-filetype=obj", out / "static.bc",
                 "-o", out / (suffix + ".o")], out / (suffix + ".log"), plugin) == 0
        assert (out / "plain.o").read_bytes() == (out / "lowered.o").read_bytes()
        (out / "native.ll").write_text(
            (out / "original.ll").read_text().replace(
                "@static_frame(", "@native_frame("))
        run("llc-18", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native.ll", "-o", out / "native.o")
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", out / "harness.c", out / "native.o",
            out / "lifted-native.o", "-o", out / "compare")
        run(out / "compare")
        print("static/unused snapshots removed; dynamic/escaped snapshots retained; final ELF/assembly paths checked")


if __name__ == "__main__":
    main()
