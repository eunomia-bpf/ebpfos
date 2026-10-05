#!/usr/bin/env python3
"""Native differential for resumable scalar and affine pointer loops."""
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
STATELESS = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
void retry(volatile uint64_t *remaining, volatile uint64_t *result, uint64_t seed) {
  ++prelude;
  ++remaining; ++result;
  do {
    *result = *result * UINT64_C(6364136223846793005) + (seed | 1);
    --*remaining;
  } while (*remaining);
}
'''
SNAPSHOT = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
void retry(volatile uint64_t *remaining, volatile uint64_t *result, uint64_t seed) {
  ++prelude;
  ++remaining; ++result;
  const uint64_t factor = *remaining + seed;
  do {
    seed = seed * UINT64_C(6364136223846793005) + factor;
    *result = seed;
    --*remaining;
  } while (*remaining);
  *result ^= factor;
}
'''
DERIVED = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
void retry(volatile uint64_t *remaining, volatile uint64_t *result, uint64_t seed) {
  ++prelude; ++remaining; ++result;
#ifdef WIDE_BOUND
  const uint64_t limit = (UINT64_C(1) << 23) + 2;
  const uint64_t initial = limit - *remaining;
#else
  const uint64_t limit = *remaining;
  const uint64_t initial = 0;
#endif
  for (uint64_t i = initial; i < limit; ++i) {
    seed = seed * UINT64_C(6364136223846793005) + (seed | 1);
    *result = seed;
    --*remaining;
  }
  *result ^= limit;
}
'''
POINTER = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
void retry(volatile uint64_t *remaining, volatile uint64_t *result, uint64_t seed) {
  ++prelude; ++remaining; ++result;
  volatile uint64_t *p = result;
#ifdef REVERSE
  p += 1023;
#endif
#ifdef COPY
  volatile uint64_t *src = remaining + 1;
#endif
  do {
#ifdef COPY
    seed ^= *src++;
#endif
    seed = seed * UINT64_C(6364136223846793005) + (seed | 1);
    *p = seed;
#ifdef REVERSE
    --p;
#else
    ++p;
#endif
    --*remaining;
  } while (*remaining);
#ifdef REVERSE
  p[1] ^= seed | 1;
#else
  p[-1] ^= seed | 1;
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
define void @loaded_base(ptr %slot) {
entry:
  %base = load ptr, ptr %slot
  br label %loop
loop:
  %p = phi ptr [ %base, %entry ], [ %next, %loop ]
  %next = getelementptr i8, ptr %p, i64 1
  %again = load volatile i1, ptr %slot
  br i1 %again, label %loop, label %exit
exit:
  ret void
}
define void @loaded_pointer(ptr %input, ptr %out) {
entry:
  %snapshot = load volatile ptr, ptr %input
  br label %loop
loop:
  %n = phi i64 [ 0, %entry ], [ %next, %loop ]
  %next = add i64 %n, 1
  %again = load volatile i1, ptr %input
  br i1 %again, label %loop, label %exit
exit:
  store ptr %snapshot, ptr %out
  ret void
}
declare void @consume(i64, i64, i64, i64, i64, i64, i64, i64, i64)
define void @oversized_snapshot(ptr %input) {
entry:
  %s0 = load volatile i64, ptr %input
  %s1 = load volatile i64, ptr %input
  %s2 = load volatile i64, ptr %input
  %s3 = load volatile i64, ptr %input
  %s4 = load volatile i64, ptr %input
  %s5 = load volatile i64, ptr %input
  %s6 = load volatile i64, ptr %input
  %s7 = load volatile i64, ptr %input
  %s8 = load volatile i64, ptr %input
  br label %loop
loop:
  call void @consume(i64 %s0, i64 %s1, i64 %s2, i64 %s3, i64 %s4, i64 %s5, i64 %s6, i64 %s7, i64 %s8)
  %again = load volatile i1, ptr %input
  br i1 %again, label %loop, label %exit
exit:
  ret void
}
define void @nested_root(ptr %input) {
entry:
  br label %loop
loop:
  %n = phi i64 [ 0, %entry ], [ %next, %loop ]
  %next = add i64 %n, 1
  store volatile i64 %n, ptr %input
  %again = load volatile i1, ptr %input
  br i1 %again, label %loop, label %exit
exit:
  ret void
}
define i32 @nested_entry(ptr %ctx) section "raw_tracepoint" {
  call void @nested_root(ptr %ctx)
  ret i32 0
}
define i32 @ordinary_caller(ptr %ctx) {
  %result = call i32 @nested_entry(ptr %ctx)
  ret i32 %result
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
MULTIBLOCK = r'''
#include <stdint.h>
uint64_t prelude;
__attribute__((noinline))
uint64_t retry(volatile uint64_t *remaining, volatile uint64_t *result,
               uint64_t seed, uint64_t stop) {
  ++prelude;
  ++remaining; ++result;
  const uint64_t factor = seed | 1;
  seed = factor;
  if (*remaining) do {
    seed = seed * UINT64_C(6364136223846793005) + factor;
    if (seed & 8) *result = seed;
    else *result = seed ^ factor;
    --*remaining;
    if (*remaining == stop) break;
  } while (*remaining);
  return seed * 3 + factor;
}
'''
RESULT_HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern uint64_t baseline(volatile uint64_t *, volatile uint64_t *, uint64_t, uint64_t);
extern int ebpfos_function_entry(uint64_t *);
extern uint64_t prelude, baseline_prelude;
static unsigned char frame[64];
static unsigned frame_size, valid, pending, saves, publications;
static uint64_t published;
void *ebpfos_function_arg_0(uint64_t token) {
  return (void *)(uintptr_t)((uint64_t *)(uintptr_t)token)[0];
}
void *ebpfos_function_arg_1(uint64_t token) {
  return (void *)(uintptr_t)((uint64_t *)(uintptr_t)token)[1];
}
void ebpfos_function_output(uint64_t token, uint64_t value) {
  ++publications; published = value;
}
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
    const unsigned edges[] = {0, 1, 63, 64, 65, 128, 129, 1024};
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    uint64_t n = case_id < 8 ? edges[case_id] : seed % 1024 + 1;
    uint64_t stop = n && case_id > 7 && case_id % 3 == 0 ? seed % n : 0;
    uint64_t a[2] = {77, n}, b[2] = {77, n};
    uint64_t x[2] = {99, 0}, y[2] = {99, 0};
    uint64_t ctx[12] = {(uintptr_t)b, (uintptr_t)y, seed, stop};
    ctx[11] = (uintptr_t)ctx;
    prelude = baseline_prelude = valid = saves = publications = 0;
    uint64_t expected = baseline(a, x, seed, stop);
    do {
      pending = 0;
      if (ebpfos_function_entry(ctx)) return 1;
      if (pending && publications) {
        fputs("yield published an incomplete result\n", stderr); return 1;
      }
    } while (pending);
    unsigned iterations = n - stop;
    unsigned expected_saves = iterations ? (iterations - 1) / 64 : 0;
    if (memcmp(a, b, sizeof(a)) || memcmp(x, y, sizeof(x)) ||
        a[0] != 77 || x[0] != 99 || prelude != 1 || baseline_prelude != 1 ||
        saves != expected_saves || publications != 1 || published != expected) {
      fprintf(stderr, "result mismatch case=%u n=%llu saves=%u\n",
              case_id, (unsigned long long)n, saves); return 1;
    }
  }
  puts("LOOP_CFG_DIFFERENTIAL_PASS cases=1000 result=final-only exits=early-and-normal");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def checkpoint_entry(source, plugin, root, output):
    run("opt", "-load-pass-plugin=" + str(plugin),
        "-passes=p-loop-steps,verify", source, "-o", output,
        env=dict(os.environ, P_LOOP_ROOT=root))


def compile_entry(output, scalar=False):
    # The fixed C fixture replaces the deleted Python product generator.
    run("clang", "-O1", "-g", "-emit-llvm", "-c",
        *(["-DSCALAR_RESULT"] if scalar else []),
        ROOT / "experiments/p-planner/loop-steps/native-entry.c", "-o", output)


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
        # Bind the same fixture pointers on every resume; compare the entire
        # updated memory with the original, including the prelude count.
        compile_entry(out / "entry.bc")
        run("llvm-link", out / "stepped.ll", out / "entry.bc",
            "-o", out / "entry-linked.bc")
        checkpoint_entry(out / "entry-linked.bc", out / "pass.so", "retry",
                         out / "entry-stepped.bc")
        run("clang", "-O2", "-c", out / "entry-stepped.bc",
            "-o", out / "entry-stepped.o")
        helpers = r'''
