#!/usr/bin/env python3
"""Check real LLVM BTF emission for a compiler-generated result parameter."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
from test_elf_types import sections, FIXED, VARIABLE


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
    parser.add_argument("--subprogram-plugin", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="abi-debug-") as directory:
        out = Path(directory)
        source = out / "fixture.c"
        source.write_text('''
struct pair { long value, status; };
static inline __attribute__((always_inline)) long inherited_local(long x) {
    struct nested { long value; struct nested *next; };
    volatile struct nested item = {x, 0};
    return item.value;
}
__attribute__((noinline)) long original_global(long x) {
    struct local { long value; struct local *next; };
    static volatile struct local state = {11, 0};
    volatile struct local scratch = {x, 0};
    for (unsigned i = 0; i < (unsigned long)x % 4; ++i)
        scratch.value += i;
    return inherited_local(scratch.value) + state.value;
}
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
        # A local static links the function scope back into its CU's globals.
        # Scope repair must retain the registered CU, recursive source types,
        # and existing SSA locations rather than discarding their debug info.
        described = run("llvm-dis", out / "named.bc", "-o", "-")
        assert "ignoring invalid debug info" not in described.stderr
        assert "DICompileUnit not listed" not in described.stderr
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'irreader').stdout.split()
        run('clang++', ROOT / 'tools/componentizer/tests/test_abi_debug_ir.cpp',
            '-o', out / 'inspect-ir', *flags, '-Wl,-z,defs')
        run(out / 'inspect-ir', out / 'named.bc')
        run(out / 'inspect-ir', out / 'control.bc', '--record-linkage')
        for name in ("control", "named", "twice"):
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", out / (name + ".bc"),
                "-o", out / (name + ".o"))
        # Return packing now names and tracks its result parameter at origin.
        # The late ABI pass still repairs private/global callable visibility.
        assert not missing_parameters(out / "control.o")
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
        if args.subprogram_plugin:
            for source_name, target_name in (("control", "finalized"),
                                             ("finalized", "finalized-twice")):
                run("opt", "-load-pass-plugin=" + str(args.subprogram_plugin.resolve()),
                    "-passes=ebpfos-component-subprograms,verify",
                    out / (source_name + ".bc"), "-o", out / (target_name + ".bc"))
                run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                    out / (target_name + ".bc"), "-o", out / (target_name + ".o"))
            run(out / 'inspect-ir', out / "finalized.bc")
            finalized = sections((out / "finalized.o").read_bytes())[1]
            assert function_linkages(out / "finalized.o")["original_global"] == 0
            assert function_linkages(out / "finalized.o")["entry"] == 1
            assert not missing_parameters(out / "finalized.o")
            assert (out / "finalized.o").read_bytes() == (out / "finalized-twice.o").read_bytes()
            for name, (header, data) in control.items():
                if header[2] & 4: assert data == finalized[name][1]
        print("producer result argument named; private/global BTF matches callable visibility; idempotent; executable bytes unchanged")


if __name__ == "__main__":
    main()
