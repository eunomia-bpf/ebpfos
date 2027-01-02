// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Cold readback for entry replacement experiments; never attached to a path. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct entry_readback {
 __u64 address;
 __s32 error;
 unsigned char bytes[16];
 __u32 reserved;
};
struct {
 __uint(type, BPF_MAP_TYPE_ARRAY);
 __uint(max_entries, 1);
 __type(key, __u32);
 __type(value, struct entry_readback);
} request SEC(".maps");

SEC("syscall")
int entry_bytes(void *context)
{
 __u32 key = 0;
 struct entry_readback *value = bpf_map_lookup_elem(&request, &key);
 if (!value) return 1;
 value->error = bpf_probe_read_kernel(value->bytes, sizeof(value->bytes),
                                    (const void *)value->address);
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
