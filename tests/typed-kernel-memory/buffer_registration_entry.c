// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned char __u8;
typedef unsigned short __u16;
typedef unsigned int __u32;
typedef unsigned long long __u64;
typedef signed char __s8;
typedef short __s16;
typedef int __s32;
typedef long long __s64;
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include <bpf/bpf_helpers.h>
#ifndef CONTEXT
#define CONTEXT "syscall"
#endif
#define WIDTH(bits) \
extern __u64 bpf_ebpfos_x86_buffer_fault_load##bits(const void *,__u64,__u64,__u32 *) __ksym; \
extern __u64 bpf_ebpfos_x86_buffer_fault_load##bits##_address_seed(const void *,__u64,__u64,__u32 *) __ksym; \
extern __u64 bpf_ebpfos_x86_buffer_store##bits(void *,__u64,__u64,__u64) __ksym; \
SEC(CONTEXT) int buffer_load##bits(void *ctx) { \
 __u32 status=~0U;__u64 value=bpf_ebpfos_x86_buffer_fault_load##bits(0,0,0,&status); \
 return value!=0 || status!=1; } \
SEC(CONTEXT) int buffer_seed##bits(void *ctx) { \
 __u32 status=~0U;__u64 value=bpf_ebpfos_x86_buffer_fault_load##bits##_address_seed(0,0,0,&status); \
 return value!=0 || status!=1; } \
SEC(CONTEXT) int buffer_store##bits(void *ctx) { \
 return bpf_ebpfos_x86_buffer_store##bits(0,0,0,7)!=~0ULL; }
WIDTH(8)
WIDTH(16)
WIDTH(32)
WIDTH(64)
char buffer_registration_license[] SEC("license")="GPL";
