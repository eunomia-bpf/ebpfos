/* SPDX-License-Identifier: GPL-2.0-only */
/* Serialized test owner for the product loader and publication-time linker. */
#include "manager.h"
struct rt_sha_manager_state rt_sha_manager_state;
__attribute__((section("syscall"),used))
int rt_sha_manager(struct rt_sha_command *command)
{
 struct rt_sha_manager_state *s=&rt_sha_manager_state;int result=-22;
 switch(command->operation) {
 case 0:
  result=ebpfos_program_load_attached(&s->description,s->instructions,s->functions,&s->attachment);
  if(result>=0)s->program_fd=result;
  break;
 case 1:
  ebpfos_link_begin(&s->selection,&s->required,1);
  result=ebpfos_link_consider(&s->selection,&s->candidate,s->program_fd);
  if(!result)result=ebpfos_link_finish(&s->selection);
  break;
 case 2:
  if(s->selection.error){result=s->selection.error;break;}
  if(!s->selection.finished || s->selection.selected!=(unsigned)s->program_fd){result=-22;break;}
  result=ebpfos_program_attach_extension(s->program_fd,s->target_fd,s->target_btf_id);
  if(result>=0)s->link_fd=result;
  break;
 case 3:result=ebpfos_program_close(s->link_fd);break;
 case 4:result=ebpfos_program_close(s->program_fd);break;
 }
 command->result=result;return 0;
}
char rt_sha_manager_license[] __attribute__((section("license"),used))="GPL";
