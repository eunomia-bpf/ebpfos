// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef NATIVE_SOURCE
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY);
 __uint(max_entries,1);
 __uint(map_flags,BPF_F_MMAPABLE);
 __type(key,unsigned int);
 __type(value,unsigned int);
} flag_map SEC(".maps");
#define WAIT_SCOPE static
#else
#define WAIT_SCOPE
#endif
WAIT_SCOPE __attribute__((noinline)) unsigned int wait_flag(volatile unsigned int *flag)
{
 while (*flag) {}
 return 7;
}
#ifndef NATIVE_SOURCE
SEC("syscall") int control(void)
{
 unsigned int key=0;
 volatile unsigned int *flag=bpf_map_lookup_elem(&flag_map,&key);
 if (!flag) return 0;
 return wait_flag(flag);
}
char LICENSE[] SEC("license")="GPL";
#endif
