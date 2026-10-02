#!/usr/bin/env python3
"""Check frame-packed direct calls preserve values and emit BPF ELF."""

import argparse
from pathlib import Path
import subprocess
import tempfile


SOURCE = r'''
define internal i64 @sum7(ptr %p, i64 %a, i64 %b, i64 %c,
                          i64 %d, i64 %e, i64 %f) {
entry:
  %initial = load i64, ptr %p
  %v1 = add i64 %initial, %a
  %v2 = add i64 %v1, %b
  %v3 = add i64 %v2, %c
  %v4 = add i64 %v3, %d
  %v5 = add i64 %v4, %e
  %v6 = add i64 %v5, %f
  store i64 %v6, ptr %p
  ret i64 %v6
}

define i32 @main() {
entry:
  %slot = alloca i64
  store i64 5, ptr %slot
  %value = call i64 @sum7(ptr %slot, i64 1, i64 2, i64 4,
                           i64 8, i64 16, i64 32)
  %stored = load i64, ptr %slot
  %a = icmp eq i64 %value, 68
  %b = icmp eq i64 %stored, 68
  %both = and i1 %a, %b
  %result = select i1 %both, i32 0, i32 1
  ret i32 %result
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        source, packed = folder / "source.ll", folder / "packed.ll"
        source.write_text(SOURCE)
        subprocess.run(["lli", str(source)], check=True)
        baseline = subprocess.run(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                                   str(source), "-o", str(folder / "baseline.o")],
                                  capture_output=True, text=True)
        assert baseline.returncode and "too many arguments" in baseline.stderr
        result = subprocess.run(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                                 "-passes=p-call-abi-pack,verify", "-S", str(source),
                                 "-o", str(packed)], capture_output=True, text=True, check=True)
        assert "functions=1 calls=1" in result.stderr, result.stderr
        subprocess.run(["lli", str(packed)], check=True)
        assert "@sum7.frame" in packed.read_text()
        subprocess.run(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                        str(packed), "-o", str(folder / "packed.o")], check=True)
        assert (folder / "packed.o").stat().st_size > 0
        held = folder / "address-taken.ll"
        held.write_text("@held = global ptr @sum7\n" + SOURCE)
        result = subprocess.run(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                                 "-passes=p-call-abi-pack,verify", "-S", str(held),
                                 "-o", str(folder / "held-out.ll")],
                                capture_output=True, text=True, check=True)
        assert "functions=0 calls=0" in result.stderr, result.stderr
    print("call ABI frame fixture: values preserved; BPF ELF emitted")


if __name__ == "__main__":
    main()
