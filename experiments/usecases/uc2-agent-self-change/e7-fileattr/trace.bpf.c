/* Generic, temporary fentry instrumentation for a loaded program's execution. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct {
 __uint(type, BPF_MAP_TYPE_HASH);
 __uint(max_entries, 2);
 __type(key, __u32);
 __type(value, __u64);
} counts SEC(".maps");
SEC("fentry/target")
int trace_entry(void *ctx)
{
 __u32 pid = bpf_get_current_pid_tgid() >> 32;
 __u64 *count = bpf_map_lookup_elem(&counts, &pid);
 if (count)
  __sync_fetch_and_add(count, 1);
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
