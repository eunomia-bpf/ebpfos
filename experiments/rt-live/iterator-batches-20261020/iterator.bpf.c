// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern int bpf_iter_num_new(struct bpf_iter_num *, int, int) __ksym;
extern int *bpf_iter_num_next(struct bpf_iter_num *) __ksym;
extern void bpf_iter_num_destroy(struct bpf_iter_num *) __ksym;
struct sample { int start, end, result; unsigned count; long long sum; };
struct {
 __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries, 1);
 __type(key, unsigned); __type(value, struct sample);
} samples SEC(".maps");
SEC("syscall") int iterator_test(void *context)
{
 (void)context;
 unsigned key=0;struct sample *s=bpf_map_lookup_elem(&samples,&key);
 if(!s)return 1;
 struct bpf_iter_num iterator;
 s->result=bpf_iter_num_new(&iterator,s->start,s->end);
 s->count=0;s->sum=0;
 int *value;
 while((value=bpf_iter_num_next(&iterator))){s->sum+=*value;s->count++;}
 bpf_iter_num_destroy(&iterator);
 return 0;
}
char iterator_license[] SEC("license")="GPL";
