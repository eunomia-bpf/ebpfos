/* SPDX-License-Identifier: GPL-2.0-only */
#include "tracing.h"
int ebpfos_tracing_bind(struct ebpfos_tracing_binding *binding,unsigned int program_fd,
 unsigned int expected_type)
{
 if(!binding || binding->state!=EBPFOS_TRACING_EMPTY)return -16;
 if(binding->epoch==~(ebpfos_u64)0)return -75;
 int fd=ebpfos_program_attach_tracing(program_fd,expected_type,0);
 if(fd<0)return fd;
 binding->link_fd=fd;binding->program_fd=program_fd;binding->pending_fd=0;
 ++binding->epoch;binding->state=EBPFOS_TRACING_BOUND;return fd;
}
int ebpfos_tracing_update(struct ebpfos_tracing_binding *binding,unsigned int new_program_fd,
 ebpfos_u64 expected_epoch)
{
 if(!binding || binding->state!=EBPFOS_TRACING_BOUND)return -16;
 if(binding->epoch!=expected_epoch)return -116;
 if(binding->epoch==~(ebpfos_u64)0)return -75;
 binding->pending_fd=new_program_fd;binding->state=EBPFOS_TRACING_UPDATING;
 int result=ebpfos_program_update_tracing(binding->link_fd,new_program_fd,binding->program_fd);
 if(!result){binding->program_fd=new_program_fd;++binding->epoch;}
 binding->pending_fd=0;binding->state=EBPFOS_TRACING_BOUND;return result;
}
int ebpfos_tracing_remove(struct ebpfos_tracing_binding *binding,ebpfos_u64 expected_epoch)
{
 if(!binding)return -22;
 if(binding->epoch!=expected_epoch)return -116;
 if(binding->state!=EBPFOS_TRACING_BOUND && binding->state!=EBPFOS_TRACING_DETACHED)return -16;
 if(binding->state==EBPFOS_TRACING_BOUND){
  binding->state=EBPFOS_TRACING_REMOVING;
  int result=ebpfos_program_detach_tracing(binding->link_fd);
  if(result){binding->state=EBPFOS_TRACING_BOUND;return result;}
  binding->state=EBPFOS_TRACING_DETACHED;
 }
 int result=ebpfos_program_close(binding->link_fd);
 if(result)return result;
 binding->link_fd=0;binding->program_fd=0;binding->pending_fd=0;
 binding->state=EBPFOS_TRACING_EMPTY;return 0;
}
