#!/usr/bin/env python3
"""Host controls for original native call ABI retention before optimization."""
import argparse
import difflib
import os
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    args = parser.parse_args()
    plugin = args.plugin.resolve()
    environment = dict(os.environ)
    environment.pop("EBPFOS_NATIVE_SET", None)
    environment.pop("EBPFOS_SOURCE_ROOTS", None)
    with tempfile.TemporaryDirectory(prefix="native-source-retention-") as directory:
        work = Path(directory)
        source = work / "source.c"
        source.write_text("""
extern int effect(unsigned int);
static __attribute__((always_inline)) inline int native_selected(unsigned int index, unsigned long long *output)
{
    *output = effect(index);
    return index;
}
static __attribute__((always_inline)) inline int requested(unsigned int index, unsigned long long *output)
{
    *output = effect(index + 3);
    return index ^ 19;
}
static __attribute__((noinline)) int discarded_result(unsigned int index)
{
    effect(index);
    return index ^ 37;
}
void ignored_caller(unsigned int index) { (void)discarded_result(index); }
static __attribute__((noinline)) unsigned long numeric_domain(unsigned long value)
{
    effect((unsigned int)value);
    return value ? value * (value + 1) : 6;
}
unsigned long constant_numeric_caller(void) { return numeric_domain(1); }
int entry(void) { return native_selected(7, (void *)0) + requested(11, (void *)0); }
int untouched(unsigned int value) { return value * 13 + 17; }
""")
        selection = work / "set.def"
        selection.write_text("NATIVE_FUNCTION(native_selected, native_selected, 0)\n")
        selected_environment = {**environment, "EBPFOS_NATIVE_SET": str(selection)}
        requested = work / "requested.txt"
        requested.write_text("requested\nnative_selected\nrequested\ndiscarded_result\nnumeric_domain\n")
        requested_environment = {**environment, "EBPFOS_SOURCE_ROOTS": str(requested)}

        def run(command, env):
            return subprocess.check_output(list(map(str, command)), env=env, stderr=subprocess.STDOUT)

        count = 0
        for optimization in ("-O2", "-Os"):
            for lto in ("-fno-lto", "-flto"):
                baseline = work / "baseline.bc"
                absent = work / "absent.bc"
                retained = work / "retained.bc"
                command = ["clang-18", "-g", optimization, lto, "-fno-delete-null-pointer-checks",
                           "-emit-llvm", "-c", source]
                run([*command, "-o", baseline], environment)
                run([*command, "-fpass-plugin=" + str(plugin), "-o", absent], environment)
                assert baseline.read_bytes() == absent.read_bytes(), "absent selection changed source"
                run([*command, "-fpass-plugin=" + str(plugin), "-o", retained], selected_environment)
                ir = run(["llvm-dis-18", retained, "-o", "-"], environment).decode()
                assert re.search(r"define .*i32 @native_selected\(i32 [^,]*, ptr [^)]*\)", ir), ir
                # Non-root native calls stay opaque to IPO; their original
                # bodies remain addressable for stored callbacks. The checked
                # importer resolves this declaration against the image later.
                assert re.search(r"call .*i32 @native_selected\.source-native-boundary\(i32 [^,]*7, ptr [^)]*null\)", ir), ir
                assert re.search(r"^declare .* !ebpfos.source.value-abi !\d+ i32 @native_selected\.source-native-boundary\(i32[^,]*, ptr[^)]*\)", ir, re.M), ir
                assert "@llvm.compiler.used" in ir
                before = run(["llvm-dis-18", baseline, "-o", "-"], environment).decode()
                assert not re.search(r"define [^\n]*@requested\(", before)
                # A saved optimized unit can retain a real body but lose its
                # declared return when every original caller discards it.
                optimized = run(["opt-18", "-passes=default<O2>", baseline,
                                 "-S", "-o", "-"], environment).decode()
                assert re.search(r"define [^\n]*void @discarded_result\(", optimized), optimized
                # A native entry with an unrestricted integer formal cannot
                # reuse a body specialized for its old constant callers.
                assert not re.search(r"define [^\n]*i64 @numeric_domain\(i64", optimized), optimized
                count += 1
                for label, selected in (("named", requested_environment),
                                        ("combined", {**selected_environment, **requested_environment})):
                    named = work / (label + ".bc")
                    run([*command, "-fpass-plugin=" + str(plugin), "-o", named], selected)
                    named_ir = run(["llvm-dis-18", named, "-o", "-"], environment).decode()
                    assert re.search(r"define .*i32 @requested\(i32 [^,]*, ptr [^)]*\)", named_ir), named_ir
                    entry_body = re.search(r"define [^\n]*@entry\([^\n]*\).*?^}", named_ir, re.M | re.S)[0]
                    assert not re.search(r"call .*@requested\(", entry_body), entry_body
                    native_call = bool(re.search(r"call .*@native_selected\(", entry_body))
                    assert native_call == (label == "combined"), entry_body
                    assert re.search(r"define .*i32 @native_selected\(i32 [^,]*, ptr [^)]*\)", named_ir), named_ir
                    optimized_named = run(["opt-18", "-passes=default<O2>", named,
                                           "-S", "-o", "-"], selected).decode()
                    body = re.search(r"define [^\n]*i32 @discarded_result\([^\n]*\).*?^}",
                                     optimized_named, re.M | re.S)
                    assert body and "xor i32" in body[0] and "ret i32" in body[0], optimized_named
                    numeric = re.search(r"define [^\n]*i64 @numeric_domain\(i64[^\n]*\).*?^}",
                                        optimized_named, re.M | re.S)
                    assert numeric and "mul i64" in numeric[0], optimized_named
                    assert not re.search(r"call [^\n]*@effect\(i32[^)]*\b1\)", numeric[0]), numeric[0]
                    count += 1
                    one = work / (label + "-once.bc")
                    two = work / (label + "-twice.bc")
                    run(["opt-18", "-load-pass-plugin=" + str(plugin), "-passes=ebpfos-native-source,verify",
                         named, "-o", one], selected)
                    run(["opt-18", "-load-pass-plugin=" + str(plugin), "-passes=ebpfos-native-source,verify",
                         one, "-o", two], selected)
                    assert one.read_bytes() == two.read_bytes(), label + " named retention changed twice"
                    count += 4
                pattern = r"define [^\n]*@untouched\([^\n]*\).*?^}"
                normalize = lambda body: "\n".join(
                    re.sub(r"!dbg !\d+|#\d+", "", line)
                    for line in body.splitlines() if "@llvm.dbg." not in line)
                old_body = normalize(re.search(pattern, before, re.M | re.S)[0])
                new_body = normalize(re.search(pattern, ir, re.M | re.S)[0])
                assert old_body == new_body, "\n".join(difflib.unified_diff(old_body.splitlines(), new_body.splitlines()))
                once = work / "once.bc"
                twice = work / "twice.bc"
                run(["opt-18", "-load-pass-plugin=" + str(plugin), "-passes=ebpfos-native-source,verify",
                     retained, "-o", once], selected_environment)
                run(["opt-18", "-load-pass-plugin=" + str(plugin), "-passes=ebpfos-native-source,verify",
                     once, "-o", twice], selected_environment)
                assert once.read_bytes() == twice.read_bytes(), "retention was not idempotent"
                count += 4
        print(f"{count} host controls pass: constant-call ABI, numeric input domain, absent selection, named private roots, native/named union, discarded-result recovery, untouched body, idempotence; O2/Os and LTO")


if __name__ == "__main__":
    main()
