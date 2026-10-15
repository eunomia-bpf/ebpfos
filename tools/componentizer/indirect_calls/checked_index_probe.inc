/* SPDX-License-Identifier: GPL-2.0-only */
/* Included by the existing ramfs class driver in a historical diagnostic
 * image. That image has no declared-native effects set: its three explicitly
 * catalogued, exported Linux callbacks have ordinary native contracts.
 * Host controls separately exercise the real guard's stronger-effect refusal.
 */
static bool indexed;
module_param(indexed, bool, 0400);
static bool proto_native_plain_call(u32 id) { (void)id; return true; }
#define ebpfos_native_plain_call proto_native_plain_call
#undef ebpfos_checked_function
#define ebpfos_checked_function proto_linear_checked_function
#define checked_btf linear_btf
#define checked_type linear_type
#define checked_name linear_name
#define checked_dispatch_init linear_init
#include "linear.c"
#undef checked_btf
#undef checked_type
#undef checked_name
#undef checked_dispatch_init
#undef ebpfos_checked_function
#define ebpfos_checked_function proto_index_checked_function
#define checked_dispatch_init index_init
#include "index_guard.c"
#undef checked_dispatch_init
#undef ebpfos_checked_function
#undef ebpfos_native_plain_call
static int __init checked_dispatch_init(void)
{
 u64 begin=ktime_get_ns();int error=linear_init();
 if(!error)error=index_init();
 pr_info("SC_INDEX,entries=%u,build_ns=%llu,indexed=%u,error=%d\n",
  checked_index_count,ktime_get_ns()-begin,indexed,error);
 return error;
}
static bool proto_checked_function(u64 target,u64 witness)
{
 return indexed ? proto_index_checked_function(target,witness) :
  proto_linear_checked_function(target,witness);
}
