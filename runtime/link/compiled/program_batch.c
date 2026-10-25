/* SPDX-License-Identifier: GPL-2.0-only */
#include "program_batch.h"
int ebpfos_program_batch_take(struct ebpfos_program_batch *batch,ebpfos_u64 expected)
{
 if(!batch)return -22;
 if(batch->epoch!=expected)return -116;
 if(batch->recovering)return -16;
 if(batch->epoch==~(ebpfos_u64)0)return -75;
 unsigned count=batch->count;
 if(!count||count>EBPFOS_PROGRAM_BATCH_CAPACITY)return -22;
 unsigned fd=batch->fds[count-1];batch->fds[count-1]=0;
 batch->count=count-1;batch->epoch=expected+1;return fd;
}
int ebpfos_program_batch_release(struct ebpfos_program_batch *batch,ebpfos_u64 expected)
{
 if(!batch)return -22;
 unsigned remaining=batch->count;
 if(remaining>EBPFOS_PROGRAM_BATCH_CAPACITY)return -22;
 if(batch->epoch!=expected)return -116;
 if(batch->epoch==~(ebpfos_u64)0)return -75;
 batch->recovering=1;
 for(unsigned i=0;i<EBPFOS_PROGRAM_BATCH_CAPACITY;++i){
  if(!remaining)break;
  int result=ebpfos_program_close(batch->fds[remaining-1]);
  if(result){batch->cleanup_error=result;return result;}
  batch->fds[remaining-1]=0;--remaining;batch->count=remaining;
 }
 batch->cleanup_error=0;batch->recovering=0;batch->epoch=expected+1;return 0;
}
int ebpfos_program_batch_load(struct ebpfos_program_batch *batch,ebpfos_u64 expected,
 const struct ebpfos_program_description *description,const struct bpf_insn *instructions,
 const struct bpf_func_info *functions,const struct ebpfos_program_attachment *attachment,
 const struct bpf_ebpfos_field_access *fields,unsigned count)
{
 if(!batch)return -22;
 if(batch->epoch!=expected)return -116;
 if(batch->recovering)return -16;
 if(batch->epoch==~(ebpfos_u64)0)return -75;
 unsigned owned=batch->count;
 if(owned>=EBPFOS_PROGRAM_BATCH_CAPACITY)return -28;
 int fd=ebpfos_program_load_fields(description,instructions,functions,attachment,fields,count);
 if(fd<0){
  batch->failure=fd;
  int inverse=ebpfos_program_batch_release(batch,expected);
  return inverse?inverse:fd;
 }
 /* Retain the checked cursor across the loader call. Its conservative
  * memory effects must not erase the index bound by forcing a reload. */
 batch->fds[owned]=fd;batch->count=owned+1;batch->epoch=expected+1;
 batch->failure=0;batch->cleanup_error=0;return fd;
}
