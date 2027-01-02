// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Focused boundary timing diagnostic, not a replacement entry or admission gain.
// Every target uses this same body. The original symbol is a direct kfunc call.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef NATIVE_SYMBOL
#error Select a registered zero-argument native function
#endif
#ifndef NATIVE_RESULT
#ifdef NATIVE_VOID
#define NATIVE_RESULT void
#else
#define NATIVE_RESULT unsigned long
#endif
#endif
extern NATIVE_RESULT NATIVE_SYMBOL(void) __ksym;
SEC("syscall") int boundary_cost(unsigned long *ctx) {
  unsigned long count=ctx[0],enabled=ctx[1],value=1;
  if(count>4096)return 1;
  unsigned long start=bpf_ktime_get_ns();
  if(enabled) {
#pragma clang loop unroll(disable)
    for(unsigned long i=0;i<count;++i) {
#ifdef NATIVE_VOID
      NATIVE_SYMBOL();
      asm volatile("" : "+r"(value));
#else
      value^=NATIVE_SYMBOL();
#endif
    }
  } else {
#pragma clang loop unroll(disable)
    for(unsigned long i=0;i<count;++i)asm volatile("" : "+r"(value));
  }
  ctx[22]=bpf_ktime_get_ns()-start;ctx[23]=value;return 0;
}
char LICENSE[] SEC("license")="GPL";
