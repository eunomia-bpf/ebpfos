// SPDX-License-Identifier: GPL-2.0-only
// Separate-KVM bootstrap and observations; transaction policy is compiled C.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <thread>
#include <vector>
#include <sched.h>
#include "handover_fixture.h"
#include "layout_fixture.h"
#include "layout_types.h"
#include "../../tools/componentizer/component_link/loaded_exports.h"
extern "C" int native_layout_worker(const rt_layout_request *);
extern "C" int native_layout_manager(const rt_layout_request *);
extern "C" struct rt_layout_control_data native_layout_control_data;
extern "C" rt_layout_old_storage native_layout_old;
extern "C" rt_layout_new_storage native_layout_new;
extern "C" int native_handover_worker(const rt_handover_request *);
extern "C" int native_handover_manager(const rt_handover_request *);
extern "C" struct rt_handover_data native_handover_data;
static bool pin(unsigned cpu) {cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);return !sched_setaffinity(0,sizeof(set),&set);}
static bool retained_equal(const minmax &before,const minmax_v2 &after)
{ for(unsigned int i=0;i<3;++i)if(before.s[i].t!=after.s[i].t || before.s[i].v!=after.s[i].v)return false;return true; }
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 if(!pin(0))return 3;
 bpf_object *object=nullptr;int worker=-1,manager=-1,map=-1;
 unsigned key=0,failures=0,observations=0,source_calls=0,publications=0,aborts=0,denials=0;
 ebpfos_u64 versions[2]={41,42},targets[2][2]={{41,51},{42,52}};
 unsigned offsets[4]={},map_size=0;ebpfos_u64 runtime_versions[2]={71,72};int runtime_worker=-1,runtime_manager=-1;struct rt_handover_data handover={};
 struct rt_layout_control_data data={};rt_layout_old_storage old={};rt_layout_new_storage next={};
 if(compiled){
  bpf_object_open_opts options={};options.sz=sizeof(options);object=bpf_object__open_file("/layout.o",&options);
  if(libbpf_get_error(object))return 4;
  bpf_program *program;unsigned count=0;bpf_object__for_each_program(program,object)++count;
  std::vector<std::vector<char>> logs(count,std::vector<char>(8<<20));unsigned index=0;
  bpf_object__for_each_program(program,object){bpf_program__set_log_level(program,4);bpf_program__set_log_buf(program,logs[index++].data(),8<<20);}
  int error=bpf_object__load(object);
  std::ofstream("/output/admission.csv")<<"error,programs,log_level,log_capacity\n"<<error<<','<<count<<",4,"<<(8<<20)<<'\n';index=0;
  bpf_object__for_each_program(program,object){std::ofstream(std::string("/output/")+bpf_program__name(program)+"-verifier.log")<<logs[index++].data();bpf_program__set_log_buf(program,nullptr,0);}
  if(error)return 5;
  auto *entry=bpf_object__find_program_by_name(object,"rt_layout_worker");auto *control=bpf_object__find_program_by_name(object,"rt_layout_manager");
  if(!entry || !control)return 5;worker=bpf_program__fd(entry);manager=bpf_program__fd(control);
  auto *re=bpf_object__find_program_by_name(object,"rt_handover_worker");auto *rm=bpf_object__find_program_by_name(object,"rt_handover_manager");
  if(!re || !rm)return 5;runtime_worker=bpf_program__fd(re);runtime_manager=bpf_program__fd(rm);
  bpf_map *candidate;bpf_object__for_each_map(candidate,object)if(strstr(bpf_map__name(candidate),".bss")){map=bpf_map__fd(candidate);map_size=bpf_map__value_size(candidate);}
  if(map<0)return 6;
  auto *btf=bpf_object__btf(object);int section=btf__find_by_name_kind(btf,".bss",BTF_KIND_DATASEC);if(section<0)return 6;
  auto *type=btf__type_by_id(btf,section);const char *names[4]={"rt_layout_control_data","rt_layout_old","rt_layout_new","rt_handover_data"};
  unsigned sizes[4]={sizeof(data),sizeof(old),sizeof(next),sizeof(handover)},found=0;
  for(unsigned i=0;i<btf_vlen(type);++i){auto &variable=btf_var_secinfos(type)[i];auto *vt=btf__type_by_id(btf,variable.type);auto *name=btf__name_by_offset(btf,vt->name_off);
   for(unsigned n=0;n<4;++n)if(!strcmp(name,names[n])){if(variable.size!=sizes[n] || variable.offset+variable.size>map_size)return 6;offsets[n]=variable.offset;found|=1U<<n;}}
  if(found!=15)return 6;
  std::ofstream exports("/output/export.csv");exports<<"version,member,program_id,btf_id,function_btf_id,function_index,instructions,jit_bytes,jit_functions\n";
  for(unsigned v=0;v<2;++v)for(unsigned m=0;m<2;++m){component_link::LoadedExport source;auto name="v"+std::to_string(v+1)+"_minmax_running_"+(m?"max":"min");
   if(component_link::loadedExport(object,entry,name.c_str(),source))return 6;
   targets[v][m]=source.handle();if(!m)versions[v]=source.handle();
   exports<<v+1<<','<<(m?"max":"min")<<','<<source.program_id<<','<<source.btf_id<<','<<source.function_btf_id<<','<<source.function_index<<','<<source.instructions<<','<<source.jit_bytes<<','<<source.jit_functions<<'\n';}
  for(unsigned v=0;v<2;++v){component_link::LoadedExport source;auto name="rt"+std::to_string(v+1)+"_rt_runtime_driver";
   if(component_link::loadedExport(object,re,name.c_str(),source))return 6;runtime_versions[v]=source.handle();
   exports<<v+1<<",runtime,"<<source.program_id<<','<<source.btf_id<<','<<source.function_btf_id<<','<<source.function_index<<','<<source.instructions<<','<<source.jit_bytes<<','<<source.jit_functions<<'\n';}
 }
 std::vector<unsigned char> memory(map_size);
 auto read=[&](){
  if(compiled){if(bpf_map_lookup_elem(map,&key,memory.data()))return false;memcpy(&data,memory.data()+offsets[0],sizeof(data));memcpy(&old,memory.data()+offsets[1],sizeof(old));memcpy(&next,memory.data()+offsets[2],sizeof(next));memcpy(&handover,memory.data()+offsets[3],sizeof(handover));}
  else {data=native_layout_control_data;old=native_layout_old;next=native_layout_new;handover=native_handover_data;}
  return true;
 };
 auto invoke=[&](bool body,unsigned operation,unsigned slot=0,unsigned seed=0,unsigned method=0){
  rt_layout_request request={operation,slot,seed,method};
  if(!compiled)return body?native_layout_worker(&request):native_layout_manager(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(body?worker:manager,&run))return -1000;return (int)run.retval;
 };
 for(unsigned v=0;v<2;++v){std::ifstream file("/contract-v"+std::to_string(v+1)+"-min.bin",std::ios::binary);file.read((char *)&data.providers[v].contract,sizeof(ebpfos_link_contract));if(!file || file.peek()!=std::ifstream::traits_type::eof())return 6;
  data.providers[v].version=versions[v];for(unsigned m=0;m<2;++m)data.providers[v].targets[m]=targets[v][m];}

 for(unsigned v=0;v<2;++v){std::ifstream file("/contract-rt"+std::to_string(v+1)+".bin",std::ios::binary);file.read((char *)&handover.providers[v].contract,sizeof(ebpfos_link_contract));if(!file || file.peek()!=std::ifstream::traits_type::eof())return 6;handover.providers[v].version=runtime_versions[v];}
 handover.required=handover.providers[0].contract;
 handover.binding.code_version=runtime_versions[0];
 data.binding.code_version=versions[0];data.binding.closed=1;
 for(unsigned slot=0;slot<3;++slot)for(auto &sample:old.objects[slot].s){sample.t=0xfffffff0U+slot;sample.v=100+slot;}
 if(compiled){memcpy(memory.data()+offsets[0],&data,sizeof(data));memcpy(memory.data()+offsets[1],&old,sizeof(old));memcpy(memory.data()+offsets[2],&next,sizeof(next));memcpy(memory.data()+offsets[3],&handover,sizeof(handover));if(bpf_map_update_elem(map,&key,memory.data(),BPF_ANY))return 7;}
 else {native_layout_control_data=data;native_layout_old=old;native_layout_new=next;native_handover_data=handover;}
 auto version=[&](ebpfos_u64 value){return value==versions[0]?1ULL:value==versions[1]?2ULL:0ULL;};
 auto target=[&](ebpfos_u64 value){if(!value)return 0ULL;for(unsigned v=0;v<2;++v)for(unsigned m=0;m<2;++m)if(value==targets[v][m])return 1ULL+v*2+m;
  for(unsigned v=0;v<2;++v)for(unsigned m=0;m<2;++m)if((value^1)==targets[v][m])return 101ULL+v*2+m;++failures;return 999ULL;};
 auto runtime_version=[&](ebpfos_u64 value){return value==runtime_versions[0]?1ULL:value==runtime_versions[1]?2ULL:0ULL;};
 auto call=[&](bool body,unsigned operation,unsigned slot=0,ebpfos_u64 incarnation=0){
  rt_handover_request request={operation,slot,0,0,incarnation};
  if(!compiled)return body?native_handover_worker(&request):native_handover_manager(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(body?runtime_worker:runtime_manager,&run))return -1000;return (int)run.retval;
 };
 std::ofstream states("/output/storage.csv");states<<"trial,stage,normalized_storage_hex\n";
 printf("trial,stage,result,runtime,closed,generation,holders,incarnation,first,second,drivers,finished,layout,layout_closed,layout_generation,phase,completed,journal_applied,journal_state,slot,source_calls,old_t0,old_v0,old_t1,old_v1,old_t2,old_v2,new_t0,new_v0,new_t1,new_v1,new_t2,new_v2,reserved\n");
 auto observe=[&](unsigned trial,const char *stage,int result,unsigned active,unsigned closed){
  if(!read())return false;
  failures+=runtime_version(handover.binding.code_version)!=active+1 || handover.binding.closed!=closed;
  for(unsigned slot=0;slot<3;++slot){
   printf("%u,%s,%d,%u,%llu,%llu,%u,%llu,%u,%u,%u,%u,%llu,%llu,%llu,%u,%llu,%u,%u,%u,%u",trial,stage,result,active+1,handover.binding.closed,handover.inventory.generation,handover.slots[0].record.holders,handover.slots[0].incarnation,handover.first,handover.second,handover.drivers,handover.finished,version(data.binding.code_version),data.binding.closed,data.inventory.generation,data.domain.cursor.phase,data.domain.cursor.completed,data.domain.journal.applied,data.domain.journal.state,slot,data.calls[slot]);
   for(auto &sample:old.objects[slot].s)printf(",%u,%u",sample.t,sample.v);for(auto &sample:next.objects[slot].s)printf(",%u,%u",sample.t,sample.v);printf(",%llu\n",next.objects[slot].reserved);
  }
  auto normalized=data;auto gate=handover;
  gate.binding.code_version=runtime_version(gate.binding.code_version);gate.scan.retiring_version=runtime_version(gate.scan.retiring_version);gate.selection.selected=runtime_version(gate.selection.selected);
  for(auto &p:gate.providers)p.version=runtime_version(p.version);for(auto &p:gate.slots)p.record.code_version=runtime_version(p.record.code_version);
  normalized.binding.code_version=version(normalized.binding.code_version);normalized.scan.retiring_version=version(normalized.scan.retiring_version);normalized.selection.selected=version(normalized.selection.selected);
  normalized.domain.cursor.retiring_version=version(normalized.domain.cursor.retiring_version);normalized.domain.cursor.selected_version=version(normalized.domain.cursor.selected_version);normalized.preparation.selection.selected=version(normalized.preparation.selection.selected);
  for(auto &p:normalized.slots)p.record.code_version=version(p.record.code_version);
  for(auto &p:normalized.providers){p.version=version(p.version);for(auto &t:p.targets)t=target(t);}
  for(auto &c:normalized.domain.exports.cells){c.owner=version(c.owner);c.target=target(c.target);}
  for(auto *jp:{&normalized.ledgers[0],&normalized.ledgers[1],&normalized.domain.journal,&normalized.preparation.journal,&normalized.unrelated}){auto &j=*jp;j.owner=version(j.owner);for(auto &r:j.records){r.before.owner=version(r.before.owner);r.after.owner=version(r.after.owner);r.before.target=target(r.before.target);r.after.target=target(r.after.target);}}
  states<<trial<<','<<stage<<',';
  auto hex=[&](const void *value,unsigned size){auto *bytes=(const unsigned char *)value;const char *digits="0123456789abcdef";for(unsigned i=0;i<size;++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&gate,sizeof(gate));hex(&normalized,sizeof(normalized));hex(&old,sizeof(old));hex(&next,sizeof(next));states<<'\n';++observations;
  if(failures)fprintf(stderr,"trial %u stage %s: failures %u\n",trial,stage,failures);return true;
 };
 for(unsigned op:{6U,1U,7U})failures+=invoke(false,op)!=0;
 if(!observe(8,"initial_source_and_runtime",0,0,0))return 7;
 std::ofstream timings("/output/timings.csv");timings<<"trial,saved_continuation,publication_ns,close_to_publication_ns\n";
 for(unsigned trial=0;trial<8;++trial){
  unsigned previous=trial%2,candidate=1-previous;bool saved=trial%2;
  auto report=[&](const char *stage,int result,unsigned current,unsigned closed){return observe(trial,stage,result,current,closed);};
  for(unsigned slot=0;slot<3;++slot){failures+=invoke(true,11,slot,trial*17+slot,slot==1)!=0;source_calls+=2;}
  failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,6,candidate)!=0;
  failures+=call(false,6,candidate)!=0;
  std::thread actor;int actor_result=-999;
  if(saved)failures+=call(true,1)!=0;
  else {
   actor=std::thread([&]{if(!pin(1)){actor_result=-998;return;}actor_result=call(true,0);});
   auto start=std::chrono::steady_clock::now();
   for(;;){unsigned waiting;if(compiled){if(!read())return 7;waiting=handover.waiting;}else waiting=__sync_val_compare_and_swap(&native_handover_data.waiting,0,0);
    if(waiting){if(!read())return 7;break;}
    if(std::chrono::steady_clock::now()-start>std::chrono::seconds(10)){call(false,0);actor.join();return 8;}std::this_thread::yield();}
  }
  if(!report(saved?"returned_prefix_retains_runtime_continuation":"held_runtime_call_after_first_object",0,previous,0))return 7;
  failures+=data.domain.cursor.completed!=1 || !(data.inventory.generation&1) || handover.first!=previous+1;
  auto current_old=old;auto current_new=next;
  auto close_start=std::chrono::steady_clock::now();failures+=call(false,3)!=0;failures+=call(false,1)!=-16;failures+=call(false,7)!=-16;
  if(!report("runtime_publication_refuses_live_holder",-16,previous,1))return 7;
  auto deny=[&](){auto d=data;auto h=handover;auto a=old;auto z=next;
   for(unsigned i=0;i<8;++i){int r=call(true,1,1);failures+=r!=-11;denials+=r==-11;r=invoke(true,11,2,trial);failures+=r!=-11;denials+=r==-11;}
   if(!read())return false;failures+=memcmp(&d,&data,sizeof(data))||memcmp(&h,&handover,sizeof(handover))||memcmp(&a,&old,sizeof(old))||memcmp(&z,&next,sizeof(next));return true;};
  if(!deny())return 7;
  if(saved){
   if(!read())return 7;auto nonce=handover.slots[0].incarnation;
   failures+=call(true,2,0,nonce+2)!=-116;if(!report("stale_continuation_cannot_enter_old_runtime",-116,previous,1))return 7;
   failures+=call(true,3,0,nonce)!=-125;++aborts;
   if(!report("old_runtime_cancels_while_admission_closed",-125,previous,1))return 7;
   failures+=data.domain.cursor.phase!=EBPFOS_MIGRATION_ABORTED || handover.slots[0].record.holders || (data.inventory.generation&1);
   failures+=previous?memcmp(&current_new,&next,sizeof(next)):memcmp(&current_old,&old,sizeof(old));
   failures+=call(false,4,previous)!=0;failures+=invoke(false,4,previous)!=0;
   failures+=invoke(true,11,0,trial*17+7)!=0;source_calls+=2;
   if(!report("aborted_runtime_update_retains_source_work",0,previous,0))return 7;
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,6,candidate)!=0;
   failures+=call(true,1)!=0;failures+=call(false,3)!=0;failures+=call(false,1)!=-16;
   if(!report("fresh_saved_migration_blocks_runtime_switch",-16,previous,1))return 7;
   failures+=call(true,2,0,handover.slots[0].incarnation)!=0;
  }else {failures+=call(false,0)!=0;actor.join();failures+=actor_result!=0;}
  if(!report("old_runtime_finishes_before_replacement",0,previous,1))return 7;
  failures+=handover.first!=previous+1 || handover.second!=previous+1 || handover.slots[0].record.holders ||
   data.domain.cursor.phase!=EBPFOS_MIGRATION_PUBLISHED || version(data.binding.code_version)!=candidate+1;
  for(unsigned slot=0;slot<3;++slot)failures+=!retained_equal(old.objects[slot],next.objects[slot]) || next.objects[slot].reserved;
  failures+=call(false,1)!=0;failures+=call(false,4,previous)!=0;failures+=call(false,3)!=0;
  failures+=call(false,7)!=-116;if(!report("stale_zero_cannot_replace_runtime",-116,previous,1))return 7;
  failures+=call(false,1)!=0;
  auto start=std::chrono::steady_clock::now();int result=call(false,7);
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
  auto total=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-close_start).count();
  failures+=result!=0;publications+=result==0;if(!report("new_runtime_published_after_zero",result,candidate,0))return 7;
  failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,9,previous)!=0;failures+=invoke(false,1)!=0;
  failures+=invoke(false,6,previous)!=0;failures+=call(true,1)!=0;
  if(!report("new_entry_reaches_replacement_runtime",0,candidate,0))return 7;
  failures+=handover.first!=candidate+1 || handover.slots[0].record.holders!=EBPFOS_SAVED_RETURN;
  failures+=call(true,3,0,handover.slots[0].incarnation)!=-125;++aborts;
  if(!report("replacement_runtime_cancels_its_own_prefix",-125,candidate,0))return 7;
  failures+=handover.second!=candidate+1 || handover.slots[0].record.holders;
  failures+=invoke(false,4,candidate)!=0;
  for(unsigned slot=0;slot<3;++slot){failures+=invoke(true,11,slot,trial*17+slot+9,slot==1)!=0;source_calls+=2;}
  if(!report("new_layout_calls_after_runtime_handover",0,candidate,0))return 7;
  failures+=call(false,25)!=0;
  timings<<trial<<','<<saved<<','<<elapsed<<','<<total<<'\n';
 }
 std::ofstream("/output/verdict.csv")<<"trials,runtime_publications,source_calls,migration_cancellations,denials,observations,failures\n8,"<<publications<<','<<source_calls<<','<<aborts<<','<<denials<<','<<observations<<','<<failures<<'\n';
 if(object)bpf_object__close(object);return failures?10:0;
}
