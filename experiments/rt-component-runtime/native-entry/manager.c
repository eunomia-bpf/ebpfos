/* SPDX-License-Identifier: GPL-2.0-only */
#include "manager.h"
struct rt_native_state rt_native_state;
struct ebpfos_tracing_set rt_native_set={.count=RT_ENTRY_COUNT,.epoch=1};
__attribute__((section("syscall"),used)) int rt_native_manager(struct rt_native_request *r)
{
 if(r->index>=RT_ENTRY_COUNT)return -22;
 struct rt_native_state *s=&rt_native_state;
 if(s->description.instructions>2048 || s->description.functions>64 || s->count>128)return -22;
 struct ebpfos_tracing_binding *b=&rt_native_set.bindings[r->index];
 switch(r->operation){
 case 1:r->result=ebpfos_program_load_fields(&s->description,s->instructions,s->functions,&s->attachment,s->count?s->fields:0,s->count);break;
 case 2:r->result=ebpfos_tracing_bind(b,r->fd,BPF_TRACE_REPLACE);break;
 case 3:r->result=ebpfos_tracing_update(b,r->fd,r->epoch);break;
 case 4:r->result=ebpfos_tracing_remove(b,r->epoch);break;
 case 6:r->result=ebpfos_tracing_set_update(&rt_native_set,s->next,r->epoch);break;
 case 10:r->result=ebpfos_tracing_set_remove_begin(&rt_native_set,r->epoch);break;
 case 11:r->result=ebpfos_tracing_set_remove_step(&rt_native_set,r->epoch);break;
 case 12:r->result=ebpfos_tracing_set_bind(&rt_native_set,s->next,BPF_TRACE_REPLACE,r->epoch);break;
 case 9:r->result=ebpfos_program_detach_tracing(r->fd);break;
 case 8:r->result=ebpfos_program_attach_tracing(r->fd,BPF_TRACE_REPLACE,0);break;
 case 7:r->result=ebpfos_tracing_set_recover(&rt_native_set);break;
 case 5:r->result=ebpfos_program_close(r->fd);break;
 default:return -22;
 }
 return 0;
}
char rt_native_license[] __attribute__((section("license"),used))="GPL";
