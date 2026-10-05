#!/usr/bin/env python3
"""Check real LLVM BTF emission for a compiler-generated result parameter."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from normalize_btf_ext import sections
from native_global_btf import FIXED, VARIABLE


def run(*args):
    result = subprocess.run([str(a) for a in args], text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def missing_parameters(path):
    btf = sections(path.read_bytes())[1][".BTF"][1]
    _, _, _, header, type_off, type_len, str_off, _ = struct.unpack_from("<HBBIIIII", btf)
    strings, types = btf[header + str_off:], {}
    offset, end, ident = header + type_off, header + type_off + type_len, 1
    while offset < end:
        name, info, target = struct.unpack_from("<III", btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        types[ident] = (offset, kind, count, target, strings[name:strings.index(0, name)].decode())
        offset += 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        ident += 1
    missing = []
    for offset, kind, linkage, target, name in types.values():
        if kind != 12 or linkage == 2: continue
        prototype, kind, count, _, _ = types[target]
        assert kind == 13
        for index in range(count):
            spelling, type_id = struct.unpack_from("<II", btf, prototype + 12 + 8*index)
            if type_id and not spelling: missing.append((name, index + 1))
    return missing


def function_linkages(path):
    btf = sections(path.read_bytes())[1][".BTF"][1]
    _, _, _, header, type_off, type_len, str_off, _ = struct.unpack_from("<HBBIIIII", btf)
    strings, result = btf[header + str_off:], {}
    offset, end = header + type_off, header + type_off + type_len
    while offset < end:
        name, info, _ = struct.unpack_from("<III", btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        if kind == 12: result[strings[name:strings.index(0, name)].decode()] = count
        offset += 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--abi-plugin", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="abi-debug-") as directory:
        out = Path(directory)
        source = out / "fixture.c"
        source.write_text('''
struct pair { long value, status; };
__attribute__((noinline)) long original_global(long x) { return x + 11; }
static __attribute__((noinline)) struct pair pair_result(long x) {
    return (struct pair){x + 1, x * 2};
}
__attribute__((section("syscall"))) long entry(long x) {
    struct pair result = pair_result(x);
    return result.value + result.status + original_global(x);
}
''')
        run("clang", "-O1", "-g", "-emit-llvm", "-c", source, "-o", out / "source.bc")
        run("opt", "-load-pass-plugin=" + str(args.abi_plugin.resolve()),
            "-internalize-public-api-list=entry",
            "-passes=internalize,ebpfos-pack-defined-return,verify", out / "source.bc", "-o", out / "control.bc")
        run("opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
            "-passes=ebpfos-abi-debug,verify", out / "control.bc", "-o", out / "named.bc")
        run("opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
            "-passes=ebpfos-abi-debug,verify", out / "named.bc", "-o", out / "twice.bc")
        for name in ("control", "named", "twice"):
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", out / (name + ".bc"),
                "-o", out / (name + ".o"))
        assert ("pair_result", 2) in missing_parameters(out / "control.o")
        assert not missing_parameters(out / "named.o")
        assert function_linkages(out / "control.o")["original_global"] == 1
        assert function_linkages(out / "named.o")["original_global"] == 0
        assert function_linkages(out / "named.o")["entry"] == 1
        control = sections((out / "control.o").read_bytes())[1]
        named = sections((out / "named.o").read_bytes())[1]
        twice = sections((out / "twice.o").read_bytes())[1]
        assert named[".BTF"][1] == twice[".BTF"][1]
        for name, (header, data) in control.items():
            if header[2] & 4: assert data == named[name][1]
        print("result argument named; private/global BTF matches callable visibility; idempotent; executable bytes unchanged")


if __name__ == "__main__":
    main()
