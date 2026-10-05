#!/usr/bin/env python3
"""Compare bounded source inner loops with LLVM numeric-iterator lowering."""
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
  uint64_t value = seed;
  while (*remaining) {
#ifdef THIRD_LEVEL
    #pragma clang loop unroll(disable)
    for (unsigned middle = 0; middle < 2 + (seed & 3); ++middle) {
#endif
      volatile uint32_t local[3] = {value, value + 5, value - 11};
      #pragma clang loop unroll(disable)
      for (unsigned inner = 0; inner < 3; ++inner) {
#ifdef RETURN_EXIT
        if (inner == (seed & 3)) return;
#endif
#ifdef BREAK_EXIT
        if (inner == (seed & 3)) break;
#endif
        value = (value ^ local[inner]) * UINT64_C(6364136223846793005) + inner;
        local[inner] = value;
        *out = value;
      }
#ifdef SIBLING_LOOP
      #pragma clang loop unroll(disable)
      for (unsigned inner = 0; inner < 5; ++inner) {
        value = value * UINT64_C(6364136223846793005) + seed + inner;
        *out = value;
      }
#endif
#ifdef THIRD_LEVEL
    }
#endif
    --*remaining;
  }
  out[1] = value;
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
static unsigned starts, finishes, active, advances;
static struct iterator *first;
int bpf_iter_num_new(struct iterator *it, int start, int end) {
  if (start || (end != 2 && end != 4) || active) __builtin_trap();
  if (first && first != it) __builtin_trap();
  first = it;
  it->current = start - 1; it->end = end;
  ++starts; ++active; return 0;
}
int *bpf_iter_num_next(struct iterator *it) {
  if (!active) __builtin_trap();
  ++advances;
  if (it->current + 1 >= it->end) return 0;
  ++it->current; return &it->current;
}
void bpf_iter_num_destroy(struct iterator *it) {
  if (active != 1) __builtin_trap();
  --active; ++finishes; it->current = it->end = 0;
}
int main(void) {
  uint64_t seed = UINT64_C(0xb031efd328647aec);
  for (unsigned id = 0; id < 1000; ++id) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    uint64_t a = id < 8 ? id : seed % 8, b = a;
    uint64_t x[2] = {99,55}, y[2] = {99,55};
    prelude = baseline_prelude = starts = finishes = active = advances = 0;
    first = 0;
    baseline(&a, x, seed); retry(&b, y, seed);
    if (a != b || memcmp(x,y,sizeof(x)) || prelude != 1 || baseline_prelude != 1 ||
        starts != finishes || active || starts == 0 && id && id < 8) {
      fprintf(stderr,"nested mismatch case=%u starts=%u finishes=%u active=%u\n",
              id,starts,finishes,active); return 1;
    }
  }
  puts("LOOP_NESTED_NATIVE_PASS comparisons=1000 scopes=balanced");
}
'''


def run(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="p-nested-iterators-") as temporary:
        work = Path(temporary)
        plugin = os.environ.get("P_NESTED_LOOP_PLUGIN")
        if not plugin:
            flags = subprocess.check_output(
                ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes", "analysis"],
                text=True).split()
            plugin = work / "loops.so"
            run("clang++", "-shared", "-fPIC", ROOT / "tools/componentizer/plan/loop_steps.cpp",
                "-o", plugin, *flags, "-Wl,-z,defs")
        (work / "source.c").write_text(SOURCE)
        (work / "harness.c").write_text(HARNESS)
        for options in ([], ["-DTHIRD_LEVEL"], ["-DSIBLING_LOOP"],
                        ["-DBREAK_EXIT"], ["-DRETURN_EXIT"],
                        ["-DTHIRD_LEVEL", "-DBREAK_EXIT", "-DSIBLING_LOOP"],
                        ["-DTHIRD_LEVEL", "-DRETURN_EXIT", "-DSIBLING_LOOP"]):
            run("clang", "-O1", "-g", *options, "-emit-llvm", "-c", work / "source.c",
                "-o", work / "source.bc")
            run("clang", "-O1", *options, "-Dretry=baseline", "-Dprelude=baseline_prelude",
                "-c", work / "source.c", "-o", work / "baseline.o")
            result = run("opt", f"-load-pass-plugin={plugin}",
                         "-passes=function(loop-simplify,lcssa),p-loop-iterators,verify",
                         work / "source.bc", "-o", work / "lifted.bc",
                         env=dict(os.environ, P_LOOP_ROOT="retry"), capture_output=True, text=True)
            if "P_LOOP_ITERATOR" not in result.stderr:
                raise RuntimeError("source inner loop was not lowered")
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", work / "lifted.bc",
                "-o", work / "lifted-bpf.o")
            run("clang", "-O2", "-c", work / "lifted.bc", "-o", work / "lifted.o")
            run("cc", "-O2", work / "harness.c", work / "baseline.o", work / "lifted.o",
                "-o", work / "compare")
            run(work / "compare")
        print("LOOP_NESTED_PASS fixtures=7 comparisons=7000")


if __name__ == "__main__":
    main()
