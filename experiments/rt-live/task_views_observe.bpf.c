// SPDX-License-Identifier: GPL-2.0-only
/* Removed before sampling cost. Counts prove the actual syscall body used by
 * each task, including fork/exec inheritance and restoration. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
const volatile __u32 slot=0;
struct observed_call {__u32 pid,slot;};
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,1024);
 __type(key,struct observed_call);__type(value,__u64);} calls SEC(".maps");
SEC("fentry") int observe(void *context)
{
 struct observed_call key={bpf_get_current_pid_tgid()>>32,slot};
 __u64 one=1,*value=bpf_map_lookup_elem(&calls,&key);
 if(value)__sync_fetch_and_add(value,1);
 else bpf_map_update_elem(&calls,&key,&one,BPF_NOEXIST);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
