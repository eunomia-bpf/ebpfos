/* SPDX-License-Identifier: GPL-2.0-only */
#include "extension.h"
#include "execution_writer.h"
static void clear_registration(struct ebpfos_extension_domain *domain,
 struct ebpfos_program_reference *candidate)
{
 domain->link_fd=0;domain->extension_version=0;domain->registration_epoch=0;
 domain->bound=0;domain->recovery=0;candidate->state=EBPFOS_PROGRAM_PREPARED;
}
static int publish(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,const struct ebpfos_link_scan *selection,
 struct ebpfos_program_reference *candidate,struct ebpfos_effect_ledger *ledger)
{
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);
 if(error)return error;
 error=drained(&domain->binding,scan,generation);
 if(!error && (domain->bound || domain->recovery ||
    domain->binding.code_version!=domain->base_version))error=-EBUSY;
 if(!error && selection->error)error=selection->error;
 if(!error && (!selection->finished || selection->remaining || selection->matches!=1 ||
    !selection->selected || selection->selected!=candidate->handle ||
    candidate->state!=EBPFOS_PROGRAM_PREPARED))error=-EINVAL;
 if(!error && ledger && ledger->owner!=candidate->handle)error=-ESTALE;
 if(!error){
  domain->extension_version=candidate->handle;domain->registration_epoch=generation+1;
  domain->recovery=1;candidate->state=EBPFOS_PROGRAM_MIGRATING;
  if(ledger)error=ebpfos_effect_apply(ledger,&domain->exports,generation+1);
  if(!error){
   int fd=ebpfos_program_attach_extension(candidate->fd,domain->target_fd,domain->target_btf_id);
   if(fd<0)error=fd;
   else {domain->link_fd=fd;domain->bound=1;}
  }
  if(!error && ledger)error=ebpfos_effect_commit(ledger);
  if(!error){
   candidate->state=EBPFOS_PROGRAM_PUBLISHED;domain->recovery=0;
   domain->binding.code_version=candidate->handle;domain->binding.incarnation=generation+1;
   __sync_val_compare_and_swap(&domain->binding.closed,1,0);
  }else{
   int inverse=0;
   if(domain->bound){
    inverse=ebpfos_program_detach_link(domain->link_fd);
    if(!inverse)inverse=ebpfos_program_close(domain->link_fd);
    if(!inverse){domain->bound=0;domain->link_fd=0;}
   }
   if(!inverse && ledger)inverse=ebpfos_effect_rollback(ledger,&domain->exports);
   if(inverse)error=inverse;
   else clear_registration(domain,candidate);
  }
 }
 release(&domain->inventory,generation);return error;
}
int ebpfos_extension_publish(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,const struct ebpfos_link_scan *selection,
 struct ebpfos_program_reference *candidate)
{ return publish(domain,scan,selection,candidate,0); }
int ebpfos_extension_publish_effects(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,const struct ebpfos_link_scan *selection,
 struct ebpfos_extension_registration *registration)
{ return publish(domain,scan,selection,&registration->reference,&registration->ledger); }
static int restore(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,struct ebpfos_program_reference *candidate,
 struct ebpfos_effect_ledger *ledger,ebpfos_u64 expected_epoch)
{
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);
 if(error)return error;
 error=drained(&domain->binding,scan,generation);
 if(!error && (!expected_epoch || domain->registration_epoch!=expected_epoch ||
    !candidate->handle || domain->extension_version!=candidate->handle ||
    (!domain->recovery && (domain->binding.code_version!=candidate->handle ||
      candidate->state!=EBPFOS_PROGRAM_PUBLISHED)) ||
    (domain->recovery && candidate->state!=EBPFOS_PROGRAM_MIGRATING)))error=-ESTALE;
 if(!error){
  domain->recovery=1;candidate->state=EBPFOS_PROGRAM_MIGRATING;
  if(ledger){
   if(ledger->state==EBPFOS_EFFECT_PUBLISHED)error=ebpfos_effect_remove(ledger,&domain->exports);
   else if(ledger->state!=EBPFOS_EFFECT_REMOVED)error=ebpfos_effect_rollback(ledger,&domain->exports);
  }
  if(!error && domain->bound){
   error=ebpfos_program_detach_link(domain->link_fd);
   if(!error)error=ebpfos_program_close(domain->link_fd);
   if(!error){domain->bound=0;domain->link_fd=0;}
  }
  if(!error){
   clear_registration(domain,candidate);
   domain->binding.code_version=domain->base_version;domain->binding.incarnation=generation+1;
   __sync_val_compare_and_swap(&domain->binding.closed,1,0);
  }
 }
 release(&domain->inventory,generation);return error;
}
int ebpfos_extension_restore(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,struct ebpfos_program_reference *candidate,
 ebpfos_u64 expected_epoch)
{ return restore(domain,scan,candidate,0,expected_epoch); }
int ebpfos_extension_restore_effects(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,struct ebpfos_extension_registration *registration,
 ebpfos_u64 expected_epoch)
{ return restore(domain,scan,&registration->reference,&registration->ledger,expected_epoch); }
