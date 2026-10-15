/* SPDX-License-Identifier: GPL-2.0-only */
#include "manager.h"
struct ebpfos_tracing_binding live_binding;
struct ebpfos_program_batch live_programs;
struct live_prepared live_prepared;
struct live_code_owner live_code[2];
__attribute__((section("syscall"),used))
int live_manager(struct ebpfos_native_function_request *request)
{
 if(!request)return -22;
 if(request->operation==LIVE_LOAD) {
  if(live_binding.state!=EBPFOS_TRACING_EMPTY)return -16;
  if(live_prepared.description.instructions>EBPFOS_LIVE_MAX_INSNS||
     live_prepared.description.functions>EBPFOS_LIVE_MAX_FUNCTIONS||
     live_prepared.field_count>EBPFOS_LIVE_MAX_FIELDS)return -22;
  request->result=ebpfos_program_batch_load(&live_programs,request->epoch,
   &live_prepared.description,live_prepared.instructions,live_prepared.functions,
   &live_prepared.attachment,live_prepared.field_count?live_prepared.fields:0,live_prepared.field_count);
  return 0;
 }
 if(request->operation==LIVE_RELEASE) {
  /* Never release program ownership while an entry remains registered. */
  request->result=live_binding.state==EBPFOS_TRACING_EMPTY?
   ebpfos_program_batch_release(&live_programs,request->epoch):-16;
  return 0;
 }
 if(request->operation==LIVE_TAKE) {
  unsigned index=request->program_fd;
  if(index>=2||live_code[index].owned){request->result=-16;return 0;}
  if(live_code[index].epoch==~(ebpfos_u64)0){request->result=-75;return 0;}
  request->result=ebpfos_program_batch_take(&live_programs,request->epoch);
  if(request->result>=0){live_code[index].fd=request->result;live_code[index].owned=1;++live_code[index].epoch;}
  return 0;
 }
 if(request->operation==LIVE_CLOSE) {
  unsigned index=request->program_fd;
  if(index>=2||!live_code[index].owned){request->result=-22;return 0;}
  if(live_code[index].epoch!=request->epoch){request->result=-116;return 0;}
  if((live_binding.state!=EBPFOS_TRACING_EMPTY&&live_code[index].fd==live_binding.program_fd)||
     (live_binding.state==EBPFOS_TRACING_UPDATING&&live_code[index].fd==live_binding.pending_fd))
   {request->result=-16;return 0;}
  request->result=ebpfos_program_close(live_code[index].fd);
  if(!request->result){live_code[index].fd=0;live_code[index].owned=0;}
  return 0;
 }
 return ebpfos_native_function_apply(&live_binding,request);
}
char live_license[] __attribute__((section("license"),used))="GPL";