extern int ebpfos_function_entry(uint64_t *);
void *ebpfos_function_arg_0(uint64_t token) {
  return (void *)(uintptr_t)((uint64_t *)(uintptr_t)token)[0];
}
void *ebpfos_function_arg_1(uint64_t token) {
  return (void *)(uintptr_t)((uint64_t *)(uintptr_t)token)[1];
}
void ebpfos_function_output(uint64_t token, uint64_t value) {}
'''
        harness = HARNESS.replace("static unsigned char frame[64];",
                                  helpers + "\nstatic unsigned char frame[64];")
        harness = harness.replace("retry(b, y, seed);", r'''
          uint64_t ctx[12] = {(uintptr_t)b, (uintptr_t)y, seed};
          ctx[11] = (uintptr_t)ctx;
          if (ebpfos_function_entry(ctx)) return 1;
        ''')
        harness = harness.replace("LOOP_STEPS_DIFFERENTIAL_PASS",
                                  "LOOP_ENTRY_DIFFERENTIAL_PASS")
        (out / "entry-harness.c").write_text(harness)
        run("clang", "-O2", out / "entry-harness.c", out / "baseline.o",
            out / "entry-stepped.o", "-o", out / "entry-compare")
        run(out / "entry-compare")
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
        (out / "cfg.c").write_text(MULTIBLOCK)
        (out / "cfg-baseline.c").write_text(
            MULTIBLOCK.replace("retry", "baseline")
                      .replace("prelude", "baseline_prelude"))
        run("clang", "-O1", "-g", "-emit-llvm", "-S", out / "cfg.c",
            "-o", out / "cfg.ll")
        run("clang", "-O1", "-c", out / "cfg-baseline.c",
            "-o", out / "cfg-baseline.o")
        compile_entry(out / "cfg-entry.bc", scalar=True)
        run("llvm-link", out / "cfg.ll", out / "cfg-entry.bc",
            "-o", out / "cfg-linked.bc")
        checkpoint_entry(out / "cfg-linked.bc", out / "pass.so", "retry",
                         out / "cfg-stepped.bc")
        run("llvm-dis", out / "cfg-stepped.bc", "-o", out / "cfg-stepped.ll")
        if "step.return:" not in (out / "cfg-stepped.ll").read_text():
            raise RuntimeError("multi-block result root was not checkpointed")
        run("clang", "-O2", "-c", out / "cfg-stepped.bc",
            "-o", out / "cfg-stepped.o")
        (out / "cfg-harness.c").write_text(RESULT_HARNESS)
        run("clang", "-O2", out / "cfg-harness.c", out / "cfg-baseline.o",
            out / "cfg-stepped.o", "-o", out / "cfg-compare")
        run(out / "cfg-compare")
        run("opt", "-passes=always-inline,verify", out / "cfg-stepped.bc",
            "-o", out / "cfg-inlined.bc")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "cfg-inlined.bc", "-o", out / "cfg-bpf.o")
        (out / "stateless.c").write_text(STATELESS)
        (out / "stateless-baseline.c").write_text(
            STATELESS.replace("retry", "baseline")
                     .replace("prelude", "baseline_prelude"))
        run("clang", "-O1", "-g", "-emit-llvm", "-c", out / "stateless.c",
            "-o", out / "stateless.bc")
        run("clang", "-O1", "-c", out / "stateless-baseline.c",
            "-o", out / "stateless-baseline.o")
        run("llvm-link", out / "stateless.bc", out / "entry.bc",
            "-o", out / "stateless-linked.bc")
        checkpoint_entry(out / "stateless-linked.bc", out / "pass.so", "retry",
                         out / "stateless-stepped.bc")
        run("llvm-dis", out / "stateless-stepped.bc", "-o", out / "stateless.ll")
        if "alloca { i8 }" not in (out / "stateless.ll").read_text():
            raise RuntimeError("memory-only retry did not use a one-byte marker")
        run("clang", "-O2", "-c", out / "stateless-stepped.bc",
            "-o", out / "stateless-stepped.o")
        (out / "stateless-harness.c").write_text(
            harness.replace("LOOP_ENTRY_DIFFERENTIAL_PASS", "LOOP_MEMORY_DIFFERENTIAL_PASS"))
        run("clang", "-O2", out / "stateless-harness.c", out / "stateless-baseline.o",
            out / "stateless-stepped.o", "-o", out / "stateless-compare")
        run(out / "stateless-compare")
        run("opt", "-passes=always-inline,verify", out / "stateless-stepped.bc",
            "-o", out / "stateless-inlined.bc")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "stateless-inlined.bc", "-o", out / "stateless-bpf.o")
        (out / "snapshot.c").write_text(SNAPSHOT)
        (out / "snapshot-baseline.c").write_text(
            SNAPSHOT.replace("retry", "baseline").replace("prelude", "baseline_prelude"))
        run("clang", "-O1", "-g", "-emit-llvm", "-c", out / "snapshot.c",
            "-o", out / "snapshot.bc")
        run("clang", "-O1", "-c", out / "snapshot-baseline.c",
            "-o", out / "snapshot-baseline.o")
        run("llvm-link", out / "snapshot.bc", out / "entry.bc",
            "-o", out / "snapshot-linked.bc")
        checkpoint_entry(out / "snapshot-linked.bc", out / "pass.so", "retry",
                         out / "snapshot-stepped.bc")
        run("llvm-dis", out / "snapshot-stepped.bc", "-o", out / "snapshot.ll")
        if "step.yield:" not in (out / "snapshot.ll").read_text():
            raise RuntimeError("scalar snapshot was not checkpointed")
        run("clang", "-O2", "-c", out / "snapshot-stepped.bc",
            "-o", out / "snapshot-stepped.o")
        (out / "snapshot-harness.c").write_text(
            harness.replace("LOOP_ENTRY_DIFFERENTIAL_PASS", "LOOP_SNAPSHOT_DIFFERENTIAL_PASS"))
        run("clang", "-O2", out / "snapshot-harness.c", out / "snapshot-baseline.o",
            out / "snapshot-stepped.o", "-o", out / "snapshot-compare")
        run(out / "snapshot-compare")
        run("opt", "-passes=always-inline,verify", out / "snapshot-stepped.bc",
            "-o", out / "snapshot-inlined.bc")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "snapshot-inlined.bc", "-o", out / "snapshot-bpf.o")
        for mode, options in (("dynamic", []), ("wide", ["-DWIDE_BOUND"])):
            (out / "derived.c").write_text(DERIVED)
            run("clang", "-O1", "-g", *options, "-emit-llvm", "-c",
                out / "derived.c", "-o", out / "derived.bc")
            run("clang", "-O1", *options, "-Dretry=baseline",
                "-Dprelude=baseline_prelude", "-c", out / "derived.c",
                "-o", out / "derived-baseline.o")
            run("llvm-link", out / "derived.bc", out / "entry.bc",
                "-o", out / "derived-linked.bc")
            checkpoint_entry(out / "derived-linked.bc", out / "pass.so", "retry",
                             out / "derived-stepped.bc")
            run("clang", "-O2", "-c", out / "derived-stepped.bc",
                "-o", out / "derived-stepped.o")
            derived_harness = harness.replace("{1, 63,", "{0, 1, 63,")
            derived_harness = derived_harness.replace("case_id < 7", "case_id < 8")
            derived_harness = derived_harness.replace("saves != (n - 1) / 64",
                                                      "saves != (n ? (n - 1) / 64 : 0)")
            (out / "derived-harness.c").write_text(derived_harness.replace(
                "LOOP_ENTRY_DIFFERENTIAL_PASS", "LOOP_DERIVED_" + mode.upper() + "_PASS"))
            run("clang", "-O2", out / "derived-harness.c", out / "derived-baseline.o",
                out / "derived-stepped.o", "-o", out / "derived-compare")
            run(out / "derived-compare")
            run("opt", "-passes=always-inline,verify", out / "derived-stepped.bc",
                "-o", out / "derived-inlined.bc")
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                out / "derived-inlined.bc", "-o", out / "derived-bpf.o")
        for mode, options in (("forward", []), ("reverse", ["-DREVERSE"]),
                              ("copy", ["-DCOPY"])):
            (out / "pointer.c").write_text(POINTER)
            run("clang", "-O1", "-g", *options, "-emit-llvm", "-c",
                out / "pointer.c", "-o", out / "pointer.bc")
            run("clang", "-O1", *options, "-Dretry=baseline",
                "-Dprelude=baseline_prelude", "-c", out / "pointer.c",
                "-o", out / "pointer-baseline.o")
            run("llvm-link", out / "pointer.bc", out / "entry.bc",
                "-o", out / "pointer-linked.bc")
            checkpoint_entry(out / "pointer-linked.bc", out / "pass.so", "retry",
                             out / "pointer-stepped.bc")
            run("llvm-dis", out / "pointer-stepped.bc", "-o", out / "pointer.ll")
            if "step.offset" not in (out / "pointer.ll").read_text():
                raise RuntimeError("pointer state was not reconstructed: " + mode)
            run("clang", "-O2", "-c", out / "pointer-stepped.bc",
                "-o", out / "pointer-stepped.o")
            pointer_harness = harness.replace("a[2]", "a[1026]").replace("b[2]", "b[1026]")
            pointer_harness = pointer_harness.replace("x[2]", "x[1026]").replace("y[2]", "y[1026]")
            pointer_harness = pointer_harness.replace("baseline(a, x, seed);", r'''
              for (unsigned j = 2; j < 1026; ++j) a[j] = b[j] = seed ^ (j * 12345);
              x[1025] = y[1025] = 55;
              baseline(a, x, seed);
            ''').replace("a[0] != 77", "x[1025] != 55 || a[0] != 77")
            (out / "pointer-harness.c").write_text(pointer_harness.replace(
                "LOOP_ENTRY_DIFFERENTIAL_PASS", "LOOP_POINTER_" + mode.upper() + "_PASS"))
            run("clang", "-O2", out / "pointer-harness.c", out / "pointer-baseline.o",
                out / "pointer-stepped.o", "-o", out / "pointer-compare")
            run(out / "pointer-compare")
            run("opt", "-passes=always-inline,verify", out / "pointer-stepped.bc",
                "-o", out / "pointer-inlined.bc")
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                out / "pointer-inlined.bc", "-o", out / "pointer-bpf.o")
        (out / "negative.ll").write_text(NEGATIVE)
        for root in ("pointer_state", "loaded_base", "bounded", "loaded_pointer", "oversized_snapshot", "nested_root"):
            env["P_LOOP_ROOT"] = root
            run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
                "-passes=p-loop-steps,verify", "-S", out / "negative.ll",
                "-o", out / "negative-out.ll", env=env)
            if "step.yield:" in (out / "negative-out.ll").read_text():
                raise RuntimeError("unsupported loop was checkpointed: " + root)


if __name__ == "__main__":
    main()
