// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define RT_BTF_EXECUTE
#include "body.h"
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,unsigned);__type(value,struct body_sample);} samples SEC(".maps");
SEC("syscall") int body_test(void *context)
{
 (void)context;unsigned key=0;struct body_sample*s=bpf_map_lookup_elem(&samples,&key);
 if(!s)return 1;evaluate(s);return 0;
}
char body_license[] SEC("license")="GPL";
