// SPDX-License-Identifier: GPL-2.0-only
/* Cold process-view publication; object policy calls never enter the manager. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "function_views.h"
extern int bpf_ebpfos_function_view_open_pure(
 const struct rt_function_view_source *sources,__u32 sources__sz,
 __u64 generation,__u32 program_type) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_function_view_request);} view_requests SEC(".maps");
#ifndef RT_VIEW_SECTION
#define RT_VIEW_SECTION "syscall"
#endif
SEC(RT_VIEW_SECTION) int publish_view(void *context)
{
 __u32 key=0;struct rt_function_view_request *request=bpf_map_lookup_elem(&view_requests,&key);
 if(!request)return 0;
 __u32 bytes=request->source_bytes;
 if(bytes>sizeof(request->sources)){request->result=-22;return 0;}
 request->result=bpf_ebpfos_function_view_open_pure(request->sources,bytes,
   request->generation,request->program_type);
 return 0;
}
#ifndef RT_VIEWS_EMBEDDED
char LICENSE[] SEC("license")="GPL";
#endif
