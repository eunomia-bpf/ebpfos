#!/usr/bin/env python3
"""Keep alternative-section callbrs intact until U selects the image feature."""
import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
COMPONENTIZER = ROOT / "tools/componentizer"
spec = importlib.util.spec_from_file_location(
    "alternatives", COMPONENTIZER / "sections/test_alternative.py")
alternatives = importlib.util.module_from_spec(spec)
spec.loader.exec_module(alternatives)

HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t native(uint64_t, _Bool), lifted(uint64_t, _Bool);
extern unsigned char feature_byte;
int main(void) {
  uint64_t seed = 0x31a68c9de4b72f05ULL;
  feature_byte = PRESENT ? 128 : 0;
  for (unsigned i = 0; i < 100000; ++i) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    for (unsigned skip = 0; skip < 2; ++skip) {
      uint64_t a = native(seed, skip), b = lifted(seed, skip);
      if (a != b) {
        fprintf(stderr, "feature %u seed %llu skip %u: native %llu lifted %llu\n",
                PRESENT, (unsigned long long)seed, skip,
                (unsigned long long)a, (unsigned long long)b);
        return 1;
      }
    }
  }
  puts("alternative callbr: 200000 native differential cases");
}
'''


def run(*argv, **kwargs):
    subprocess.run(list(map(str, argv)), check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--machine-plugin", type=Path)
    parser.add_argument("--sections-plugin", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="section-machine-order-") as directory:
        folder = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
            text=True).split()
        plugins = {}
        for name, source in (("machine", "imports/machine.cpp"),
                             ("sections", "sections/pass.cpp")):
            plugin = getattr(args, name + "_plugin")
            if plugin is None:
                plugin = folder / (name + ".so")
                run("clang++", "-shared", "-fPIC", COMPONENTIZER / source,
                    "-o", plugin, *flags, "-Wl,-z,defs")
            plugin = plugin.resolve()
            plugins[name] = "-load-pass-plugin=" + str(plugin)
        # This is U's retained original template, including its section
        # directives. The duplicate default/indirect edge reproduces the
        # real fpu_flush_thread PHI failure before section selection.
        assembly = alternatives.AUX_TEMPLATE.format().replace(
            ".4byte (3*32+21)", ".4byte ( 3*32+21)")
        escaped = "".join(f"\\{ord(c):02X}" if c in '\n"\\' else c
                          for c in assembly)
        source = '''target triple = "x86_64-pc-linux-gnu"
@feature_byte = dso_local global i8 0
define i64 @native(i64 %seed, i1 %skip) {
entry:
  br i1 %skip, label %other, label %dispatch
other:
  br label %yes
dispatch:
''' + f'''  callbr void asm sideeffect "{escaped}",
    "i,i,i,!i,!i,~{{dirflag}},~{{fpsr}},~{{flags}}"
    (i16 151, i32 128, ptr @feature_byte)
    to label %yes [label %yes, label %no]
''' + '''yes:
  %value = phi i64 [ %seed, %dispatch ], [ %seed, %dispatch ], [ 576, %other ]
  ret i64 %value
no:
  %other_value = xor i64 %seed, -1
  ret i64 %other_value
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!2}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "alternative.c", directory: "/")
!2 = !{i32 2, !"Debug Info Version", i32 3}
'''
        (folder / "native.ll").write_text(source)
        run("clang", "-w", "-O2", "-fno-pic", "-fno-pie", "-c", folder / "native.ll",
            "-o", folder / "native.o")
        # Fixture symbol renaming only; neither source nor IR is produced by
        # a product-path Python generator.
        (folder / "input.ll").write_text(source.replace("@native", "@lifted")
                                               .replace("dso_local global i8 0",
                                                        "external dso_local global i8"))
        env = {**os.environ, "U_SECTION_EARLY": "1"}
        run("opt", plugins["sections"], "-passes=u-section-conventions,verify",
            folder / "input.ll", "-o", folder / "early.bc", env=env)
        run("opt", plugins["machine"], "-passes=u-machine-imports,verify",
            "-S", folder / "early.bc", "-o", folder / "machine.ll")
        machine = (folder / "machine.ll").read_text()
        assert "callbr void asm" in machine and ".altinstructions" in machine
        assert "bpf_ebpfos_effect_cpu_feature" not in machine
        for present in (None, 0, 1):
            features = folder / "features.tsv"
            features.write_text("" if present is None else f"151\t{present}\tfixture\n")
            env = {**os.environ, "U_SECTION_FEATURES": str(features)}
            env.pop("U_SECTION_EARLY", None)
            run("opt", plugins["sections"], "-passes=u-section-conventions,verify",
                "-S", folder / "machine.ll", "-o", folder / "selected.ll", env=env)
            selected = (folder / "selected.ll").read_text()
            assert ("callbr void asm" in selected) == (present is None)
            if present is None:
                continue
            run("clang", "-w", "-O2", "-c", folder / "selected.ll",
                "-o", folder / "lifted.o")
            (folder / "harness.c").write_text(HARNESS.replace("PRESENT", str(present)))
            run("clang", "-O2", "-no-pie", folder / "harness.c", folder / "native.o",
                folder / "lifted.o", "-o", folder / "run")
            run(folder / "run")
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                folder / "selected.ll", "-o", folder / "lifted-bpf.o")


if __name__ == "__main__":
    main()
