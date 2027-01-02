// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Stock diagnostic fentry observer, outside every replacement version. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY);
 __uint(max_entries,1);
 __type(key,__u32);
 __type(value,__u64);
} counts SEC(".maps");
SEC("fentry") int count_calls(void *context)
{
 __u32 key = 0;__u64 *value = bpf_map_lookup_elem(&counts,&key);
 if (value) __sync_fetch_and_add(value,1);
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
