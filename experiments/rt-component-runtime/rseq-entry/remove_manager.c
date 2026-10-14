/* SPDX-License-Identifier: GPL-2.0-only */
#include "switch_manager.h"
struct rt_rseq_manager_state rt_rseq_manager_state;
struct ebpfos_tracing_binding rt_rseq_binding;
__attribute__((section("syscall"),used)) int rt_rseq_switch_manager(struct rt_rseq_switch_request *r)
{
 struct rt_rseq_manager_state *s=&rt_rseq_manager_state;
 if(s->description.instructions>1024 || s->description.functions>64)return -22;
 switch(r->operation){
 case 1:r->result=ebpfos_program_load_attached(&s->description,s->instructions,s->functions,&s->attachment);break;
 case 2:r->result=ebpfos_tracing_bind(&rt_rseq_binding,r->fd,r->type);break;
 case 3:r->result=ebpfos_program_close(r->fd);break;
 case 4:r->result=ebpfos_tracing_update(&rt_rseq_binding,r->new_fd,r->old_fd);break;
 case 6:r->result=ebpfos_tracing_remove(&rt_rseq_binding,r->old_fd);break;
 case 7:r->result=ebpfos_program_detach_tracing(r->fd);break;
 case 5:r->result=ebpfos_program_update_tracing(r->fd,r->new_fd,r->old_fd);break;
 default:return -22;
 }
 return 0;
}
char rt_rseq_manager_license[] __attribute__((section("license"),used))="GPL";
