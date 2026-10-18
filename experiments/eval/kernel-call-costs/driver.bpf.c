// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct sample {__u64 begin,end,first,last,backwards,calls;};
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct sample);} samples SEC(".maps");
SEC("syscall") int kernel_call_batch(void *context){
 __u32 key=0;struct sample *s=bpf_map_lookup_elem(&samples,&key);if(!s)return 0;
 __u64 first=0,last=0,backwards=0,begin=bpf_ktime_get_ns();
 for(unsigned i=0;i<8192;++i){__u64 value=bpf_get_current_pid_tgid();if(!i)first=value;else backwards+=value<last;last=value;}
 s->begin=begin;s->end=bpf_ktime_get_ns();s->first=first;s->last=last;s->backwards=backwards;s->calls=8192;return 0;
}
char LICENSE[] SEC("license")="GPL";
