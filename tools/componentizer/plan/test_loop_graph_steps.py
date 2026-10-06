#!/usr/bin/env python3
"""Differential tests of multi-header continuation state, not a runtime oracle."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
uint64_t prelude;
void retry(volatile uint64_t *control, uint64_t *out, uint64_t seed) {
  ++prelude;
  uint64_t value = seed;
  const uint64_t snapshot = control[2];
  uint64_t outer = 0;
  while (outer < control[0]) {
#ifdef SIBLING
    value = value * UINT64_C(6364136223846793005) + outer;
    ++out[1];
#else
    uint64_t inner = 0;
    while (inner < control[1]) {
#ifdef BREAK
      if (inner == (seed & 127)) break;
#endif
#ifdef RETURN
      if (inner == (seed & 127)) { out[0] = value; return; }
#endif
      value = value * UINT64_C(6364136223846793005) + inner + snapshot;
      ++out[1]; ++inner;
    }
#endif
    value ^= outer; ++outer;
  }
#ifdef SIBLING
  uint64_t inner = 0;
  while (inner < control[1]) {
    value = value * UINT64_C(6364136223846793005) + inner + snapshot;
    ++out[1]; ++inner;
  }
#endif
  out[0] = value;
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern void retry(volatile uint64_t *, uint64_t *, uint64_t);
extern void baseline(volatile uint64_t *, uint64_t *, uint64_t);
extern uint64_t prelude, baseline_prelude;
static unsigned char state[64];
static unsigned bytes, valid, pending, saves;
int bpf_ebpfos_function_step_read(void *dst, unsigned size, void *aux) {
  if (!valid || size != bytes) return 0;
  memcpy(dst, state, size); return 1;
}
void bpf_ebpfos_function_step_save(void *src, unsigned size, void *aux) {
  if (!size || size > 64) __builtin_trap();
  memcpy(state, src, size); bytes = size; valid = pending = 1; ++saves;
}
int main(void) {
  uint64_t seed = 7;
  unsigned total_saves = 0;
  for (unsigned id = 0; id < 1000; ++id) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    const unsigned edges[] = {0,1,63,64,65,127,128,129};
    uint64_t a[3] = {id < 8 ? edges[id] : seed % 140,
                    id < 8 ? edges[7-id] : (seed >> 8) % 140, seed};
    uint64_t b[3]; memcpy(b,a,sizeof(a));
    uint64_t x[2] = {99,0}, y[2] = {99,0};
    prelude = baseline_prelude = valid = saves = 0;
    baseline(a,x,seed);
    do {
      pending = 0; retry(b,y,seed);
      // The source sampled this volatile scalar before any yield.
      b[2] ^= UINT64_C(0xffff0123456789ab);
    } while (pending);
    if (memcmp(x,y,sizeof(x)) || prelude != 1 || baseline_prelude != 1 || saves > 1000) {
      fprintf(stderr,"graph mismatch case=%u saves=%u effects=%llu/%llu\n",id,saves,
          (unsigned long long)x[1],(unsigned long long)y[1]); return 1;
    }
    total_saves += saves;
  }
  if (!total_saves) return 1;
  puts("LOOP_GRAPH_NATIVE_PASS comparisons=1000 effects=once snapshots=retained");
}
'''
POINTER = r'''
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
@prelude = global i64 0
define void @retry(ptr %slot, ptr %out, i64 %seed) {
entry:
  %old = load i64, ptr @prelude
  %once = add i64 %old, 1
  store i64 %once, ptr @prelude
  %base = load volatile ptr, ptr %slot, !ebpfos.btf.pointee !0
  br label %loop
loop:
  %p = phi ptr [ %base, %entry ], [ %next, %loop ], !ebpfos.btf.pointee !0
  %sum = phi i64 [ %seed, %entry ], [ %updated, %loop ]
  %data = getelementptr i8, ptr %p, i64 8
  %value = load volatile i64, ptr %data
  %updated = add i64 %sum, %value
  %next = load volatile ptr, ptr %p, !ebpfos.btf.pointee !0
  %again = icmp ne ptr %next, null
  br i1 %again, label %loop, label %exit
exit:
  store i64 %updated, ptr %out
  ret void
}
!llvm.module.flags = !{!1}
!0 = !{i64 123, i64 0}
!1 = !{i32 2, !"Debug Info Version", i32 3}
'''
POINTER_HARNESS = HARNESS[:HARNESS.index('int main(void)')] + r'''
struct node { struct node *next; uint64_t value; };
void *bpf_rdonly_cast(void *pointer, unsigned id) {
  if (id != 123) __builtin_trap();
  return pointer;
}
int main(void) {
  struct node nodes[1024], replacement = {0,UINT64_C(0xffffffffffffffff)};
  uint64_t seed = 7;
  for (unsigned id = 0; id < 1000; ++id) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    const unsigned edges[] = {1,63,64,65,127,128,129,1024};
    unsigned n = id < 8 ? edges[id] : seed % 1024 + 1;
    for (unsigned i = 0; i < n; ++i) {
      nodes[i].next = i+1 == n ? 0 : &nodes[i+1];
      nodes[i].value = seed ^ i;
    }
    struct node *a = nodes, *b = nodes;
    uint64_t x = 99,y = 99;
    prelude = baseline_prelude = valid = saves = 0;
    baseline((void *)&a,&x,seed);
    do { pending = 0; retry((void *)&b,&y,seed); b = &replacement; } while (pending);
    if (x != y || prelude != 1 || baseline_prelude != 1 || saves != n/64 - !(n%64)) {
      fprintf(stderr,"pointer mismatch n=%u saves=%u\n",n,saves); return 1;
    }
  }
  puts("LOOP_GRAPH_POINTER_PASS comparisons=1000 volatile_pointer=retained");
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix='p-loop-graph-') as tmp:
        work = Path(tmp)
        plugin = os.environ.get('P_GRAPH_PLUGIN')
        if not plugin:
            plugin = work/'loops.so'
            flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags','--libs',
                                             'core','passes','analysis'],text=True).split()
            run('clang++','-shared','-fPIC',ROOT/'tools/componentizer/plan/loop_steps.cpp',
                '-o',plugin,*flags,'-Wl,-z,defs')
        for options in ([],['-DBREAK'],['-DRETURN'],['-DSIBLING']):
            (work/'source.c').write_text(SOURCE)
            (work/'harness.c').write_text(HARNESS)
            run('clang','-O1','-g',*options,'-emit-llvm','-c',work/'source.c','-o',work/'source.bc')
            run('clang','-O1',*options,'-Dretry=baseline','-Dprelude=baseline_prelude',
                '-c',work/'source.c','-o',work/'baseline.o')
            check(work, plugin)
        # The native boolean result is published only after completion,
        # including yields from both the inner and outer source loops.
        boolean = SOURCE.replace('void retry(', '__attribute__((noinline)) _Bool retry(').replace(
            '  out[0] = value;\n}', '  out[0] = value;\n  return value & 1;\n}')
        entry = r'''
uint64_t publications, published;
__attribute__((section("raw_tracepoint")))
int ebpfos_function_entry(uint64_t *args) {
  _Bool result = retry((void *)(uintptr_t)args[0],
                      (void *)(uintptr_t)args[1], args[2]);
  ++publications; published = result; return 0;
}
'''
        (work/'source.c').write_text(boolean + entry)
        run('clang','-O1','-g','-emit-llvm','-c',work/'source.c','-o',work/'source.bc')
        (work/'baseline.c').write_text(boolean)
        run('clang','-O1','-Dretry=baseline','-Dprelude=baseline_prelude',
            '-c',work/'baseline.c','-o',work/'baseline.o')
        harness = HARNESS.replace('extern void baseline(', 'extern _Bool baseline(')
        harness = harness.replace('static unsigned char state[64];',
            'extern int ebpfos_function_entry(uint64_t *);\n'
            'extern uint64_t publications, published;\nstatic unsigned char state[64];')
        harness = harness.replace('    baseline(a,x,seed);',
            '    publications = 0;\n    _Bool expected = baseline(a,x,seed);\n'
            '    uint64_t args[] = {(uintptr_t)b, (uintptr_t)y, seed};')
        harness = harness.replace('pending = 0; retry(b,y,seed);',
                                  'pending = 0; ebpfos_function_entry(args);')
        harness = harness.replace('saves > 1000)',
            'saves > 1000 || publications != 1 || published != expected)')
        (work/'harness.c').write_text(harness)
        check(work, plugin)
        (work/'pointer.ll').write_text(POINTER)
        run('llvm-as',work/'pointer.ll','-o',work/'source.bc')
        (work/'baseline.ll').write_text(POINTER.replace('@retry','@baseline').replace('@prelude','@baseline_prelude'))
        run('clang','-O1','-c',work/'baseline.ll','-o',work/'baseline.o')
        (work/'harness.c').write_text(POINTER_HARNESS)
        check(work, plugin)
        # Unlike a loaded snapshot, this PHI saves the input address itself.
        # Its original nocapture promise is valid only for the unsplit call.
        pointer_arg = POINTER.replace('define void @retry(ptr %slot,',
            'define void @retry(ptr noalias nocapture readonly %base,').replace(
            '  %base = load volatile ptr, ptr %slot, !ebpfos.btf.pointee !0\n', '')
        (work/'pointer.ll').write_text(pointer_arg)
        run('llvm-as',work/'pointer.ll','-o',work/'source.bc')
        (work/'baseline.ll').write_text(pointer_arg.replace('@retry','@baseline').replace('@prelude','@baseline_prelude'))
        run('clang','-O1','-c',work/'baseline.ll','-o',work/'baseline.o')
        (work/'harness.c').write_text(POINTER_HARNESS.replace(
            'baseline((void *)&a,&x,seed)', 'baseline((void *)a,&x,seed)').replace(
            'retry((void *)&b,&y,seed); b = &replacement;', 'retry((void *)b,&y,seed);'))
        check(work, plugin)
        lifted = subprocess.check_output(['llvm-dis',str(work/'lifted.bc'),'-o','-'],text=True)
        if 'define void @retry(ptr nocapture' in lifted or 'define void @retry(ptr noalias' in lifted:
            raise RuntimeError('private step retained a source address/alias promise')
        # An unknown BTF pointee, or a pointer used for a write, cannot gain
        # typed/read-only authority from an untyped byte checkpoint.
        for body in (POINTER.replace(', !ebpfos.btf.pointee !0',''),
                     POINTER.replace('%value = load volatile i64, ptr %data',
                                     'store volatile i64 %seed, ptr %data\n  %value = load volatile i64, ptr %data')):
            (work/'negative.ll').write_text(body)
            result = run('opt','-load-pass-plugin='+str(plugin),'-passes=p-loop-steps,verify',
                         work/'negative.ll','-disable-output',env=dict(os.environ,P_LOOP_ROOT='retry'),
                         capture_output=True,text=True)
            if 'P_LOOP_GRAPH' in result.stderr: raise RuntimeError('unsafe pointer snapshot accepted')
        print('LOOP_GRAPH_PASS fixtures=7 comparisons=7000 negative=2')


def check(work, plugin):
    result = run('opt','-load-pass-plugin='+str(plugin),'-passes=p-loop-steps,verify',
                 work/'source.bc','-o',work/'lifted.bc',env=dict(os.environ,P_LOOP_ROOT='retry'),
                 capture_output=True,text=True)
    if 'P_LOOP_GRAPH' not in result.stderr: raise RuntimeError('loop graph not transformed')
    run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'lifted.bc','-o',work/'bpf.o')
    run('clang','-O2','-c',work/'lifted.bc','-o',work/'lifted.o')
    run('cc','-O2',work/'harness.c',work/'baseline.o',work/'lifted.o','-o',work/'compare')
    run(work/'compare')


if __name__ == '__main__':
    main()
