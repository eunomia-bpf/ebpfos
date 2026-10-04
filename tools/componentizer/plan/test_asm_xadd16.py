#!/usr/bin/env python3
"""Compare MC XADD16rm lifting with native x86 for the old value and memory."""
from pathlib import Path
import os
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
C_SOURCE = r'''
#include <stdint.h>
uint16_t lifted_xadd16(uint16_t *p, uint16_t n) {
    asm volatile("xaddw %0, %1" : "+r"(n), "+m"(*p) :: "memory");
    return n;
}
uint16_t lifted_lock_xadd16(uint16_t *p, uint16_t n) {
    asm volatile("lock xaddw %0, %1" : "+r"(n), "+m"(*p) :: "memory");
    return n;
}
__attribute__((section(".data..percpu"))) uint16_t xadd16_pcpu;
uint16_t lifted_gs_xadd16(uint16_t n) {
    asm volatile("xaddw %0, %%gs:%1" : "+r"(n), "+m"(xadd16_pcpu) :: "memory");
    return n;
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
uint16_t bpf_ebpfos_effect_atomic_fetch_add16(void *ptr, uint32_t size,
                                               uint16_t value) {
    if (!ptr || size != sizeof(uint16_t)) return 0;
    return __atomic_fetch_add((uint16_t *)ptr, value, __ATOMIC_SEQ_CST);
}
uint16_t lifted_xadd16(uint16_t *, uint16_t), native_xadd16(uint16_t *, uint16_t);
uint16_t lifted_lock_xadd16(uint16_t *, uint16_t);
uint16_t native_lock_xadd16(uint16_t *, uint16_t);
static uint64_t seed = 0x39a275419acb5d11ULL;
static uint64_t next(void) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
    for (unsigned i = 0; i < 100000; ++i) {
        uint16_t initial = next(), delta = next(), a = initial, b = initial;
        uint16_t x = lifted_xadd16(&a, delta), y = native_xadd16(&b, delta);
        if (x != y || a != b) {
            fprintf(stderr, "XADD16rm mismatch at %u\n", i); return 1;
        }
        a = b = initial;
        x = lifted_lock_xadd16(&a, delta);
        y = native_lock_xadd16(&b, delta);
        if (x != y || a != b) {
            fprintf(stderr, "locked XADD16rm mismatch at %u\n", i); return 1;
        }
    }
    puts("XADD16rm locked/unlocked: 100000 native differential inputs each");
    return 0;
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-xadd16-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        run("clang++", "-fPIC", "-shared", SOURCE, "-o", out / "pass.so",
            *flags, "-Wl,-z,defs")
        (out / "source.c").write_text(C_SOURCE)
        (out / "native.c").write_text(C_SOURCE.replace("lifted_", "native_"))
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O1", "-g", "-S", "-emit-llvm", out / "source.c",
            "-o", out / "input.ll")
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "input.ll", "-o",
            out / "lifted.ll", env=dict(os.environ, P_X86_TABLE="/dev/null"))
        lifted = (out / "lifted.ll").read_text()
        if (" asm " in lifted or
                lifted.count("@bpf_ebpfos_effect_atomic_fetch_add16") < 4 or
                "inttoptr (i64 154 to ptr)" not in lifted):
            raise RuntimeError("XADD16rm calls must lift; GS must use this-CPU helper")
        run("clang", "-O1", out / "lifted.ll", out / "native.c",
            out / "harness.c", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
