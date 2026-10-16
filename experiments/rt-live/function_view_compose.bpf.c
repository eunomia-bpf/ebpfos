// SPDX-License-Identifier: GPL-2.0-only
/* Cold immutable-table derivation; calls use the installed object operations. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "function_view_compose.h"
extern int bpf_ebpfos_function_view_compose(__u32 base,
 const struct rt_function_view_import *imports, __u32 imports__sz, __u64 generation) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_function_view_composition);} view_compositions SEC(".maps");
SEC("syscall") int compose_view(void *context)
{
 __u32 key=0;struct rt_function_view_composition *request=bpf_map_lookup_elem(&view_compositions,&key);
 if(!request)return 0;
 __u32 bytes=request->import_bytes;
 if(bytes>sizeof(request->imports)){request->result=-22;return 0;}
 request->result=bpf_ebpfos_function_view_compose(request->base,request->imports,bytes,request->generation);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
