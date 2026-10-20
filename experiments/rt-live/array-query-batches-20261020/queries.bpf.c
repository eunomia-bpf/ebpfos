// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "queries.h"
struct {
 __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries, 1);
 __type(key, unsigned); __type(value, struct query);
} queries SEC(".maps");
SEC("syscall") int query_test(void *context)
{
 (void)context;
 unsigned key=0; struct query *q=bpf_map_lookup_elem(&queries,&key);
 if (!q) return 1;
 q->result[0]=bpf_btf_find_by_name_kind(q->name,64,q->kind,0);
 q->result[1]=bpf_btf_find_by_name_kind(q->name,64,q->kind,1);
 q->result[2]=bpf_btf_find_by_name_kind(q->name,1,q->kind,0);
 q->name[63]='x';
 q->result[3]=bpf_btf_find_by_name_kind(q->name,64,q->kind,0);
 q->name[63]=0;
 return 0;
}
char query_license[] SEC("license")="GPL";
