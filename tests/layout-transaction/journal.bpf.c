// SPDX-License-Identifier: GPL-2.0-only
/* Cold negative control; never entered by a source function. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "journal.h"
extern int bpf_ebpfos_function_entries_switch(__u32 fd,__u32 from,__u32 to) __ksym;
extern int bpf_ebpfos_function_entries_state(__u32 fd) __ksym;
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1);
 __type(key,__u32); __type(value,struct epoch_journal_policy); } requests SEC(".maps");
SEC("syscall") int manage(void *context)
{
 __u32 key=0;
 struct epoch_journal_policy *r=bpf_map_lookup_elem(&requests,&key);
 if(r){r->result=bpf_ebpfos_function_entries_switch(r->fd,r->from,r->to);
  r->state=bpf_ebpfos_function_entries_state(r->fd);}
 return 0;
}
char LICENSE[] SEC("license")="GPL";
