/* SPDX-License-Identifier: GPL-2.0-only */
#include "entry_set.h"
#include "execution_writer.h"
int ebpfos_entry_set_begin(struct ebpfos_entry_set_loader *loader,ebpfos_u64 entries)
{
 if(!loader || !entries)return -EINVAL;
 if(loader->set.state || loader->set.handle)return -EBUSY;
 if(loader->owner.next_handle==~0ULL)return -EOVERFLOW;
 loader->set=(struct ebpfos_entry_set){.handle=++loader->owner.next_handle,.expected=entries,.state=EBPFOS_SET_LOADING};
 return 0;
}
int ebpfos_entry_set_load(struct ebpfos_entry_set_loader *loader,struct ebpfos_entry_set_member *member,
 const struct ebpfos_program_description *description,const struct bpf_insn *instructions,const struct bpf_func_info *functions)
{
 if(!loader || !member || !description || !instructions || !functions)return -EINVAL;
 struct ebpfos_entry_set *set=&loader->set;
 if(set->error)return set->error;
 if(set->state!=EBPFOS_SET_LOADING || set->loaded==set->expected)return -EBUSY;
 if(member->set_handle || member->program.handle || member->program.state)return -EBUSY;
 int error=ebpfos_program_reference_load(&loader->owner,&member->program,description,instructions,functions);
 if(error){set->error=error;set->state=EBPFOS_SET_CLOSING;return error;}
 member->set_handle=set->handle;member->ordinal=set->loaded++;
 return 0;
}
int ebpfos_entry_set_finish(struct ebpfos_entry_set *set,ebpfos_u64 handle)
{
 if(!set)return -EINVAL;
 if(!handle || set->handle!=handle)return -ESTALE;
 if(set->error)return set->error;
 if(set->state!=EBPFOS_SET_LOADING)return -EBUSY;
 if(set->loaded!=set->expected)return -EAGAIN;
 set->state=EBPFOS_SET_READY;return 0;
}
int ebpfos_entry_set_publish(struct ebpfos_entry_set *set,struct ebpfos_execution_inventory *inventory,
 struct ebpfos_entry_binding *binding,const struct ebpfos_drain_scan *drain,const struct ebpfos_link_scan *selection)
{
 if(!set || !inventory || !binding || !drain || !selection)return -EINVAL;
 if(set->error)return set->error;
 if(set->state!=EBPFOS_SET_READY || !set->handle || set->loaded!=set->expected)return -EAGAIN;
 if(selection->selected!=set->handle)return -ESTALE;
 int error=ebpfos_execution_publish(inventory,binding,drain,selection);
 if(!error)set->state=EBPFOS_SET_PUBLISHED;
 return error;
}
int ebpfos_entry_set_retire(struct ebpfos_entry_set *set,struct ebpfos_execution_inventory *inventory,
 struct ebpfos_entry_binding *binding,const struct ebpfos_drain_scan *drain,ebpfos_u64 handle)
{
 if(!set || !inventory || !binding || !drain)return -EINVAL;
 if(!handle || set->handle!=handle || set->state!=EBPFOS_SET_PUBLISHED)return -ESTALE;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 if(binding->code_version==handle)error=drained(binding,drain,generation);
 else if(drain->error)error=drain->error;
 else if(!drain->finished || drain->remaining)error=-EAGAIN;
 else if(drain->blockers)error=-EBUSY;
 else if(drain->inventory_generation!=generation || drain->retiring_version!=handle)error=-ESTALE;
 if(!error){
  if(binding->code_version==handle){binding->code_version=0;binding->incarnation=generation+1;}
  set->state=EBPFOS_SET_CLOSING;
 }
 release(inventory,generation);return error;
}
int ebpfos_entry_set_close(struct ebpfos_entry_set *set,struct ebpfos_entry_set_member *member,ebpfos_u64 handle)
{
 if(!set || !member)return -EINVAL;
 if(!handle || set->handle!=handle || member->set_handle!=handle || !member->program.handle)return -ESTALE;
 if(set->state==EBPFOS_SET_PUBLISHED || set->state==EBPFOS_SET_MIGRATING)return -EBUSY;
 if(set->state!=EBPFOS_SET_LOADING && set->state!=EBPFOS_SET_READY && set->state!=EBPFOS_SET_CLOSING)return -EINVAL;
 if(!set->loaded || member->ordinal!=set->loaded-1)return -EBUSY;
 set->state=EBPFOS_SET_CLOSING;
 int error=ebpfos_program_close(member->program.fd);
 if(!error){*member=(struct ebpfos_entry_set_member){0};--set->loaded;}
 return error;
}
int ebpfos_entry_set_clear(struct ebpfos_entry_set *set,ebpfos_u64 handle)
{
 if(!set)return -EINVAL;
 if(!handle || set->handle!=handle)return -ESTALE;
 if(set->state!=EBPFOS_SET_CLOSING || set->loaded)return -EBUSY;
 *set=(struct ebpfos_entry_set){0};return 0;
}
