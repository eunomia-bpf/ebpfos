#!/usr/bin/env python3
"""Native-section imports must observe live updates, not their initializer."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory() as folder:
        p = Path(folder)
        run("clang++-18", "-shared", "-fPIC", "-O2",
            *subprocess.check_output(["llvm-config-18", "--cxxflags"], text=True).split(),
            ROOT / "tools/componentizer/native_globals_pass.cpp", "-o", p / "pass.so",
            *subprocess.check_output(["llvm-config-18", "--ldflags", "--system-libs",
                                     "--libs", "core", "passes"], text=True).split())
        (p / "unit.c").write_text('''
struct state { unsigned long a, b; };
struct state sample_state __attribute__((section("arbitrary_native_state"))) = {7, 9};
unsigned long sample_read(void) { return sample_state.a * 3 + sample_state.b; }
''')
        (p / "native.c").write_text('''
struct state { unsigned long a, b; };
struct state sample_state;
extern unsigned long sample_read(void);
int main(void) {
    for (unsigned long i = 0; i < 257; ++i) {
        sample_state.a = i; sample_state.b = 1000 - i;
        if (sample_read() != 2 * i + 1000) return 1;
    }
    return 0;
}
''')
        (p / "symbols.tsv").write_text("sample_state ffffffff81001000\n")
        run("clang-18", "-O1", "-g", "-emit-llvm", "-c", p / "unit.c", "-o", p / "unit.bc")
        env = dict(os.environ, EBPFOS_NATIVE_ADDRESSES=str(p / "symbols.tsv"))
        run("opt-18", "-load-pass-plugin=" + str(p / "pass.so"),
            "-passes=ebpfos-native-globals,verify", p / "unit.bc", "-o", p / "import.bc", env=env)
        run("clang-18", p / "import.bc", p / "native.c", "-o", p / "test")
        run(p / "test")
        # Emit real BPF extern BTF too; an x86 link alone cannot test its ABI.
        run("llc-18", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", p / "import.bc", "-o", p / "import.o")
        symbols = subprocess.check_output(["llvm-nm-18", "--undefined-only", str(p / "import.o")], text=True)
        assert "sample_state" in symbols
        print("257 live updates passed; BPF native extern emitted")


if __name__ == "__main__":
    main()
