#!/usr/bin/env python3
"""Native differential for resumable scalar loops, including chunk boundaries."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
void retry(volatile uint64_t *remaining, volatile uint64_t *result, uint64_t seed) {
  ++prelude;
  ++remaining;
  ++result;
  const uint64_t factor = seed | 1;
  seed = factor;
  do {
    seed = seed * UINT64_C(6364136223846793005) + factor;
    *result = seed;
    --*remaining;
  } while (*remaining);
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern void retry(volatile uint64_t *, volatile uint64_t *, uint64_t);
extern void baseline(volatile uint64_t *, volatile uint64_t *, uint64_t);
extern uint64_t prelude, baseline_prelude;
static unsigned char frame[64];
static unsigned frame_size, valid, pending, saves;
int bpf_ebpfos_function_step_read(void *dst, unsigned size, void *aux) {
  if (!valid || size != frame_size) return 0;
  memcpy(dst, frame, size); return 1;
}
void bpf_ebpfos_function_step_save(const void *src, unsigned size, void *aux) {
  if (!size || size > sizeof(frame)) __builtin_trap();
  memcpy(frame, src, size); frame_size = size; valid = pending = 1; ++saves;
}
int main(void) {
  uint64_t seed = 7;
  for (unsigned case_id = 0; case_id < 1000; ++case_id) {
    const unsigned edges[] = {1, 63, 64, 65, 128, 129, 1024};
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    uint64_t n = case_id < 7 ? edges[case_id] : seed % 1024 + 1;
    uint64_t a[2] = {77, n}, b[2] = {77, n};
    uint64_t x[2] = {99, 0}, y[2] = {99, 0};
    prelude = baseline_prelude = valid = saves = 0;
    baseline(a, x, seed);
    do { pending = 0; retry(b, y, seed); } while (pending);
    if (memcmp(a, b, sizeof(a)) || memcmp(x, y, sizeof(x)) ||
        a[0] != 77 || x[0] != 99 || prelude != 1 || baseline_prelude != 1 ||
        saves != (n - 1) / 64) {
      fprintf(stderr, "mismatch case=%u n=%llu saves=%u prelude=%llu\n",
              case_id, (unsigned long long)n, saves,
              (unsigned long long)prelude); return 1;
    }
  }
  puts("LOOP_STEPS_DIFFERENTIAL_PASS cases=1000 chunk=64 prelude=once");
}
'''
NEGATIVE = r'''
define void @pointer_state(ptr %start) {
entry:
  br label %loop
loop:
  %p = phi ptr [ %start, %entry ], [ %next, %loop ]
  %next = load volatile ptr, ptr %p
  %again = icmp ne ptr %next, null
  br i1 %again, label %loop, label %exit
exit:
  ret void
}
define void @bounded(ptr %dst) {
entry:
  br label %loop
loop:
  %n = phi i64 [ 0, %entry ], [ %next, %loop ]
  store volatile i64 %n, ptr %dst
  %next = add i64 %n, 1
  %again = icmp ult i64 %next, 16
  br i1 %again, label %loop, label %exit
exit:
  ret void
}
'''
AGGREGATE = r'''
target triple = "x86_64-pc-linux-gnu"
@prelude = global i64 0
define void @retry(ptr %remaining, ptr %result, i64 %seed) {
entry:
  %p = load i64, ptr @prelude
  %pnext = add i64 %p, 1
  store i64 %pnext, ptr @prelude
  %count = getelementptr i64, ptr %remaining, i64 1
  %out = getelementptr i64, ptr %result, i64 1
  %factor = or i64 %seed, 1
  %initial = insertvalue {i64, i1} poison, i64 %factor, 0
  br label %loop
loop:
  %pair = phi {i64, i1} [ %initial, %entry ], [ %nextpair, %loop ]
  %old = extractvalue {i64, i1} %pair, 0
  %product = mul i64 %old, 6364136223846793005
  %next = add i64 %product, %factor
  %partial = insertvalue {i64, i1} poison, i64 %next, 0
  %nextpair = insertvalue {i64, i1} %partial, i1 true, 1
  store volatile i64 %next, ptr %out
  %n = load volatile i64, ptr %count
  %less = add i64 %n, -1
  store volatile i64 %less, ptr %count
  %again = load volatile i64, ptr %count
  %test = icmp ne i64 %again, 0
  br i1 %test, label %loop, label %exit
exit:
  ret void
}
!llvm.module.flags = !{!0}
!0 = !{i32 2, !"Debug Info Version", i32 3}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="p-loop-steps-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "analysis"], text=True).split()
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/loop_steps.cpp", "-o",
            out / "pass.so", *flags, "-Wl,-z,defs")
        (out / "source.c").write_text(SOURCE)
        run("clang", "-O1", "-g", "-emit-llvm", "-S", out / "source.c",
            "-o", out / "source.ll")
        (out / "baseline.c").write_text(SOURCE.replace("retry", "baseline")
                                        .replace("prelude", "baseline_prelude"))
        run("clang", "-O1", "-c", out / "baseline.c", "-o", out / "baseline.o")
        env = dict(os.environ, P_LOOP_ROOT="retry")
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-loop-steps,verify", "-S", out / "source.ll",
            "-o", out / "stepped.ll", env=env)
        if "step.yield:" not in (out / "stepped.ll").read_text():
            raise RuntimeError("scalar retry was not checkpointed")
        run("clang", "-O2", "-c", out / "stepped.ll", "-o", out / "stepped.o")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "stepped.ll", "-o", out / "stepped-bpf.o")
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", out / "harness.c", out / "baseline.o",
            out / "stepped.o", "-o", out / "compare")
        run(out / "compare")
        # The atomic retry's aggregate PHI needs only its observed-value field.
        (out / "aggregate.ll").write_text(AGGREGATE)
        (out / "aggregate-baseline.ll").write_text(
            AGGREGATE.replace("@retry", "@baseline")
                     .replace("@prelude", "@baseline_prelude"))
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-loop-steps,verify", "-S", out / "aggregate.ll",
            "-o", out / "aggregate-stepped.ll", env=env)
        text = (out / "aggregate-stepped.ll").read_text()
        if "step.yield:" not in text or "alloca { i64 }" not in text:
            raise RuntimeError("aggregate retry did not save its live scalar field")
        run("clang", "-O2", "-c", out / "aggregate-baseline.ll",
            "-o", out / "aggregate-baseline.o")
        run("clang", "-O2", "-c", out / "aggregate-stepped.ll",
            "-o", out / "aggregate-stepped.o")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "aggregate-stepped.ll", "-o", out / "aggregate-bpf.o")
        run("clang", "-O2", out / "harness.c", out / "aggregate-baseline.o",
            out / "aggregate-stepped.o", "-o", out / "aggregate-compare")
        run(out / "aggregate-compare")
        (out / "negative.ll").write_text(NEGATIVE)
        for root in ("pointer_state", "bounded"):
            env["P_LOOP_ROOT"] = root
            run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
                "-passes=p-loop-steps,verify", "-S", out / "negative.ll",
                "-o", out / "negative-out.ll", env=env)
            if "step.yield:" in (out / "negative-out.ll").read_text():
                raise RuntimeError("unsupported loop was checkpointed: " + root)


if __name__ == "__main__":
    main()
