// SPDX-License-Identifier: GPL-2.0-only
/* Verified cold publication. Bound policy calls never enter this program. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "view_manager.h"
extern int bpf_ebpfos_function_view_open_pure(
 const struct pp_view_source *sources,__u32 sources__sz,
 __u64 generation,__u32 program_type) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct pp_view_request);} requests SEC(".maps");
#ifndef PP_MANAGER_SECTION
#define PP_MANAGER_SECTION "syscall"
#endif
SEC(PP_MANAGER_SECTION) int publish_view(void *context)
{
 __u32 key=0;struct pp_view_request *request=bpf_map_lookup_elem(&requests,&key);
 if(!request)return 0;
 __u32 bytes=request->source_bytes;
 if(bytes>sizeof(request->sources)){request->result=-22;return 0;}
 request->result=bpf_ebpfos_function_view_open_pure(request->sources,bytes,
   request->generation,request->program_type);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
