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
#ifdef RT_SHA_SWITCH
  result=ebpfos_program_reference_load_attached(&s->owner,&s->candidate_reference,&s->image,s->instructions,s->functions);
  if(!result)s->program_fd=s->candidate_reference.fd;
#else
  result=ebpfos_program_load_attached(&s->description,s->instructions,s->functions,&s->attachment);
  if(result>=0)s->program_fd=result;
#endif
  break;
 case 1:
  ebpfos_link_begin(&s->selection,&s->required,1);
  result=ebpfos_link_consider(&s->selection,&s->candidate,
#ifdef RT_SHA_SWITCH
   s->candidate_reference.handle
#else
   s->program_fd
#endif
  );
  if(!result)result=ebpfos_link_finish(&s->selection);
#ifdef RT_SHA_EFFECTS
  if(!result)result=ebpfos_effect_begin(&s->ledger,s->candidate_reference.handle,2);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_effect_record(&s->ledger,&s->domain.exports,i,s->candidate_reference.handle);
#endif
  break;
 case 2:
#ifdef RT_SHA_SWITCH
#ifdef RT_SHA_EFFECTS
  result=ebpfos_extension_publish_effects(&s->domain,&s->scan,&s->selection,&s->registration);break;
#else
  result=ebpfos_extension_publish(&s->domain,&s->scan,&s->selection,&s->candidate_reference);break;
#endif
#else
  if(s->selection.error){result=s->selection.error;break;}
  if(!s->selection.finished || s->selection.selected!=(unsigned)s->program_fd){result=-22;break;}
  result=ebpfos_program_attach_extension(s->program_fd,s->target_fd,s->target_btf_id);
  if(result>=0)s->link_fd=result;
  break;
#endif
#ifdef RT_SHA_SWITCH
#ifdef RT_SHA_EFFECTS
 case 3:result=ebpfos_extension_restore_effects(&s->domain,&s->scan,&s->registration,command->expected);break;
#else
 case 3:result=ebpfos_extension_restore(&s->domain,&s->scan,&s->candidate_reference,command->expected);break;
#endif
 case 4:result=ebpfos_program_reference_release(&s->domain.inventory,&s->domain.binding,&s->scan,&s->candidate_reference,command->expected);break;
 case 5:result=ebpfos_execution_close(&s->domain.inventory,&s->domain.binding);break;
 case 6:{
  long long generation=ebpfos_execution_snapshot(&s->domain.inventory);
  if(generation<0){result=generation;break;}
  result=ebpfos_drain_begin(&s->scan,s->domain.binding.code_version,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&s->scan,&s->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&s->scan,ebpfos_execution_snapshot(&s->domain.inventory));break;
 }
 case 7:
  if(command->slot>1)break;
  command->ticket=ebpfos_execution_begin_bound(&s->domain.inventory,&s->slots[command->slot],&s->domain.binding,EBPFOS_TASK_SEGMENT);
  result=command->ticket<0?command->ticket:0;break;
 case 8:
  if(command->slot>1)break;
  result=ebpfos_execution_change(&s->domain.inventory,&s->slots[command->slot],command->expected,command->from,command->to);break;
 case 9:result=ebpfos_execution_reopen(&s->domain.inventory,&s->domain.binding,command->expected);break;
#else
 case 3:result=ebpfos_program_close(s->link_fd);break;
 case 4:result=ebpfos_program_close(s->program_fd);break;
#endif
 }
 command->result=result;return 0;
}
char rt_sha_manager_license[] __attribute__((section("license"),used))="GPL";
