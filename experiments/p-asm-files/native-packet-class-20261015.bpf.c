// SPDX-License-Identifier: GPL-2.0-only
// One real six-argument Linux boundary representative. The scalar tail is
// completely initialized; the bitmap pointer remains a checked argument.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct scalar_tail { unsigned long slot0, slot1; };
extern unsigned long __ebpfos_native_packet_bitmap_find_next_zero_area_off(
    const unsigned long *, unsigned long, unsigned long, unsigned int,
    const struct scalar_tail *) __ksym;
SEC("syscall") int packet_boundary_cost(unsigned long *ctx) {
  unsigned long count=ctx[0], enabled=ctx[1], value=1, bitmap=0;
  struct scalar_tail tail={0,0};
  if(count>4096)return 1;
  unsigned long start=bpf_ktime_get_ns();
  if(enabled) {
#pragma clang loop unroll(disable)
    for(unsigned long i=0;i<count;++i) {
      unsigned long result=__ebpfos_native_packet_bitmap_find_next_zero_area_off(
          &bitmap,64,0,1,&tail);
      if(result)return 2;
      value^=result;
      asm volatile("" : "+r"(value));
    }
  } else {
#pragma clang loop unroll(disable)
    for(unsigned long i=0;i<count;++i)asm volatile("" : "+r"(value));
  }
  ctx[22]=bpf_ktime_get_ns()-start;ctx[23]=value;return 0;
}
char LICENSE[] SEC("license")="GPL";
