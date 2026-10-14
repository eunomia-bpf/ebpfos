/* SPDX-License-Identifier: GPL-2.0-only */
#include "manager.h"
struct rt_rseq_manager_state rt_rseq_manager_state;
__attribute__((section("syscall"),used))
int rt_rseq_manager(struct rt_rseq_manager_request *request)
{
 struct rt_rseq_manager_state *s=&rt_rseq_manager_state;
 if(s->description.instructions>1024 || s->description.functions>64)return -22;
 switch(request->operation){
 case 0:request->result=ebpfos_program_load(&s->description,s->instructions,s->functions);break;
 case 1:request->result=ebpfos_program_load_attached(&s->description,s->instructions,s->functions,&s->attachment);break;
 case 2:request->result=ebpfos_program_attach_tracing(request->fd,request->type,0);break;
 case 3:request->result=ebpfos_program_close(request->fd);break;
 default:return -22;
 }
 return 0;
}
char rt_rseq_manager_license[] __attribute__((section("license"),used))="GPL";
