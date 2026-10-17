// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: observe real source inputs without asserting pointer facts.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
const volatile __u32 slot=0;
struct key {__u32 pid,slot;};
struct observations {__u64 calls,read_errors,readonly_shared_maps;};
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,1024);__type(key,struct key);__type(value,__u64);} calls SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,1024);__type(key,struct key);__type(value,struct observations);} inputs SEC(".maps");
struct pt_regs {unsigned long dx,r10;} __attribute__((preserve_access_index));
SEC("fentry") int observe(void *context){
 struct key key={bpf_get_current_pid_tgid()>>32,slot};__u64 one=1,*n=bpf_map_lookup_elem(&calls,&key);
 if(n)__sync_fetch_and_add(n,1);else bpf_map_update_elem(&calls,&key,&one,BPF_NOEXIST);
 struct observations zero={},*record=bpf_map_lookup_elem(&inputs,&key);
 if(!record){bpf_map_update_elem(&inputs,&key,&zero,BPF_NOEXIST);record=bpf_map_lookup_elem(&inputs,&key);}if(!record)return 0;
 __sync_fetch_and_add(&record->calls,1);__u64 raw=0,protection=0,flags=0;
 if(bpf_get_func_arg(context,0,&raw)){__sync_fetch_and_add(&record->read_errors,1);return 0;}
 struct pt_regs *regs=(void*)raw;
 if(bpf_core_read(&protection,sizeof(protection),&regs->dx)||bpf_core_read(&flags,sizeof(flags),&regs->r10)){__sync_fetch_and_add(&record->read_errors,1);return 0;}
 if(protection==1&&flags==1)__sync_fetch_and_add(&record->readonly_shared_maps,1);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
