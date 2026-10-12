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
int entry(void) { return native_selected(7, (void *)0); }
int untouched(unsigned int value) { return value * 13 + 17; }
""")
        selection = work / "set.def"
        selection.write_text("NATIVE_FUNCTION(native_selected, native_selected, 0)\n")
        selected_environment = {**environment, "EBPFOS_NATIVE_SET": str(selection)}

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
                assert re.search(r"call .*i32 @native_selected\(i32 [^,]*7, ptr [^)]*null\)", ir), ir
                assert "@llvm.compiler.used" in ir
                before = run(["llvm-dis-18", baseline, "-o", "-"], environment).decode()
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
        print(f"{count} host controls pass: constant-call ABI, absent selection, untouched body, idempotence; O2/Os and LTO")


if __name__ == "__main__":
    main()
