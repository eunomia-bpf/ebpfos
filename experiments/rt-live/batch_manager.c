/* SPDX-License-Identifier: GPL-2.0-only */
#include "batch_manager.h"
struct live_batch_member live_members[EBPFOS_LIVE_MEMBER_CAPACITY];
struct live_batch_plan live_plan[EBPFOS_LIVE_MEMBER_CAPACITY];
struct live_batch_group live_group;
struct live_prepared live_batch_prepared;
struct ebpfos_program_batch live_batch_programs;
static unsigned preparation_member;
/* Each completed entry update has its own L1 grace period. This journal owns
 * a set of independent bindings; it does not claim an atomic scheduler cut.
 * Rollback is a new update of current state, never an old epoch snapshot. */
static __attribute__((noinline)) int restore_changed(void)
{
 int error=0;
 for(unsigned i=EBPFOS_LIVE_MEMBER_CAPACITY;i>0;--i) {
  struct live_batch_member *m=&live_members[i-1];
  if(!m->changed)continue;
  m->rollback_result=ebpfos_tracing_update(&m->binding,m->previous_fd,m->binding.epoch);
  if(m->rollback_result){if(!error)error=m->rollback_result;}
  else {m->changed=0;--live_group.changed;}
 }
 live_group.rollback_error=error;
 if(!error)live_group.phase=LIVE_GROUP_BOUND;
 return error;
}
static __attribute__((noinline)) int group_apply(struct ebpfos_native_function_request *request)
{
 if(request->epoch!=live_group.epoch)return -116;
 if(live_group.epoch==~(ebpfos_u64)0)return -75;
 if(request->operation==LIVE_GROUP_RECOVER) {
  if(live_group.phase!=LIVE_GROUP_RECOVERING)return -22;
  int error=restore_changed();++live_group.epoch;return error;
 }
 if(request->operation==LIVE_GROUP_BIND) {
  if(live_group.phase!=LIVE_GROUP_EMPTY||live_batch_programs.count)return -16;
  live_group.published=0;
  for(unsigned i=0;i<EBPFOS_LIVE_MEMBER_CAPACITY;++i) {
   struct live_batch_member *m=&live_members[i];
   if(!m->code[0].owned||!m->code[1].owned){m->result=-9;continue;}
   m->result=ebpfos_tracing_bind(&m->binding,m->code[0].fd,request->attachment_type);
   if(m->result>=0)++live_group.published;
  }
  live_group.phase=LIVE_GROUP_BOUND;++live_group.epoch;return live_group.published;
 }
 if(request->operation==LIVE_GROUP_UPDATE) {
  if(live_group.phase!=LIVE_GROUP_BOUND)return -16;
  live_group.failure=0;live_group.rollback_error=0;live_group.changed=0;
  for(unsigned i=0;i<EBPFOS_LIVE_MEMBER_CAPACITY;++i) {
   struct live_batch_member *m=&live_members[i];
   if(m->binding.state!=EBPFOS_TRACING_BOUND)continue;
   unsigned owner=live_plan[i].member,version=live_plan[i].version;
   int error=-22;
   if(owner<EBPFOS_LIVE_MEMBER_CAPACITY&&version<2&&live_members[owner].code[version].owned) {
    unsigned fd=live_members[owner].code[version].fd;
    m->previous_fd=m->binding.program_fd;
    error=fd==m->previous_fd?0:ebpfos_tracing_update(&m->binding,fd,m->binding.epoch);
    if(!error&&fd!=m->previous_fd){m->changed=1;++live_group.changed;}
   }
   m->result=error;
   if(error){
    live_group.failure=error;live_group.phase=LIVE_GROUP_RECOVERING;
    restore_changed();++live_group.epoch;return error;
   }
  }
  for(unsigned i=0;i<EBPFOS_LIVE_MEMBER_CAPACITY;++i)live_members[i].changed=0;
  live_group.changed=0;++live_group.epoch;return 0;
 }
 if(request->operation==LIVE_GROUP_REMOVE) {
  int error=0;
  for(unsigned i=EBPFOS_LIVE_MEMBER_CAPACITY;i>0;--i) {
   struct live_batch_member *m=&live_members[i-1];
   if(m->binding.state==EBPFOS_TRACING_EMPTY)continue;
   m->result=ebpfos_tracing_remove(&m->binding,m->binding.epoch);
   if(m->result){if(!error)error=m->result;}
   else {m->changed=0;--live_group.published;}
  }
  if(!error){live_group.phase=LIVE_GROUP_EMPTY;live_group.changed=0;}
  ++live_group.epoch;return error;
 }
 if(request->operation==LIVE_GROUP_CLOSE) {
  for(unsigned i=0;i<EBPFOS_LIVE_MEMBER_CAPACITY;++i)
   if(live_members[i].binding.state!=EBPFOS_TRACING_EMPTY)return -16;
  int error=ebpfos_program_batch_release(&live_batch_programs,live_batch_programs.epoch);
  if(error)return error;
  for(unsigned i=0;i<EBPFOS_LIVE_MEMBER_CAPACITY;++i)for(unsigned v=0;v<2;++v) {
   struct live_code_owner *c=&live_members[i].code[v];
   if(!c->owned)continue;
   int result=ebpfos_program_close(c->fd);
   if(result){if(!error)error=result;}
   else {c->fd=0;c->owned=0;}
  }
  ++live_group.epoch;return error;
 }
 return -22;
}
__attribute__((section("syscall"),used))
int live_batch_manager(struct live_batch_request *input)
{
 if(!input)return -22;
 struct ebpfos_native_function_request *request=&input->call;
 if(request->operation>=LIVE_GROUP_BIND){request->result=group_apply(request);return 0;}
 if(input->member>=EBPFOS_LIVE_MEMBER_CAPACITY){request->result=-22;return 0;}
 struct live_batch_member *m=&live_members[input->member];
 if(request->operation==LIVE_LOAD) {
  if(m->binding.state!=EBPFOS_TRACING_EMPTY||live_group.phase!=LIVE_GROUP_EMPTY||
     (live_batch_programs.count&&preparation_member!=input->member)) {request->result=-16;return 0;}
  if(live_batch_prepared.description.instructions>EBPFOS_LIVE_MAX_INSNS||
     live_batch_prepared.description.functions>EBPFOS_LIVE_MAX_FUNCTIONS||
     live_batch_prepared.field_count>EBPFOS_LIVE_MAX_FIELDS){request->result=-22;return 0;}
  request->result=ebpfos_program_batch_load(&live_batch_programs,request->epoch,
   &live_batch_prepared.description,live_batch_prepared.instructions,live_batch_prepared.functions,
   &live_batch_prepared.attachment,live_batch_prepared.field_count?live_batch_prepared.fields:0,live_batch_prepared.field_count);
  if(request->result>=0)preparation_member=input->member;
  return 0;
 }
 if(request->operation==LIVE_TAKE) {
  unsigned v=request->program_fd;
  if(v>=2||m->code[v].owned||preparation_member!=input->member){request->result=-16;return 0;}
  if(m->code[v].epoch==~(ebpfos_u64)0){request->result=-75;return 0;}
  request->result=ebpfos_program_batch_take(&live_batch_programs,request->epoch);
  if(request->result>=0){m->code[v].fd=request->result;m->code[v].owned=1;++m->code[v].epoch;}
  return 0;
 }
 request->result=-22;return 0;
}
char live_batch_license[] __attribute__((section("license"),used))="GPL";
