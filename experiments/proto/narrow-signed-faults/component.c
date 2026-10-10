// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "abi.h"
struct sock_common { __u16 skc_family; __u8 skc_state; }
 __attribute__((preserve_access_index));
struct task_struct { __s32 tgid; } __attribute__((preserve_access_index));
struct timespec64 { __s64 tv_sec; } __attribute__((preserve_access_index));
#if WIDTH == 8
#define OBJECT struct sock_common
#define FIELD skc_state
#elif WIDTH == 16
#define OBJECT struct sock_common
#define FIELD skc_family
#elif WIDTH == 32
#define OBJECT struct task_struct
#define FIELD tgid
#else
#define OBJECT struct timespec64
#define FIELD tv_sec
#endif
extern void *bpf_rdonly_cast(const void *address, __u32 type_id) __ksym;
struct px3_compiled counts;
SEC("raw_tp/px3_narrow_fault_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned index = ctx->args[1];
 if (index >= PX3_CASES) return 0;
 /* This fixture puts the chosen field at the measured numeric address;
  * it does not claim that this address denotes a live object of OBJECT. */
 const void *base = (const void *)(ctx->args[0] - bpf_core_field_offset(OBJECT, FIELD));
 OBJECT *typed = bpf_rdonly_cast(base, bpf_core_type_id_kernel(OBJECT));
#if SIGNED
#if WIDTH == 8
 __u64 value = (__s8)typed->FIELD;
#elif WIDTH == 16
 __u64 value = (__s16)typed->FIELD;
#elif WIDTH == 32
 __u64 value = (__s32)typed->FIELD;
#else
 __u64 value = (__s64)typed->FIELD;
#endif
#else
#if WIDTH == 8
 __u64 value = (__u8)typed->FIELD;
#elif WIDTH == 16
 __u64 value = (__u16)typed->FIELD;
#elif WIDTH == 32
 __u64 value = (__u32)typed->FIELD;
#else
 __u64 value = (__u64)typed->FIELD;
#endif
#endif
 struct px3_cell *cell = &counts.cell[index];
 cell->value = value;
 cell->errors += value != (ctx->args[3] ? 0 : ctx->args[2]);
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
