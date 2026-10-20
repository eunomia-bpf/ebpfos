// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "strings.h"
struct {
 __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries, 1);
 __type(key, unsigned); __type(value, struct sample);
} samples SEC(".maps");
#define COMPARE(row, column, length) \
 s->result[(row)*4+(column)] = bpf_strncmp((const char *)s->input, length, references[row])
#define ROW(row) COMPARE(row,0,8); COMPARE(row,1,16); COMPARE(row,2,32); COMPARE(row,3,64)
SEC("syscall") int string_test(void *context)
{
 (void)context;
 unsigned key=0;struct sample *s=bpf_map_lookup_elem(&samples,&key);
 if(!s)return 1;
 ROW(0);ROW(1);ROW(2);
 return 0;
}
char strings_license[] SEC("license")="GPL";
