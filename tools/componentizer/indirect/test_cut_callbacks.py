#!/usr/bin/env python3
"""Host differential diagnostic for candidate bodies retained by a native cut."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
typedef long (*callback)(long, long, long, long, long, long);
static __attribute__((noinline)) long missing_btf(long, long, long, long, long, long);
static __attribute__((noinline)) long wide_btf(long, long, long, long, long, long);
typedef long (*narrow_callback)(long, long, long);
static __attribute__((noinline)) long missing_narrow(long, long, long);
static __attribute__((noinline)) long encoded_target(long, long, long, long, long, long);
static __attribute__((noinline, used)) long retained_only(long, long, long, long, long, long);
static __attribute__((noinline)) long metadata_target(long, long, long, long, long, long);
extern long native_call_base(long, long, long, long, long, long);
unsigned int encoded_call_offset(void) {
    return (unsigned long)encoded_target - (unsigned long)native_call_base;
}
static __attribute__((used, section(".discard.addressable")))
callback address_marker = metadata_target;
callback current = missing_btf;
narrow_callback current_narrow = missing_narrow;
struct static_call_key { callback func; long type; };
struct static_call_key __SCK__fixture = { missing_btf, 1 };
extern long __SCT__fixture(long, long, long, long, long, long);
#define ARGS x, x + 1, x + 2, x + 3, x + 4, x + 5
__attribute__((section("syscall"))) long direct_root(long x) {
    return missing_btf(ARGS) + wide_btf(ARGS);
}
__attribute__((section("syscall"))) long indirect_root(long x) { return current(ARGS); }
__attribute__((section("syscall"))) long static_root(long x) { return __SCT__fixture(ARGS); }
__attribute__((section("syscall"))) long narrow_root(long x) { return current_narrow(x, x+1, x+2); }
void install(callback target) { current = target; }
void install_static(void) { __SCK__fixture.func = wide_btf; }
static __attribute__((noinline)) long missing_btf(long a, long b, long c,
                                                long d, long e, long f) {
    return a + 2*b + 3*c + 5*d + 7*e + 11*f;
}
static __attribute__((noinline)) long wide_btf(long a, long b, long c,
                                             long d, long e, long f) {
    return 13*a - 7*b + 5*c - 3*d + 2*e - f;
}
static __attribute__((noinline)) long missing_narrow(long a, long b, long c) {
    return 3*a + 5*b + 11*c;
}
static __attribute__((noinline)) long encoded_target(long a, long b, long c,
                                                    long d, long e, long f) {
    return a + b + c + d + e + f;
}
static __attribute__((noinline, used)) long retained_only(long a, long b, long c,
                                                          long d, long e, long f) {
    return a + b + c + d + e + f;
}
static __attribute__((noinline)) long metadata_target(long a, long b, long c,
                                                      long d, long e, long f) {
    return a + b + c + d + e + f;
}
'''
HOST = r'''
#include <stdio.h>
typedef long (*callback)(long, long, long, long, long, long);
struct static_call_key { callback func; long type; };
struct static_call_key __SCK__fixture;
extern callback current;
extern long (*current_narrow)(long, long, long);
extern long ROOT_FUNCTION(long);
int main(void) {
    for (long x = -1000; x <= 1000; ++x) {
        long left = x + 2*(x+1) + 3*(x+2) + 5*(x+3) + 7*(x+4) + 11*(x+5);
        long right = 13*x - 7*(x+1) + 5*(x+2) - 3*(x+3) + 2*(x+4) - (x+5);
#ifdef DIRECT
        if (ROOT_FUNCTION(x) != left + right) return 1;
#elif defined(NARROW)
        current_narrow = (void *)0x5000UL;
        if (ROOT_FUNCTION(x) != 19*x + 27) return 3;
        current_narrow = (void *)0x9999UL;
        if (ROOT_FUNCTION(x) != -14) return 4;
#else
        for (int target = 0; target < 3; ++target) {
            callback address = (callback)(target == 0 ? 0x1000UL : target == 1 ? 0x2000UL : 0x9999UL);
#ifdef STATIC
            __SCK__fixture.func = address;
#else
            current = address;
#endif
            if (ROOT_FUNCTION(x) != (target == 0 ? left : target == 1 ? right : -14)) return 2;
        }
#endif
    }
    puts("2001 input values: retained wide bodies and dispatch faults match");
    return 0;
}
'''


def run(*args, env=None):
    result = subprocess.run([str(a) for a in args], text=True,
                            capture_output=True, env=env)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed:\n{result.stdout}{result.stderr}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splitter", type=Path, required=True)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--abi-plugin", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="cut-callbacks-") as directory:
        out = Path(directory)
        source, host = out / "fixture.c", out / "host.c"
        source.write_text(SOURCE)
        host.write_text(HOST)
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", out / "source.bc")
        run("opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
            "-passes=ebpfos-indirect-candidates,verify", out / "source.bc",
            "-o", out / "annotated.bc")
        addresses = out / "addresses.tsv"
        addresses.write_text("missing_btf 1000\nwide_btf 2000\n__SCK__fixture 3000\n__SCT__fixture 4000\nmissing_narrow 5000\n")
        btf = out / "btf.txt"
        btf.write_text("wide_btf\n")
        options = [args.splitter.resolve(), "--input", out / "annotated.bc",
                   "--cut-native-callees", "--native-addresses", addresses,
                   "--native-btf-functions", btf, "--wide-abi-fallback"]
        run(*options, "--out", out / "inventory")
        rows = {r["function"]: r for r in csv.DictReader(
            (out / "inventory/functions.tsv").open(), delimiter="\t")}
        for name in ("direct_root", "indirect_root", "static_root", "narrow_root"):
            folder = out / name
            run(*options, "--out", folder, "--start", rows[name]["id"], "--count=1")
            unit = folder / "units" / (rows[name]["id"] + ".bc")
            # Production supplies a generated program entry after cutting.
            # Give the host diagnostic's root that entry role too, so a miss
            # returns its status rather than a private packed result struct.
            lines = run("llvm-dis", unit, "-o", "-").stdout.splitlines()
            if name == "indirect_root":
                for non_callback in ("encoded_target", "metadata_target", "retained_only"):
                    assert not any("@" + non_callback in line for line in lines), (
                        "non-callable address became a callback candidate: " + non_callback)
            for index, line in enumerate(lines):
                if line.startswith("define ") and f"@{name}(" in line:
                    assert 'section ".text"' in line
                    lines[index] = line.replace('section ".text"', 'section "syscall"')
            entry = folder / "entry.ll"
            entry.write_text("\n".join(lines) + "\n")
            result = run("opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                         "-load-pass-plugin=" + str(args.abi_plugin.resolve()),
                         "-passes=ebpfos-indirect-dispatch,ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify",
                         entry, "-o", folder / "lowered.bc",
                         env={**os.environ, "EBPFOS_NATIVE_ADDRESSES": str(addresses)})
            assert "native_import" not in result.stderr, result.stderr
            lowered = run("llvm-dis", folder / "lowered.bc", "-o", "-").stdout
            assert "__ebpfos_packed_" not in lowered
            flags = ["-DROOT_FUNCTION=" + name]
            if name == "direct_root": flags += ["-DDIRECT"]
            if name == "static_root": flags += ["-DSTATIC"]
            if name == "narrow_root": flags += ["-DNARROW"]
            executable = folder / "test"
            run("clang", "-O2", folder / "lowered.bc", host, *flags, "-o", executable)
            print(name + ": " + run(executable).stdout.strip())


if __name__ == "__main__":
    main()
