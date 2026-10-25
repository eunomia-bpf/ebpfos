/* SPDX-License-Identifier: GPL-2.0-only */
#include "entry_set_effects.h"
#include "execution_writer.h"
int ebpfos_entry_set_publish_effects(struct ebpfos_program_effect_domain *domain,const struct ebpfos_drain_scan *drain,
 const struct ebpfos_link_scan *selection,struct ebpfos_entry_set_registration *registration,struct ebpfos_effect_registry *registry)
{
 if(!domain || !drain || !selection || !registration || !registry)return -EINVAL;
 struct ebpfos_entry_set *set=&registration->set;
 if(set->error)return set->error;
 if(set->state!=EBPFOS_SET_READY || !set->handle || set->loaded!=set->expected)return -EAGAIN;
 if(selection->selected!=set->handle || registration->ledger.owner!=set->handle)return -ESTALE;
 int error=ebpfos_execution_publish_effects(&domain->inventory,&domain->binding,drain,selection,&registration->ledger,registry);
 if(!error)set->state=EBPFOS_SET_PUBLISHED;
 return error;
}
int ebpfos_entry_set_retire_effects(struct ebpfos_program_effect_domain *domain,const struct ebpfos_drain_scan *drain,
 struct ebpfos_entry_set_registration *registration,struct ebpfos_effect_registry *registry,ebpfos_u64 expected)
{
 if(!domain || !drain || !registration || !registry)return -EINVAL;
 struct ebpfos_entry_set *set=&registration->set;
 struct ebpfos_effect_ledger *ledger=&registration->ledger;
 if(!expected || set->handle!=expected || set->state!=EBPFOS_SET_PUBLISHED || ledger->owner!=expected)return -ESTALE;
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);if(error)return error;
 if(domain->binding.code_version==expected){
  if(ledger->incarnation!=domain->binding.incarnation)error=-ESTALE;
  else error=drained(&domain->binding,drain,generation);
 }else if(drain->error)error=drain->error;
 else if(!drain->finished || drain->remaining)error=-EAGAIN;
 else if(drain->blockers)error=-EBUSY;
 else if(drain->inventory_generation!=generation || drain->retiring_version!=expected)error=-ESTALE;
 if(!error)error=ebpfos_effect_remove(ledger,registry);
 if(!error){
  if(domain->binding.code_version==expected){domain->binding.code_version=0;domain->binding.incarnation=generation+1;}
  set->state=EBPFOS_SET_CLOSING;
 }
 release(&domain->inventory,generation);return error;
}
static int closable(const struct ebpfos_entry_set_registration *registration,ebpfos_u64 expected)
{
 if(!expected || registration->set.handle!=expected)return -ESTALE;
 if(registration->ledger.owner && registration->ledger.owner!=expected)return -ESTALE;
 if(registration->ledger.applied || registration->ledger.state==EBPFOS_EFFECT_PUBLISHED)return -EBUSY;
 return 0;
}
int ebpfos_entry_set_close_effects(struct ebpfos_entry_set_registration *registration,struct ebpfos_entry_set_member *member,ebpfos_u64 expected)
{
 if(!registration || !member)return -EINVAL;
 int error=closable(registration,expected);return error?error:ebpfos_entry_set_close(&registration->set,member,expected);
}
int ebpfos_entry_set_clear_effects(struct ebpfos_entry_set_registration *registration,ebpfos_u64 expected)
{
 if(!registration)return -EINVAL;
 int error=closable(registration,expected);if(error)return error;
 error=ebpfos_entry_set_clear(&registration->set,expected);
 if(!error)registration->ledger=(struct ebpfos_effect_ledger){0};
 return error;
}
