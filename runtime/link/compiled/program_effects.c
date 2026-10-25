/* SPDX-License-Identifier: GPL-2.0-only */
#include "program_effects.h"
#include "execution_writer.h"
int ebpfos_program_publish_effects(struct ebpfos_program_effect_domain *domain,const struct ebpfos_drain_scan *drain,
 const struct ebpfos_link_scan *selection,struct ebpfos_program_registration *registration,struct ebpfos_effect_registry *registry)
{
 if(!domain || !drain || !selection || !registration || !registry)return -EINVAL;
 struct ebpfos_program_reference *reference=&registration->reference;
 if(reference->state!=EBPFOS_PROGRAM_PREPARED || !reference->handle)return -EINVAL;
 if(selection->error)return selection->error;
 if(selection->selected!=reference->handle || registration->ledger.owner!=reference->handle)return -ESTALE;
 int error=ebpfos_execution_publish_effects(&domain->inventory,&domain->binding,drain,selection,&registration->ledger,registry);
 if(!error)reference->state=EBPFOS_PROGRAM_PUBLISHED;
 return error;
}
static int remove_registrations(struct ebpfos_program_registration *registration,struct ebpfos_effect_registry *registry)
{
 if(registration->ledger.owner && registration->ledger.owner!=registration->reference.handle)return -ESTALE;
 if(registration->ledger.state==EBPFOS_EFFECT_PUBLISHED)return ebpfos_effect_remove(&registration->ledger,registry);
 if(registration->ledger.applied)return -EBUSY;
 return 0;
}
static int close_reference(struct ebpfos_program_reference *reference)
{
 int error=ebpfos_program_close(reference->fd);
 if(!error){reference->handle=0;reference->fd=0;reference->state=EBPFOS_PROGRAM_EMPTY;}
 return error;
}
int ebpfos_program_release_effects(struct ebpfos_program_effect_domain *domain,const struct ebpfos_drain_scan *drain,
 struct ebpfos_program_registration *registration,struct ebpfos_effect_registry *registry,ebpfos_u64 expected_handle)
{
 if(!domain || !drain || !registration || !registry)return -EINVAL;
 struct ebpfos_program_reference *reference=&registration->reference;
 if(!expected_handle || reference->handle!=expected_handle || !reference->state)return -ESTALE;
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);
 if(error)return error;
 if(domain->binding.code_version==reference->handle)error=-EBUSY;
 else if(reference->state==EBPFOS_PROGRAM_PUBLISHED){
  if(registration->ledger.owner!=reference->handle)error=-ESTALE;
  else if(registration->ledger.state!=EBPFOS_EFFECT_PUBLISHED && registration->ledger.state!=EBPFOS_EFFECT_REMOVED)error=-EBUSY;
  else if(drain->error)error=drain->error;
  else if(!drain->finished || drain->remaining)error=-EAGAIN;
  else if(drain->blockers)error=-EBUSY;
  else if(drain->inventory_generation!=generation || drain->retiring_version!=reference->handle)error=-ESTALE;
 }else if(reference->state!=EBPFOS_PROGRAM_PREPARED)error=-EINVAL;
 if(!error)error=remove_registrations(registration,registry);
 if(!error)error=close_reference(reference);
 release(&domain->inventory,generation);return error;
}
int ebpfos_program_remove_effects(struct ebpfos_program_effect_domain *domain,const struct ebpfos_drain_scan *drain,
 struct ebpfos_program_registration *registration,struct ebpfos_effect_registry *registry,ebpfos_u64 expected_handle)
{
 if(!domain || !drain || !registration || !registry)return -EINVAL;
 struct ebpfos_program_reference *reference=&registration->reference;
 if(!expected_handle || reference->handle!=expected_handle || reference->state!=EBPFOS_PROGRAM_PUBLISHED)return -ESTALE;
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);
 if(error)return error;
 if(domain->binding.code_version!=expected_handle || registration->ledger.owner!=expected_handle ||
    registration->ledger.incarnation!=domain->binding.incarnation)error=-ESTALE;
 else error=drained(&domain->binding,drain,generation);
 if(!error)error=remove_registrations(registration,registry);
 if(!error)error=close_reference(reference);
 if(!error){domain->binding.code_version=0;domain->binding.incarnation=generation+1;}
 release(&domain->inventory,generation);return error;
}
