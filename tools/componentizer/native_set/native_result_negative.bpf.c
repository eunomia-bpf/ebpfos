/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* A declaration tag cannot grant a second native result register. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
__attribute__((noinline,optnone,btf_decl_tag("ebpfos:native-result2")))
__u64 tnum_const(__u64 value)
{
 asm volatile("" ::: "memory");
 return value;
}
SEC("syscall") int result_negative(void *ctx)
{
 return tnum_const(0);
}
char _license[] SEC("license")="GPL";
