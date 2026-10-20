/* SPDX-License-Identifier: GPL-2.0-only */
#include "extension.h"
#include "execution_writer.h"
int ebpfos_extension_publish(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,const struct ebpfos_link_scan *selection,
 struct ebpfos_program_reference *candidate)
{
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);
 if(error)return error;
 error=drained(&domain->binding,scan,generation);
 if(!error && (domain->bound || domain->binding.code_version!=domain->base_version))error=-EBUSY;
 if(!error && selection->error)error=selection->error;
 if(!error && (!selection->finished || selection->remaining || selection->matches!=1 ||
    !selection->selected || selection->selected!=candidate->handle ||
    candidate->state!=EBPFOS_PROGRAM_PREPARED))error=-EINVAL;
 if(!error){
  int fd=ebpfos_program_attach_extension(candidate->fd,domain->target_fd,domain->target_btf_id);
  if(fd<0)error=fd;
  else {
   domain->link_fd=fd;domain->extension_version=candidate->handle;domain->bound=1;
   candidate->state=EBPFOS_PROGRAM_PUBLISHED;
   domain->binding.code_version=candidate->handle;domain->binding.incarnation=generation+1;
   __sync_val_compare_and_swap(&domain->binding.closed,1,0);
  }
 }
 release(&domain->inventory,generation);return error;
}
int ebpfos_extension_restore(struct ebpfos_extension_domain *domain,
 const struct ebpfos_drain_scan *scan,struct ebpfos_program_reference *candidate,
 ebpfos_u64 expected_version)
{
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);
 if(error)return error;
 error=drained(&domain->binding,scan,generation);
 if(!error && (!domain->bound || !expected_version ||
    domain->extension_version!=expected_version ||
    domain->binding.code_version!=expected_version || candidate->handle!=expected_version ||
    candidate->state!=EBPFOS_PROGRAM_PUBLISHED))error=-ESTALE;
 if(!error){
  error=ebpfos_program_close(domain->link_fd);
  if(!error){
   domain->link_fd=0;domain->extension_version=0;domain->bound=0;
   candidate->state=EBPFOS_PROGRAM_PREPARED;
   domain->binding.code_version=domain->base_version;domain->binding.incarnation=generation+1;
   __sync_val_compare_and_swap(&domain->binding.closed,1,0);
  }
 }
 release(&domain->inventory,generation);return error;
}
