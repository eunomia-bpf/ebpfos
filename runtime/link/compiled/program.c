/* SPDX-License-Identifier: GPL-2.0-only */
#include "program.h"
#include "execution_writer.h"
int ebpfos_program_reference_load(struct ebpfos_program_owner *owner,struct ebpfos_program_reference *reference,
 const struct ebpfos_program_description *description,const struct bpf_insn *instructions,const struct bpf_func_info *functions)
{
 if(reference->state || reference->handle)return -EBUSY;
 if(owner->next_handle==~0ULL)return -EOVERFLOW;
 int fd=ebpfos_program_load(description,instructions,functions);
 if(fd<0)return fd;
 reference->handle=++owner->next_handle;
 reference->fd=fd;reference->state=EBPFOS_PROGRAM_PREPARED;
 return 0;
}
int ebpfos_program_reference_load_attached(struct ebpfos_program_owner *owner,
 struct ebpfos_program_reference *reference,const struct ebpfos_attached_program_description *image,
 const struct bpf_insn *instructions,const struct bpf_func_info *functions)
{
 if(reference->state || reference->handle)return -EBUSY;
 if(owner->next_handle==~0ULL)return -EOVERFLOW;
 int fd=ebpfos_program_load_attached(&image->program,instructions,functions,&image->attachment);
 if(fd<0)return fd;
 reference->handle=++owner->next_handle;
 reference->fd=fd;reference->state=EBPFOS_PROGRAM_PREPARED;
 return 0;
}
int ebpfos_program_reference_publish(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 const struct ebpfos_drain_scan *drain,const struct ebpfos_link_scan *selection,struct ebpfos_program_reference *reference)
{
 if(reference->state!=EBPFOS_PROGRAM_PREPARED || !reference->handle)return -EINVAL;
 if(selection->error)return selection->error;
 if(selection->selected!=reference->handle)return -ESTALE;
 int error=ebpfos_execution_publish(inventory,binding,drain,selection);
 if(!error)reference->state=EBPFOS_PROGRAM_PUBLISHED;
 return error;
}
int ebpfos_program_reference_release(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 const struct ebpfos_drain_scan *drain,struct ebpfos_program_reference *reference,ebpfos_u64 expected_handle)
{
 if(!expected_handle || reference->handle!=expected_handle || !reference->state)return -ESTALE;
 ebpfos_u64 generation;int error=claim(inventory,&generation);
 if(error)return error;
 if(binding->code_version==reference->handle)error=-EBUSY;
 else if(reference->state==EBPFOS_PROGRAM_PUBLISHED){
  if(drain->error)error=drain->error;
  else if(!drain->finished || drain->remaining)error=-EAGAIN;
  else if(drain->blockers)error=-EBUSY;
  else if(drain->inventory_generation!=generation || drain->retiring_version!=reference->handle)error=-ESTALE;
 }else if(reference->state!=EBPFOS_PROGRAM_PREPARED)error=-EINVAL;
 if(!error){
  error=ebpfos_program_close(reference->fd);
  if(!error){reference->handle=0;reference->fd=0;reference->state=EBPFOS_PROGRAM_EMPTY;}
 }
 release(inventory,generation);return error;
}
int ebpfos_program_reference_remove(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 const struct ebpfos_drain_scan *drain,struct ebpfos_program_reference *reference,ebpfos_u64 expected_handle)
{
 if(!expected_handle || reference->handle!=expected_handle || reference->state!=EBPFOS_PROGRAM_PUBLISHED)return -ESTALE;
 ebpfos_u64 generation;int error=claim(inventory,&generation);
 if(error)return error;
 if(binding->code_version!=expected_handle)error=-ESTALE;
 else error=drained(binding,drain,generation);
 if(!error){
  error=ebpfos_program_close(reference->fd);
  if(!error){
   binding->code_version=0;binding->incarnation=generation+1;
   reference->handle=0;reference->fd=0;reference->state=EBPFOS_PROGRAM_EMPTY;
  }
 }
 release(inventory,generation);return error;
}
