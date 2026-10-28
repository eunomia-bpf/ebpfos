// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
const unsigned char short_bytes[4] = {7,2,3,4};
const unsigned char long_bytes[8] = {7,2,3,4,5,6,7,8};
volatile unsigned choice;
#if CASE == 3
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:64")))
#elif CASE == 4 || CASE == 5 || CASE == 6 || CASE == 11 || CASE == 12
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:4")))
#elif CASE == 7
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:0")))
#elif CASE == 8
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:4"),btf_decl_tag("ret:ro_mem:8")))
#else
#define CONTRACT
#endif
#if CASE == 6
struct { __uint(type,BPF_MAP_TYPE_HASH); __uint(max_entries,1); __type(key,unsigned); __type(value,unsigned); } hash SEC(".maps");
#endif
#if CASE == 10
unsigned char mutable_bytes[4]={7,2,3,4};
#elif CASE == 11
struct lockval { struct bpf_spin_lock lock; unsigned payload; };
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1); __type(key,unsigned); __type(value,struct lockval); } managed SEC(".maps");
#endif
#if CASE == 12
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1); __uint(map_flags,BPF_F_WRONLY_PROG); __type(key,unsigned); __type(value,unsigned); } write_only SEC(".maps");
#endif
__attribute__((noinline)) CONTRACT const unsigned char *get_bytes(unsigned n)
{
 __asm__ volatile("" : : : "memory");
#if CASE == 3
 return short_bytes;
#elif CASE == 4
 return (const unsigned char *)8;
#elif CASE == 5
 unsigned char data[4]={7,2,3,4};
 __asm__ volatile("" : : "r"(data) : "memory");
 return data;
#elif CASE == 12
 unsigned key=0;
 const unsigned char *p=bpf_map_lookup_elem(&write_only,&key);
 return p ? p : short_bytes;
#elif CASE == 9
 return (const unsigned char *)(unsigned long)n;
#elif CASE == 10
 return mutable_bytes;
#elif CASE == 11
 unsigned key=0;
 struct lockval *v=bpf_map_lookup_elem(&managed,&key);
 return v ? (const unsigned char *)&v->payload : short_bytes;
#elif CASE == 6
 unsigned key=0;
 const unsigned char *p=bpf_map_lookup_elem(&hash,&key);
 return p ? p : short_bytes;
#else
 return n ? long_bytes : short_bytes;
#endif
}
#if CASE == 11
SEC("tc")
#else
SEC("syscall")
#endif
int control(void *ctx)
{
#if CASE == 0
 volatile unsigned char scratch[4096];
 __asm__ volatile("" : : "r"(scratch) : "memory");
 scratch[0]=7;
 scratch[4095]=7;
#endif
 const unsigned char *p=get_bytes(choice);
#if CASE == 3 || CASE == 4 || CASE == 5
 return 7;
#elif CASE == 1
 return p[4];
#elif CASE == 2
 *(unsigned char *)p=9;
 return p[0];
#elif CASE == 0
 return p[0]+scratch[0]+scratch[4095];
#else
 return p ? p[0] : 0;
#endif
}
char LICENSE[] SEC("license")="GPL";
