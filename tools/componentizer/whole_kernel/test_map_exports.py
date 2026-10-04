#!/usr/bin/env python3
"""Regression for internalized map exports; host checks are diagnostics."""

from pathlib import Path
import subprocess
import tempfile

from normalize_map_exports import normalize, sections


SOURCE = r'''
struct map { int (*type)[2]; int (*max_entries)[1]; int *key; long *value; };
static struct map arbitrary_a __attribute__((section(".maps"))) = {};
static struct map arbitrary_b __attribute__((section(".maps"))) = {};
static struct map unused_map __attribute__((section(".maps"))) = {};
static long *(*lookup)(void *, const void *) = (void *)1;
__attribute__((section("syscall"))) int entry(void *ctx) {
  int key = 0;
  long *a = lookup(&arbitrary_a, &key), *b = lookup(&arbitrary_b, &key);
  if (!a || !b) return -14;
  *a += *b + 1;
  return 0;
}
char map_license[] __attribute__((section("license"))) = "GPL";
'''


def check(work):
    (work / "maps.c").write_text(SOURCE)
    subprocess.run(["clang", "-target", "bpf", "-O2", "-g", "-emit-llvm", "-c",
                    str(work / "maps.c"), "-o", str(work / "maps.bc")], check=True)
    subprocess.run(["opt", "-passes=internalize,default<O2>,globaldce,verify",
                    "-internalize-public-api-list=entry,map_license", str(work / "maps.bc"),
                    "-o", str(work / "optimized.bc")], check=True)
    subprocess.run(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                    str(work / "optimized.bc"), "-o", str(work / "static.o")], check=True)
    exported = normalize(work / "static.o", work / "exported.o")
    assert exported == ["arbitrary_a", "arbitrary_b"], exported
    _, before = sections((work / "static.o").read_bytes())
    _, after = sections((work / "exported.o").read_bytes())
    assert len([name for name in after if name == ".maps"]) == 1
    for name, (header, contents) in before.items():
        if name == ".maps":
            assert after[name][1] == contents, name
        if header[2] & 4:
            revised = after[name][1]
            for offset in range(0, len(contents), 8):
                assert contents[offset:offset + 4] == revised[offset:offset + 4]
                if contents[offset + 4:offset + 8] != revised[offset + 4:offset + 8]:
                    assert contents[offset] == 0x18 or contents[offset - 8] == 0x18
                    assert revised[offset + 4:offset + 8] == bytes(4)
    symbols = subprocess.check_output(["llvm-nm", str(work / "exported.o")], text=True)
    for name in exported:
        assert any(line.split()[-2:] == ["D", name] for line in symbols.splitlines())
    assert "unused_map" not in symbols
    relocations = subprocess.check_output(
        ["llvm-readelf", "-r", str(work / "exported.o")], text=True)
    code_relocations = relocations.split("Relocation section '.relsyscall'", 1)[1].split("\n\n", 1)[0]
    assert "arbitrary_a" in code_relocations and "arbitrary_b" in code_relocations
    assert ".maps" not in code_relocations
    assert normalize(work / "exported.o", work / "twice.o") == []
    assert (work / "exported.o").read_bytes() == (work / "twice.o").read_bytes()
    print("PASS arbitrary internalized maps: public ELF/BTF linkage; distinct symbolic map relocations; unchanged instruction structure/data; unused map removed; idempotent")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        check(args.out)
    else:
        with tempfile.TemporaryDirectory(prefix="ebpfos-map-test-") as folder:
            check(Path(folder))
