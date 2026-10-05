#!/usr/bin/env python3
"""Compare source loops and C++ numeric-iterator lowering natively."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
void retry(volatile uint64_t *remaining, volatile uint64_t *out, uint64_t seed) {
  ++prelude;
  ++remaining; ++out;
#ifdef BYPASS_LOOP
  if (!seed) return;
#endif
  uint64_t value = seed, i = 0;
#ifdef STACK_INDEX
  volatile uint32_t local[3] = {seed, seed ^ 0x55, seed + 0x99};
#endif
#ifdef AFFINE_STATE
  int32_t descending = ITERATIONS * 3;
#endif
  do {
#ifdef EARLY_EXIT
    if (i == seed) {
#ifdef BREAK_EXIT
      break;
#else
      return;
#endif
    }
#endif
    if (i & 1) value ^= seed;
    else value += UINT64_C(0x123456789);
#ifdef STACK_INDEX
    value ^= local[i];
    local[i] = value;
#endif
#ifdef AFFINE_STATE
    value += descending;
    descending -= 3;
#endif
    *out = value;
    --*remaining;
    ++i;
  } while (i < ITERATIONS
#ifdef VARIABLE_STOP
           && i < (seed & 511) + 1
#endif
           );
  out[1] = value;
#ifdef MULTIPLE_LOOPS
  for (uint64_t j = 0; j < ITERATIONS; ++j) {
    value = value * UINT64_C(6364136223846793005) + seed + j;
    *out = value;
    --*remaining;
  }
  out[1] = value;
#endif
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern void retry(volatile uint64_t *, volatile uint64_t *, uint64_t);
extern void baseline(volatile uint64_t *, volatile uint64_t *, uint64_t);
extern uint64_t prelude, baseline_prelude;
struct iterator { int current, end; };
static unsigned starts, advances, finishes;
int bpf_iter_num_new(struct iterator *it, int start, int end) {
  unsigned maximum = ITERATIONS;
#ifdef VARIABLE_STOP
#ifdef MULTIPLE_LOOPS
  if (starts == 0)
#endif
  if (maximum > 512) maximum = 512;
#endif
  if (start != 0 || end != maximum - 1) __builtin_trap();
  it->current = start - 1; it->end = end; ++starts; return 0;
}
int *bpf_iter_num_next(struct iterator *it) {
  ++advances;
  if (it->current + 1 >= it->end) return 0;
  ++it->current; return &it->current;
}
void bpf_iter_num_destroy(struct iterator *it) {
  it->current = it->end = 0; ++finishes;
}
int main(void) {
  uint64_t seed = 7;
  for (unsigned id = 0; id < 1000; ++id) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
#ifdef EARLY_EXIT
    static const uint64_t edges[] = {0, 1, 63, 64, 65, 256, 257, 1024};
    seed = id < sizeof(edges) / sizeof(*edges) ? edges[id] : seed & 1023;
#endif
    uint64_t a[2] = {77, seed}, b[2] = {77, seed};
    uint64_t x[3] = {99, 0, 55}, y[3] = {99, 0, 55};
    prelude = baseline_prelude = starts = advances = finishes = 0;
    baseline(a, x, seed); retry(b, y, seed);
    unsigned iterations = ITERATIONS;
#ifdef VARIABLE_STOP
    if (iterations > (seed & 511) + 1) iterations = (seed & 511) + 1;
#endif
    unsigned scopes = 1, expected_advances = iterations - 1;
#ifdef EARLY_EXIT
    int early = seed < iterations;
    if (early) expected_advances = seed;
#endif
#ifdef MULTIPLE_LOOPS
#if defined(EARLY_EXIT) && !defined(BREAK_EXIT)
    if (!early) {
#endif
    scopes = 2;
    expected_advances += ITERATIONS - 1;
#if defined(EARLY_EXIT) && !defined(BREAK_EXIT)
    }
#endif
#endif
#ifdef BYPASS_LOOP
    if (!seed) scopes = expected_advances = 0;
#endif
    if (memcmp(a, b, sizeof(a)) || memcmp(x, y, sizeof(x)) ||
        prelude != 1 || baseline_prelude != 1 || starts != scopes ||
        finishes != scopes || advances != expected_advances) {
      fprintf(stderr, "mismatch case=%u starts=%u advances=%u finishes=%u\n",
              id, starts, advances, finishes); return 1;
    }
  }
  printf("LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=%u max_scopes=%u\n", ITERATIONS,
#ifdef MULTIPLE_LOOPS
         2U
#else
         1U
#endif
         );
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="p-iterators-") as temporary:
        work = Path(temporary)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes", "analysis"],
            text=True).split()
        run("clang++", "-fPIC", "-shared", ROOT / "tools/componentizer/plan/loop_steps.cpp",
            "-o", work / "pass.so", *flags, "-Wl,-z,defs")
        (work / "source.c").write_text(SOURCE)
        (work / "harness.c").write_text(HARNESS)
        for count, extra in ((3, ["-DSTACK_INDEX"]), (63, []), (257, []), (1024, []),
                             (1024, ["-DAFFINE_STATE", "-DVARIABLE_STOP"]),
                             (257, ["-DMULTIPLE_LOOPS"]),
                             (1024, ["-DMULTIPLE_LOOPS", "-DAFFINE_STATE", "-DVARIABLE_STOP"]),
                             (257, ["-DEARLY_EXIT"]),
                             (1024, ["-DEARLY_EXIT", "-DVARIABLE_STOP", "-DAFFINE_STATE"]),
                             (257, ["-DEARLY_EXIT", "-DMULTIPLE_LOOPS"]),
                             (257, ["-DEARLY_EXIT", "-DBREAK_EXIT"]),
                             (257, ["-DEARLY_EXIT", "-DBYPASS_LOOP"])):
            run("clang", "-O1", "-g", f"-DITERATIONS={count}", *extra, "-emit-llvm", "-c",
                work / "source.c", "-o", work / "source.bc")
            run("clang", "-O1", f"-DITERATIONS={count}", *extra, "-Dretry=baseline",
                "-Dprelude=baseline_prelude", "-c", work / "source.c", "-o", work / "baseline.o")
            run("opt", f"-load-pass-plugin={work}/pass.so",
                "-passes=function(loop-simplify,lcssa),p-loop-iterators,p-loop-steps,verify", work / "source.bc",
                "-o", work / "lifted.bc", env=dict(os.environ, P_LOOP_ROOT="retry"))
            run("clang", "-O2", "-c", work / "lifted.bc", "-o", work / "lifted.o")
            run("cc", "-O2", f"-DITERATIONS={count}", *extra, work / "harness.c",
                work / "baseline.o", work / "lifted.o", "-o", work / "native")
            run(work / "native")
        for options in (("-DITERATIONS=70368744177666ULL",),):
            run("clang", "-O1", "-g", *options, "-emit-llvm", "-c", work / "source.c",
                "-o", work / "source.bc")
            run("opt", f"-load-pass-plugin={work}/pass.so", "-passes=p-loop-iterators,verify",
                work / "source.bc", "-S", "-o", work / "negative.ll",
                env=dict(os.environ, P_LOOP_ROOT="retry"))
            if "bpf_iter_num" in (work / "negative.ll").read_text():
                raise RuntimeError("unsupported loop changed")
        print("LOOP_ITERATORS_NEGATIVE_PASS oversized_bound")


if __name__ == "__main__":
    main()
