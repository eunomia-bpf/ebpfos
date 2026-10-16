/* SPDX-License-Identifier: GPL-2.0-only */
/* Included by the existing ramfs class driver in a historical diagnostic
 * image without a declared-native effects set. Its optional destructive mode
 * models that effect on three catalogued core callbacks; the typed frontends
 * register real KF_DESTRUCTIVE flags. Production reads the native effects set.
 */
static bool indexed;
module_param(indexed, bool, 0400);
static bool destructive;
module_param(destructive, bool, 0400);
/* This historical class driver has no native effects registry. Model the
 * declared privilege effect on its three catalogued core callbacks only;
 * production classifies actual registered flags in native_set.c.
 */
static bool proto_native_destructive_call(u32 id) {
 const struct btf_type *type=btf_type_by_id(proto_get_btf(),id);
 const char *name=type ? proto_name(proto_get_btf(),type->name_off) : "";
 return destructive && (!strcmp(name,"generic_read_dir") ||
  !strcmp(name,"dcache_dir_lseek") || !strcmp(name,"noop_fsync"));
}
static bool proto_native_plain_call(u32 id) { return !proto_native_destructive_call(id); }
#define ebpfos_native_plain_call proto_native_plain_call
#define ebpfos_native_destructive_call proto_native_destructive_call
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
#undef ebpfos_native_destructive_call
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
