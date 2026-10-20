/* SPDX-License-Identifier: GPL-2.0-only */
#include "extension_layout.h"
#include <linux/errno.h>
long long ebpfos_extension_layout_begin(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,struct ebpfos_extension_layout *layout,
 struct ebpfos_extension_registration *registration)
{
 if(domain->recovery)return -EBUSY;
 ebpfos_u64 selected=layout->preparation.selection.selected;
 unsigned int to_base=selected==domain->base_version;
 if(!selected || (to_base ? (!domain->bound || domain->binding.code_version!=registration->reference.handle ||
     registration->reference.state!=EBPFOS_PROGRAM_PUBLISHED) :
    (selected!=registration->reference.handle || domain->bound ||
     domain->binding.code_version!=domain->base_version || registration->reference.state!=EBPFOS_PROGRAM_PREPARED)))return -ESTALE;
 long long token=ebpfos_migration_begin(&domain->inventory,&domain->binding,scan,&layout->preparation,&layout->transaction);
 if(token<0)return token;
 layout->transaction.exports=domain->exports;layout->token=token;
 layout->to_base=to_base;layout->changed=0;layout->new_link_fd=0;
 domain->recovery=1;registration->reference.state=EBPFOS_PROGRAM_MIGRATING;
 return token;
}
static int finish_abort(struct ebpfos_extension_domain *domain,
 struct ebpfos_extension_layout *layout,struct ebpfos_extension_registration *registration,
 ebpfos_u64 token)
{
 int phase=ebpfos_migration_prepared(&domain->inventory,&domain->binding,&layout->transaction,token);
 if(phase<0)return phase;
 if(phase!=EBPFOS_MIGRATION_ABORTING)return -ESTALE;
 if(layout->changed){
  if(layout->to_base){
   int fd=ebpfos_program_attach_extension(registration->reference.fd,domain->target_fd,domain->target_btf_id);
   if(fd<0)return fd;
   domain->link_fd=fd;domain->bound=1;
  }else{
   int error=ebpfos_program_detach_link(layout->new_link_fd);if(error)return error;
   error=ebpfos_program_close(layout->new_link_fd);if(error)return error;
   layout->new_link_fd=0;
  }
  layout->changed=0;
 }
 domain->exports=layout->transaction.exports;domain->recovery=0;
 registration->reference.state=layout->to_base?EBPFOS_PROGRAM_PUBLISHED:EBPFOS_PROGRAM_PREPARED;
 return ebpfos_migration_complete(&domain->inventory,&domain->binding,&layout->transaction,token);
}
int ebpfos_extension_layout_abort(struct ebpfos_extension_domain *domain,
 struct ebpfos_extension_layout *layout,struct ebpfos_extension_registration *registration,
 ebpfos_u64 token,int error)
{
 if(!token || token!=layout->token)return -ESTALE;
 long long ready=ebpfos_migration_abort_prepare(&domain->inventory,&domain->binding,&layout->transaction,token,error);
 if(ready<0)return ready;
 return finish_abort(domain,layout,registration,ready);
}
int ebpfos_extension_layout_publish(struct ebpfos_extension_domain *domain,
 struct ebpfos_extension_layout *layout,struct ebpfos_extension_registration *registration,
 ebpfos_u64 token)
{
 if(!token || token!=layout->token)return -ESTALE;
 unsigned phase=__sync_val_compare_and_swap(&layout->transaction.cursor.phase,0,0);
 if(phase==EBPFOS_MIGRATION_ABORTING)return finish_abort(domain,layout,registration,token);
 if(layout->changed)return -EBUSY;
 long long ready=ebpfos_migration_publish_claim(&domain->inventory,&domain->binding,&layout->transaction,token);
 if(ready<0)return ready;
 int error;
 if(layout->to_base){
  error=ebpfos_program_detach_link(domain->link_fd);
  if(!error){
   layout->changed=1;
   error=ebpfos_program_close(domain->link_fd);
   if(!error){domain->link_fd=0;domain->bound=0;}
  }
 }else{
  int fd=ebpfos_program_attach_extension(registration->reference.fd,domain->target_fd,domain->target_btf_id);
  error=fd<0?fd:0;
  if(!error){layout->new_link_fd=fd;layout->changed=1;}
 }
 ready=error?ebpfos_migration_publish_failed(&domain->inventory,&domain->binding,&layout->transaction,token,error):
  ebpfos_migration_publish_ready(&domain->inventory,&domain->binding,&layout->transaction,token);
 if(ready<0)return ready;
 if(layout->transaction.cursor.phase==EBPFOS_MIGRATION_ABORTING)return finish_abort(domain,layout,registration,token);
 domain->exports=layout->transaction.exports;domain->recovery=0;
 if(layout->to_base){
  domain->extension_version=0;domain->registration_epoch=0;
  layout->base_ledger=layout->transaction.journal;
  registration->reference.state=EBPFOS_PROGRAM_PREPARED;
 }else{
  domain->link_fd=layout->new_link_fd;domain->bound=1;
  domain->extension_version=registration->reference.handle;domain->registration_epoch=token;
  registration->reference.state=EBPFOS_PROGRAM_PUBLISHED;
  registration->ledger=layout->transaction.journal;
 }
 layout->changed=0;layout->new_link_fd=0;
 return ebpfos_migration_complete(&domain->inventory,&domain->binding,&layout->transaction,token);
}
