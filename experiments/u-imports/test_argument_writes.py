#!/usr/bin/env python3
"""Bounded scalar argument effects require trusted, exact BTF struct inputs."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main(image):
    with tempfile.TemporaryDirectory(dir=ROOT / ".build") as directory:
        work = Path(directory)
        splitter, authority = work / "split", work / "authority"
        flags = subprocess.check_output([
            "llvm-config", "--cxxflags", "--ldflags", "--libs", "core",
            "irreader", "bitwriter", "transformutils", "ipo", "analysis"],
            text=True).split()
        run("clang++", ROOT / "tools/componentizer/whole_kernel/split.cpp",
            "-o", splitter, *flags, "-Wl,-z,defs")
        run("sh", ROOT / "tools/componentizer/imports/build-cut-register.sh", authority)
        source = work / "test.c"
        source.write_text('''
struct object { int value; void *pointer; };
int global;
extern int unknown(void);
int scalar(struct object *p) { p->value = 1; return 0; }
void void_scalar(struct object *p) { p->value = 2; }
int pointer(struct object *p) { p->pointer = p; return 0; }
int escape(struct object *p) { p->value = (unsigned long)p; return 0; }
int outside(struct object *p) { p->value = 1; global = 1; return 0; }
int volatile_store(struct object *p) { *(volatile int *)&p->value = 1; return 0; }
int atomic_store(struct object *p) { __atomic_store_n(&p->value, 1, 0); return 0; }
int dynamic(struct object *p, int i) { p[i].value = 1; return 0; }
int unknown_call(struct object *p) { p->value = 1; return unknown(); }
int recursive(struct object *p, int n) { p->value = n; return n ? recursive(p,n-1) : 0; }
''')
        ir = work / "test.bc"
        # O0 retains the recursion and all rejected effects; argument spill
        # pointer stores are deliberately rejected, so promote locals first.
        run("clang", "-O0", "-Xclang", "-disable-O0-optnone", "-g",
            "-emit-llvm", "-c", source, "-o", ir)
        run("opt", "-passes=mem2reg", ir, "-o", ir)
        names = ["scalar", "void_scalar", "pointer", "escape", "outside", "volatile_store",
                 "atomic_store", "dynamic", "unknown_call", "recursive"]
        addresses, btf = work / "addresses", work / "btf-functions"
        addresses.write_text("".join(name + " ffffffff81001000\n" for name in names))
        btf.write_text("".join(name + "\n" for name in names))
        proof = work / "effects.tsv"
        run(splitter, "--input", ir, "--out", work / "cut", "--count=0",
            "--native-addresses", addresses, "--native-btf-functions", btf,
            "--argument-writes", proof)
        assert {row["symbol"] for row in rows(proof)} == {"scalar", "void_scalar"}
        assert all(row["argument"] == "0" and row["offset"] == "0" and
                   row["bytes"] == "4" for row in rows(proof))

        # Actual image BTF: a void timespec64 setter is eligible only when
        # every emitted offset fits its typed argument. This is a host
        # classifier fixture, not a claim about the native body's effects.
        symbol = "ktime_get_coarse_real_ts64_mg"
        bindings, include, report = (work / name for name in
                                    ("bindings.tsv", "imports.inc", "report.tsv"))
        bindings.write_text("id\tcallee\tbinding\tnative_address\n1\t" + symbol +
                            "\tnative_candidate\t0\n")
        for offset, size, argument, eligible in [(0, 8, 0, True), (16, 8, 0, False),
                                                 (0, 3, 0, False), (0, 8, 1, False)]:
            proof.write_text("symbol\targument\toffset\tbytes\n" +
                             f"{symbol}\t{argument}\t{offset}\t{size}\n")
            run(authority, image, bindings, include, report, "175",
                "--program-type", "TRACING", "--argument-writes", proof)
            status = rows(report)[0]["status"]
            assert status == ("eligible" if eligible else "unbounded_argument_write"), status
            assert (rows(report)[0]["flags"] == "4") == eligible
            assert "KF_TRUSTED_ARGS" not in include.read_text()
    print("scalar effects, rejected contexts, BTF bounds and trusted arguments: pass")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
