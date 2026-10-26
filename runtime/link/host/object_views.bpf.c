// SPDX-License-Identifier: GPL-2.0-only
/* Cold preparation and selection; ordinary file calls never enter here. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "../include/object_views.h"
extern int bpf_ebpfos_function_view_open_native(const struct rt_object_source *, __u32 sources__sz, __u64 generation) __ksym;
extern int bpf_ebpfos_function_view_open_native_btf(const struct rt_object_source *, __u32 sources__sz, __u64 generation, __u32 descriptor) __ksym;
extern int bpf_ebpfos_object_view_select(int descriptor) __ksym;
extern int bpf_ebpfos_object_view_revoke(__u32 descriptor) __ksym;
extern int bpf_ebpfos_object_view_tables(__u32 descriptor, const struct rt_object_table *, __u32 sources__sz) __ksym __weak;
extern int bpf_ebpfos_function_view_open_pure(const struct rt_verified_object_source *, __u32 sources__sz, __u64 generation, __u32 program_type) __ksym;
extern int bpf_ebpfos_function_view_compose(__u32 base, const struct rt_object_import *, __u32 imports__sz, __u64 generation) __ksym;
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1);
 __type(key,__u32); __type(value,struct rt_object_request); } object_requests SEC(".maps");
SEC("syscall") int manage_objects(void *context)
{
 __u32 key=0;struct rt_object_request *r=bpf_map_lookup_elem(&object_requests,&key);
 int result=-22;
 if(!r)return 0;
 if(r->operation==0 && r->count && r->count<=RT_OBJECT_CAPACITY){
  result=bpf_ebpfos_function_view_open_native(r->sources,r->count*sizeof(r->sources[0]),r->generation);
  if(result>=0){r->descriptor=result;result=0;}
 }else if(r->operation==1)result=bpf_ebpfos_object_view_select(r->descriptor);
 else if(r->operation==3)result=bpf_ebpfos_object_view_revoke(r->descriptor);
 else if(r->operation==4 && r->count && r->count<=RT_OBJECT_CAPACITY){
  result=bpf_ebpfos_function_view_open_native_btf(r->sources,r->count*sizeof(r->sources[0]),r->generation,r->native_btf);
  if(result>=0){r->descriptor=result;result=0;}
 }
 else if(r->operation==2 && r->count && r->count<=RT_OBJECT_CAPACITY){
  result=bpf_ebpfos_function_view_open_pure(r->verified,r->count*sizeof(r->verified[0]),r->generation,r->program_type);
  if(result>=0){r->descriptor=result;result=0;}
 }
 else if(r->operation==5 && r->count && r->count<=RT_OBJECT_CAPACITY){
  result=bpf_ebpfos_function_view_compose(r->descriptor,r->imports,r->count*sizeof(r->imports[0]),r->generation);
  if(result>=0){r->descriptor=result;result=0;}
 }
 else if(r->operation==6 && r->count && r->count<=RT_OBJECT_CAPACITY){
  if(bpf_ksym_exists(bpf_ebpfos_object_view_tables))
   result=bpf_ebpfos_object_view_tables(r->descriptor,r->tables,r->count*sizeof(r->tables[0]));
  else result=-95;
 }
 r->result=result;return 0;
}
char LICENSE[] SEC("license")="GPL";
