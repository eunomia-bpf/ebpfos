// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct sample {__u32 from,to,maxsec,alias,mult,shift;};
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,unsigned);__type(value,struct sample);} samples SEC(".maps");
extern void clocks_calc_mult_shift(__u32 *,__u32 *,__u32,__u32,__u32);
SEC("syscall") int clock_test(void *context)
{
 (void)context;unsigned key=0;struct sample *s=bpf_map_lookup_elem(&samples,&key);
 if(!s)return 1;
 clocks_calc_mult_shift(&s->mult,s->alias?&s->mult:&s->shift,s->from,s->to,s->maxsec);
 return 0;
}
char clock_license[] SEC("license")="GPL";
