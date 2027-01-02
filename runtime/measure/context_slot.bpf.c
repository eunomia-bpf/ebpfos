// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef SLOT
#define SLOT 0
#endif
struct __attribute__((packed)) packed_context { unsigned long long word; };
#ifdef NATIVE_ORACLE
#include <stdio.h>
int main(void)
{
 _Alignas(8) unsigned long long words[]={0x123456789abcdef0ULL,0xfedcba9876543210ULL,0x12345678ULL};
 unsigned long long actual=((volatile struct packed_context *)words)[SLOT].word;
 printf("%d,%d\n",SLOT,actual==words[SLOT]);return actual!=words[SLOT];
}
#else
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
struct observation { __u64 calls,mismatches,snapshot; };
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1);
 __type(key,__u32); __type(value,struct observation); } observations SEC(".maps");
#ifndef CONTEXT_SECTION
#define CONTEXT_SECTION "fentry/vfs_getattr"
#endif
SEC(CONTEXT_SECTION) int observe(__u64 *context)
{
#if CASE == 1
 __u64 actual=((volatile struct packed_context *)context)[SLOT].word;
#else
 __u64 actual=((volatile __u64 *)context)[SLOT];
#endif
 __u64 expected=((volatile __u64 *)context)[SLOT];
#if CASE == 2
 return *(volatile __u8 *)context;
#elif CASE == 3
 *(volatile __u8 *)context=0;return 0;
#elif CASE == 4
 return ((volatile struct packed_context *)((char *)context+1))->word;
#elif CASE == 5
 return ((volatile struct packed_context *)((char *)context+32))->word;
#else
 __u32 key=0;struct observation *value=bpf_map_lookup_elem(&observations,&key);
 if(value) {
  __sync_fetch_and_add(&value->calls,1);
  if(actual!=expected)__sync_fetch_and_add(&value->mismatches,1);
  value->snapshot=actual==expected;
 }
 return 0;
#endif
}
char LICENSE[] SEC("license")="GPL";
#endif
