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
#include "layout_fixture.h"
#ifndef RT_LAYOUT_TYPES_HEADER
#define RT_LAYOUT_TYPES_HEADER "layout_types.h"
#endif
#include RT_LAYOUT_TYPES_HEADER
#include "../../tools/componentizer/component_link/loaded_exports.h"
extern "C" int native_layout_worker(const rt_layout_request *);
extern "C" int native_layout_manager(const rt_layout_request *);
extern "C" struct rt_layout_control_data native_layout_control_data;
extern "C" rt_layout_old_storage native_layout_old;
extern "C" rt_layout_new_storage native_layout_new;
static bool pin(unsigned cpu) {cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);return !sched_setaffinity(0,sizeof(set),&set);}
static ebpfos_u64 identity(const ebpfos_effect_ledger &ledger) {
#ifdef EBPFOS_EFFECT_IDENTITIES
 return ledger.incarnation;
#else
 (void)ledger;return 0;
#endif
}
static ebpfos_u64 identity(const ebpfos_effect_cell &cell) {
#ifdef EBPFOS_EFFECT_IDENTITIES
 return cell.incarnation;
#else
 (void)cell;return 0;
#endif
}
static ebpfos_u64 identity(const ebpfos_entry_binding &binding) {
#ifdef EBPFOS_EFFECT_IDENTITIES
 return binding.incarnation;
#else
 (void)binding;return 0;
#endif
}
#ifdef RT_LAYOUT_PCPU
static bool retained_equal(const pcpu_block_md &before,const pcpu_block_md_v2 &after)
{ return !memcmp(&before,&after.scan_hint,sizeof(before)); }
#else
static bool retained_equal(const minmax &before,const minmax_v2 &after)
{ for(unsigned int i=0;i<3;++i)if(before.s[i].t!=after.s[i].t || before.s[i].v!=after.s[i].v)return false;return true; }
#endif
int main(int argc,char **argv)
{
 if(argc!=2 && argc!=3)return 2;
 bool reactivation=argc==3 && (!strcmp(argv[2],"reactivation-counterexample") || !strcmp(argv[2],"reactivation-fixed"));
 bool registrations=argc==3 && (!strcmp(argv[2],"registration-counterexample") || !strcmp(argv[2],"registration-fixed"));
 bool tokens=argc==3 && (!strcmp(argv[2],"token-counterexample") || !strcmp(argv[2],"token-fixed"));
 bool recovery=argc==3 && !tokens && !registrations && !reactivation, unrelated=recovery && !strncmp(argv[2],"journal-",8);
 bool counterexample=(reactivation && !strcmp(argv[2],"reactivation-counterexample")) || (registrations && !strcmp(argv[2],"registration-counterexample")) || (tokens && !strcmp(argv[2],"token-counterexample")) || (recovery && (!strcmp(argv[2],"counterexample") || !strcmp(argv[2],"journal-counterexample")));
 if(recovery && !counterexample && strcmp(argv[2],"fixed") && strcmp(argv[2],"journal-fixed"))return 2;
 bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 if(!pin(0))return 3;
 bpf_object *object=nullptr;int worker=-1,manager=-1,map=-1;
 unsigned key=0,failures=0,observations=0,source_calls=0,publications=0,aborts=0,inverse_refusals=0,denials=0;
 ebpfos_u64 versions[2]={41,42},targets[2][2]={{41,51},{42,52}};
#ifdef RT_LAYOUT_PCPU
 // Two entry roles call the same allocator member, with different free ranges.
 targets[0][1]=targets[0][0];targets[1][1]=targets[1][0];
#endif
 unsigned offsets[3]={},map_size=0;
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
  bpf_map *candidate;bpf_object__for_each_map(candidate,object)if(strstr(bpf_map__name(candidate),".bss")){map=bpf_map__fd(candidate);map_size=bpf_map__value_size(candidate);}
  if(map<0)return 6;
  auto *btf=bpf_object__btf(object);int section=btf__find_by_name_kind(btf,".bss",BTF_KIND_DATASEC);if(section<0)return 6;
  auto *type=btf__type_by_id(btf,section);const char *names[3]={"rt_layout_control_data","rt_layout_old","rt_layout_new"};
  unsigned sizes[3]={sizeof(data),sizeof(old),sizeof(next)},found=0;
  for(unsigned i=0;i<btf_vlen(type);++i){auto &variable=btf_var_secinfos(type)[i];auto *vt=btf__type_by_id(btf,variable.type);auto *name=btf__name_by_offset(btf,vt->name_off);
   for(unsigned n=0;n<3;++n)if(!strcmp(name,names[n])){if(variable.size!=sizes[n] || variable.offset+variable.size>map_size)return 6;offsets[n]=variable.offset;found|=1U<<n;}}
  if(found!=7)return 6;
  std::ofstream exports("/output/export.csv");exports<<"version,member,program_id,btf_id,function_btf_id,function_index,instructions,jit_bytes,jit_functions\n";
  for(unsigned v=0;v<2;++v)for(unsigned m=0;m<2;++m){component_link::LoadedExport source;
#ifdef RT_LAYOUT_PCPU
   auto name="v"+std::to_string(v+1)+"_pcpu_block_update";
#else
   auto name="v"+std::to_string(v+1)+"_minmax_running_"+(m?"max":"min");
#endif
   if(component_link::loadedExport(object,entry,name.c_str(),source))return 6;
   targets[v][m]=source.handle();if(!m)versions[v]=source.handle();
   exports<<v+1<<','<<(m?"max":"min")<<','<<source.program_id<<','<<source.btf_id<<','<<source.function_btf_id<<','<<source.function_index<<','<<source.instructions<<','<<source.jit_bytes<<','<<source.jit_functions<<'\n';}
 }
 std::vector<unsigned char> memory(map_size);
 auto read=[&](){
  if(compiled){if(bpf_map_lookup_elem(map,&key,memory.data()))return false;memcpy(&data,memory.data()+offsets[0],sizeof(data));memcpy(&old,memory.data()+offsets[1],sizeof(old));memcpy(&next,memory.data()+offsets[2],sizeof(next));}
  else {data=native_layout_control_data;old=native_layout_old;next=native_layout_new;}
  return true;
 };
 auto invoke=[&](bool body,unsigned operation,unsigned slot=0,unsigned seed=0,unsigned method=0,ebpfos_u64 token=0){
  rt_layout_request request={};request.operation=operation;request.slot=slot;request.seed=seed;request.method=method;
#ifdef RT_LAYOUT_ARRIVALS
  request.acceptance=token;
#else
  (void)token;
#endif
  if(!compiled)return body?native_layout_worker(&request):native_layout_manager(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(body?worker:manager,&run))return -1000;return (int)run.retval;
 };
 for(unsigned v=0;v<2;++v){std::ifstream file("/contract-v"+std::to_string(v+1)+"-min.bin",std::ios::binary);file.read((char *)&data.providers[v].contract,sizeof(ebpfos_link_contract));if(!file || file.peek()!=std::ifstream::traits_type::eof())return 6;
  data.providers[v].version=versions[v];for(unsigned m=0;m<2;++m)data.providers[v].targets[m]=targets[v][m];}
 data.binding.code_version=versions[0];data.binding.closed=1;
#ifdef RT_LAYOUT_PCPU
 for(auto &block:old.objects){block.nr_bits=128;block.first_free=128;}
#else
 for(unsigned slot=0;slot<3;++slot)for(auto &sample:old.objects[slot].s){sample.t=0xfffffff0U+slot;sample.v=100+slot;}
#endif
 if(compiled){memcpy(memory.data()+offsets[0],&data,sizeof(data));memcpy(memory.data()+offsets[1],&old,sizeof(old));memcpy(memory.data()+offsets[2],&next,sizeof(next));if(bpf_map_update_elem(map,&key,memory.data(),BPF_ANY))return 7;}
 else {native_layout_control_data=data;native_layout_old=old;native_layout_new=next;}
 auto version=[&](ebpfos_u64 value){return value==versions[0]?1ULL:value==versions[1]?2ULL:0ULL;};
 auto target=[&](ebpfos_u64 value){if(!value)return 0ULL;for(unsigned v=0;v<2;++v)for(unsigned m=0;m<2;++m)if(value==targets[v][m])return 1ULL+v*2+m;
  for(unsigned v=0;v<2;++v)for(unsigned m=0;m<2;++m)if((value^1)==targets[v][m])return 101ULL+v*2+m;++failures;return 999ULL;};
 std::ofstream transactions("/output/transactions.csv");transactions<<"trial,stage,selected,journal_owner,journal_count,journal_applied,journal_state,prepared_count,unrelated_applied,unrelated_state,cell0_owner,cell1_owner,cell0_target,cell1_target\n";
 std::ofstream states("/output/storage.csv");states<<"trial,stage,result,normalized_storage_hex\n";
#ifdef RT_LAYOUT_ARRIVALS
 std::ofstream arrivals("/output/arrivals.csv");arrivals<<"trial,stage,result,slot,state,operation,acceptance,claimant,seed,method,calls\n";
 unsigned accepted=0,completed=0,stale_entries=0,stale_completions=0,reserved_refusals=0;
#endif
 printf("trial,stage,result,binding,closed,generation,phase,completed,migration_error,slot,incarnation,holders,record_version,first,second,returned,calls,"
#ifdef RT_LAYOUT_PCPU
  "old_scan,old_scan_start,old_contig,old_contig_start,old_left,old_right,old_first,old_bits,new_scan,new_scan_start,new_contig,new_contig_start,new_left,new_right,new_first,new_bits,"
#else
  "old_t0,old_v0,old_t1,old_v1,old_t2,old_v2,new_t0,new_v0,new_t1,new_v1,new_t2,new_v2,"
#endif
  "reserved\n");
 auto observe=[&](unsigned trial,const char *stage,int result,unsigned binding,unsigned closed,bool coherent=true){
  if(!read())return false;
  failures+=version(data.binding.code_version)!=binding || data.binding.closed!=closed;
  if(coherent)for(unsigned m=0;m<2;++m)failures+=data.domain.exports.cells[m].owner!=versions[binding-1] || data.domain.exports.cells[m].target!=targets[binding-1][m];
  for(unsigned slot=0;slot<3;++slot){auto &record=data.slots[slot];
   printf("%u,%s,%d,%u,%llu,%llu,%u,%llu,%d,%u,%llu,%u,%llu,%u,%u,%u,%u",trial,stage,result,binding,data.binding.closed,data.inventory.generation,data.domain.cursor.phase,data.domain.cursor.completed,data.domain.cursor.error,slot,record.incarnation,record.record.holders,version(record.record.code_version),data.first[slot],data.second[slot],data.returned[slot],data.calls[slot]);
#ifdef RT_LAYOUT_PCPU
   auto fields=[](const auto &block){printf(",%d,%d,%d,%d,%d,%d,%d,%d",block.scan_hint,block.scan_hint_start,block.contig_hint,block.contig_hint_start,block.left_free,block.right_free,block.first_free,block.nr_bits);};
   fields(old.objects[slot]);fields(next.objects[slot]);
#else
   for(auto &sample:old.objects[slot].s)printf(",%u,%u",sample.t,sample.v);for(auto &sample:next.objects[slot].s)printf(",%u,%u",sample.t,sample.v);
#endif
   printf(",%llu\n",next.objects[slot].reserved);}
#ifdef RT_LAYOUT_ARRIVALS
  for(unsigned slot=0;slot<3;++slot){auto &record=data.arrivals[slot];
   arrivals<<trial<<','<<stage<<','<<result<<','<<slot<<','<<record.state<<','<<record.operation<<','<<record.acceptance<<','<<record.claimant<<','<<record.arguments.first<<','<<record.arguments.second<<','<<data.calls[slot]<<'\n';}
#endif
  auto normalized=data;normalized.binding.code_version=version(normalized.binding.code_version);normalized.scan.retiring_version=version(normalized.scan.retiring_version);normalized.selection.selected=version(normalized.selection.selected);normalized.domain.cursor.retiring_version=version(normalized.domain.cursor.retiring_version);normalized.domain.cursor.selected_version=version(normalized.domain.cursor.selected_version);normalized.preparation.selection.selected=version(normalized.preparation.selection.selected);
  for(auto &record:normalized.slots)record.record.code_version=version(record.record.code_version);
  for(auto &provider:normalized.providers){provider.version=version(provider.version);for(auto &entry:provider.targets)entry=target(entry);}
  for(auto &cell:normalized.domain.exports.cells){cell.owner=version(cell.owner);cell.target=target(cell.target);}
  for(auto *journal_pointer:{&normalized.ledgers[0],&normalized.ledgers[1],&normalized.unrelated,&normalized.domain.journal,&normalized.preparation.journal}){auto &journal=*journal_pointer;journal.owner=version(journal.owner);for(auto &record:journal.records){record.before.owner=version(record.before.owner);record.after.owner=version(record.after.owner);record.before.target=target(record.before.target);record.after.target=target(record.after.target);}}
  transactions<<trial<<','<<stage<<','<<version(data.domain.cursor.selected_version)<<','<<version(data.domain.journal.owner)<<','<<data.domain.journal.recorded<<','<<data.domain.journal.applied<<','<<data.domain.journal.state<<','<<data.preparation.journal.recorded<<','<<data.unrelated.applied<<','<<data.unrelated.state<<','<<version(data.domain.exports.cells[0].owner)<<','<<version(data.domain.exports.cells[1].owner)<<','<<target(data.domain.exports.cells[0].target)<<','<<target(data.domain.exports.cells[1].target)<<'\n';
  states<<trial<<','<<stage<<','<<result<<',';
  auto hex=[&](const void *value,unsigned size){auto *bytes=(const unsigned char *)value;const char *digits="0123456789abcdef";for(unsigned i=0;i<size;++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&normalized,sizeof(normalized));hex(&old,sizeof(old));hex(&next,sizeof(next));states<<'\n';++observations;
  if(failures)fprintf(stderr,"trial %u stage %s: failures %u\n",trial,stage,failures);
  return true;
 };
 for(unsigned op:{6U,1U,7U})failures+=invoke(false,op)!=0;
 if(!observe(8,"initial_old_exports",0,1,0))return 7;
 if(reactivation){
  unsigned removals=0,blocked=0,stale=0,rolled_back=0,unavailable=0,trials=counterexample?1:8;
  std::ofstream details("/output/reactivation.csv");details<<"trial,stage,retiring,scan_generation,scan_finished,scan_remaining,scan_blockers,scan_error,binding_identity,cell0_identity,cell1_identity,journal_state\n";
  std::ofstream times("/output/timings.csv");times<<"trial,activation_ns\n";
  for(unsigned trial=0;trial<trials;++trial){
   auto report=[&](const char *stage,int result,unsigned binding,unsigned closed){
    if(!observe(trial,stage,result,binding,closed,binding!=0))return false;
    details<<trial<<','<<stage<<','<<version(data.scan.retiring_version)<<','<<data.scan.inventory_generation<<','<<data.scan.finished<<','<<data.scan.remaining<<','<<data.scan.blockers<<','<<data.scan.error<<','<<identity(data.binding)<<','<<identity(data.domain.exports.cells[0])<<','<<identity(data.domain.exports.cells[1])<<','<<data.ledgers[0].state<<'\n';return true;
   };
   int results[2]={-999,-999};std::thread actors[2];
   for(unsigned slot=0;slot<2;++slot)actors[slot]=std::thread([&,slot]{if(!pin(slot+1)){results[slot]=-998;return;}results[slot]=invoke(true,0,slot,trial*17+slot,slot);});
   auto started=std::chrono::steady_clock::now();
   for(;;){unsigned waiting;if(compiled){if(!read())return 7;waiting=data.waiting;}else waiting=__sync_val_compare_and_swap(&native_layout_control_data.waiting,0,0);
    if(waiting==3)break;if(std::chrono::steady_clock::now()-started>std::chrono::seconds(10)){invoke(false,0,0);invoke(false,0,1);for(auto &a:actors)a.join();return 8;}std::this_thread::yield();}
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=-16;
   if(!report("held_calls_precede_removal",-16,1,1))return 7;
   for(unsigned slot=0;slot<2;++slot){failures+=invoke(false,0,slot)!=0;actors[slot].join();failures+=results[slot]!=0;source_calls+=2;}
   failures+=invoke(false,1)!=0;if(!read())return 7;auto previous=identity(data.binding);
   int result=invoke(false,9,0);failures+=result!=0;removals+=result==0;
   if(!report("entries_removed_owned_source_data_retained",result,0,1))return 7;
   auto a=old;auto z=next;
   auto deny=[&](){if(!read())return false;auto before=data;
    for(unsigned n=0;n<8;++n){int error=invoke(true,11,2,trial);failures+=error!=-11;denials+=error==-11;}
    if(!read())return false;failures+=memcmp(&before,&data,sizeof(data)) || memcmp(&a,&old,sizeof(old)) || memcmp(&z,&next,sizeof(next));return true;};
   if(!deny())return 7;failures+=invoke(false,6,0)!=0;
   if(counterexample){
    result=invoke(false,1);failures+=result!=-22;
    if(!report("ordinary_drain_cannot_scan_absent_binding",result,0,1))return 7;
    result=invoke(false,7,0);failures+=result!=-22;unavailable+=result==-22;
    if(!report("prepared_entries_cannot_reactivate_after_removal",result,0,1))return 7;
    failures+=memcmp(&a,&old,sizeof(old)) || memcmp(&z,&next,sizeof(next));
   }else{
    // Explicit retained-record controls exercise absent-domain inspection;
    // they do not claim an undiscovered task or execute source code.
    failures+=invoke(false,36)!=0;result=invoke(false,1);failures+=result!=-16;
    result=invoke(false,7,0);failures+=result!=-16;blocked+=result==-16;
    if(!report("absent_domain_blocks_different_version_pending_record",result,0,1))return 7;
    failures+=data.scan.blockers!=1;failures+=invoke(false,38)!=0;failures+=invoke(false,1)!=0;
    failures+=invoke(false,36)!=0;failures+=invoke(false,38)!=0;result=invoke(false,7,0);
    failures+=result!=-116;stale+=result==-116;
    if(!report("changed_zero_scan_cannot_reactivate",result,0,1))return 7;
    failures+=invoke(false,6,0,2)!=0;failures+=invoke(false,1)!=0;result=invoke(false,7,0);
    failures+=result!=-116;rolled_back+=result==-116;
    if(!report("partial_reactivation_reversed_to_absent_entries",result,0,1) || !deny())return 7;
    failures+=data.ledgers[0].state!=EBPFOS_EFFECT_ROLLED_BACK || data.ledgers[0].applied;
    for(unsigned i=0;i<2;++i)failures+=data.domain.exports.cells[i].owner || data.domain.exports.cells[i].target || identity(data.domain.exports.cells[i]);
    failures+=invoke(false,6,0)!=0;failures+=invoke(false,1)!=0;
    auto start=std::chrono::steady_clock::now();result=invoke(false,7,0);
    auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
    failures+=result!=0;publications+=result==0;
    if(!report("typed_entries_reactivated_with_fresh_identity",result,1,0))return 7;
    failures+=identity(data.binding)<=previous || memcmp(&a,&old,sizeof(old)) || memcmp(&z,&next,sizeof(next));
    for(unsigned slot=0;slot<3;++slot){failures+=invoke(true,11,slot,trial*17+slot+9,slot==1)!=0;source_calls+=2;}
    if(!report("current_min_and_max_use_retained_state_after_reactivation",0,1,0))return 7;
    failures+=invoke(false,25)!=0;times<<trial<<','<<elapsed<<'\n';
   }
  }
  std::ofstream("/output/verdict.csv")<<"trials,removals,reactivations,blocked_holders,stale_zero_refusals,partial_rollbacks,unavailable_reactivations,observations,source_calls,denials,failures\n"<<trials<<','<<removals<<','<<publications<<','<<blocked<<','<<stale<<','<<rolled_back<<','<<unavailable<<','<<observations<<','<<source_calls<<','<<denials<<','<<failures<<'\n';
  if(object)bpf_object__close(object);return failures?10:0;
 }
 if(registrations){
  unsigned removed=0,lost=0,current_removed=0,trials=counterexample?1:8;
  std::ofstream registrations_file("/output/registrations.csv");registrations_file<<"trial,stage,old_identity,current_identity,binding_identity,cell0_identity,cell1_identity,old_state,current_state,cell0_owner,cell1_owner\n";
  std::ofstream times("/output/timings.csv");times<<"trial,delayed_removal_ns\n";
  for(unsigned trial=0;trial<trials;++trial){
   auto report=[&](const char *stage,int result,unsigned binding,unsigned closed,bool coherent=true){
    if(!observe(trial,stage,result,binding,closed,coherent))return false;
    registrations_file<<trial<<','<<stage<<','<<identity(data.unrelated)<<','<<identity(data.ledgers[0])<<','<<identity(data.binding)<<','<<identity(data.domain.exports.cells[0])<<','<<identity(data.domain.exports.cells[1])<<','<<data.unrelated.state<<','<<data.ledgers[0].state<<','<<version(data.domain.exports.cells[0].owner)<<','<<version(data.domain.exports.cells[1].owner)<<'\n';return true;
   };
   int results[2]={-999,-999};std::thread actors[2];
   for(unsigned slot=0;slot<2;++slot)actors[slot]=std::thread([&,slot]{if(!pin(slot+1)){results[slot]=-998;return;}results[slot]=invoke(true,0,slot,trial*17+slot,slot);});
   auto started=std::chrono::steady_clock::now();
   for(;;){unsigned waiting;if(compiled){if(!read())return 7;waiting=data.waiting;}else waiting=__sync_val_compare_and_swap(&native_layout_control_data.waiting,0,0);
    if(waiting==3)break;if(std::chrono::steady_clock::now()-started>std::chrono::seconds(10)){invoke(false,0,0);invoke(false,0,1);for(auto &a:actors)a.join();return 8;}std::this_thread::yield();}
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=-16;
   if(!report("held_calls_precede_registration_reuse",-16,1,1))return 7;
   for(unsigned slot=0;slot<2;++slot){failures+=invoke(false,0,slot)!=0;actors[slot].join();failures+=results[slot]!=0;source_calls+=2;}
   failures+=invoke(false,1)!=0;failures+=invoke(false,34,0)!=0;
   if(!report("old_committed_registration_saved_after_drain",0,1,1))return 7;
   failures+=invoke(false,6,1)!=0;int result=invoke(false,26,1);failures+=result!=0;publications+=result==0;
   if(!report("replacement_version_published",result,2,0))return 7;
   for(unsigned slot=0;slot<3;++slot){failures+=invoke(true,11,slot,trial*17+slot+3,slot==1)!=0;source_calls+=2;}
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,9,0)!=0;
   failures+=invoke(false,6,0)!=0;failures+=invoke(false,1)!=0;result=invoke(false,26,0);failures+=result!=0;publications+=result==0;
   for(unsigned slot=0;slot<3;++slot)failures+=!retained_equal(old.objects[slot],next.objects[slot]);
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;
   if(!report("same_compiled_version_published_with_fresh_registrations",0,1,1))return 7;
   auto a=old;auto z=next;auto exports=data.domain.exports;auto binding=data.binding;
   auto start=std::chrono::steady_clock::now();result=invoke(false,35);
   auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
   failures+=result!=0;removed+=result==0;
   if(!report("delayed_old_registration_removed",result,counterexample?0:1,1,!counterexample))return 7;
   failures+=memcmp(&a,&old,sizeof(old)) || memcmp(&z,&next,sizeof(next));
   failures+=data.unrelated.state!=EBPFOS_EFFECT_REMOVED;
   if(counterexample){
    for(unsigned i=0;i<2;++i){lost+=!data.domain.exports.cells[i].owner && !data.domain.exports.cells[i].target;}
    failures+=lost!=2 || data.binding.code_version!=0;failures+=invoke(false,4,0)!=-116;
    failures+=invoke(true,11,2,trial)!=-11;++denials;
    if(!report("new_entries_lost_old_version_cannot_reopen",-116,0,1,false))return 7;
   }else{
    failures+=memcmp(&exports,&data.domain.exports,sizeof(exports)) || memcmp(&binding,&data.binding,sizeof(binding));
    failures+=!identity(data.unrelated) || identity(data.unrelated)>=identity(data.ledgers[0]);
    failures+=invoke(false,4,0)!=0;
    for(unsigned slot=0;slot<3;++slot){failures+=invoke(true,11,slot,trial*17+slot+9,slot==1)!=0;source_calls+=2;}
    if(!report("fresh_min_and_max_still_execute",0,1,0))return 7;
    failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,9,1)!=0;
    if(trial+1==trials){
     failures+=invoke(false,1)!=0;result=invoke(false,9,0);failures+=result!=0;current_removed+=result==0;
     if(!report("current_registration_removed_and_admission_stays_closed",result,0,1,false))return 7;
     for(unsigned i=0;i<2;++i)failures+=data.domain.exports.cells[i].owner || data.domain.exports.cells[i].target || identity(data.domain.exports.cells[i]);
     failures+=identity(data.binding)!=0;failures+=invoke(false,4,0)!=-116;failures+=invoke(true,11,2,trial)!=-11;++denials;
    }else failures+=invoke(false,4,0)!=0;
    failures+=invoke(false,25)!=0;
   }
   times<<trial<<','<<elapsed<<'\n';
  }
  std::ofstream("/output/verdict.csv")<<"trials,publications,delayed_removals,lost_registrations,current_removals,observations,source_calls,denials,failures\n"<<trials<<','<<publications<<','<<removed<<','<<lost<<','<<current_removed<<','<<observations<<','<<source_calls<<','<<denials<<','<<failures<<'\n';
  if(object)bpf_object__close(object);return failures?10:0;
 }
 if(tokens){
  unsigned stale_cancellations=0,stale_publications=0,refusals=0,cancellations=0;
  std::ofstream commands("/output/tokens.csv");commands<<"trial,operation,saved,current_before,current_after,result,mutated\n";
  std::ofstream times("/output/timings.csv");times<<"trial,stale_abort_ns,stale_publish_ns,publication_ns\n";
  for(unsigned trial=0;trial<8;++trial){
   unsigned previous=trial%2,candidate=1-previous;
   auto report=[&](const char *stage,int result,unsigned active,unsigned closed){return observe(trial,stage,result,active+1,closed);};
   for(unsigned slot=0;slot<3;++slot){failures+=invoke(true,11,slot,trial*17+slot,slot==1)!=0;source_calls+=2;}
   if(!report("current_source_progress_before_reuse",0,previous,0))return 7;
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,6,candidate)!=0;
   failures+=invoke(false,20)!=0;failures+=invoke(false,30)!=0;
   int result=invoke(false,23,candidate);failures+=result!=-125;cancellations+=result==-125;
   if(!report("original_command_cancelled_before_domain_reuse",result,previous,1))return 7;
   failures+=invoke(false,1)!=0;failures+=invoke(false,6,candidate)!=0;failures+=invoke(false,20)!=0;
   failures+=invoke(false,21,0)!=0;
   if(!report("same_candidate_fresh_transaction_copied_one",0,previous,1))return 7;
   failures+=data.stale_token==data.domain.cursor.token || !(data.inventory.generation&1);
   auto current=data;auto a=old;auto z=next;
   for(unsigned n=0;n<8;++n){int error=invoke(true,11,2,trial);failures+=error!=-11;denials+=error==-11;}
   if(!read())return 7;failures+=memcmp(&current,&data,sizeof(data))||memcmp(&a,&old,sizeof(old))||memcmp(&z,&next,sizeof(next));
   long long operation_ns=0;
   auto attempt=[&](unsigned operation,int expected){
    if(!read())return -1001;auto before=data;auto x=old;auto y=next;
    auto call_start=std::chrono::steady_clock::now();int error=invoke(false,operation,1);
    operation_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-call_start).count();
    if(!read())return -1001;
    bool changed=memcmp(&before,&data,sizeof(data)) || memcmp(&x,&old,sizeof(old)) || memcmp(&y,&next,sizeof(next));
    commands<<trial<<','<<operation<<','<<before.stale_token<<','<<before.domain.cursor.token<<','<<data.domain.cursor.token<<','<<error<<','<<changed<<'\n';
    failures+=error!=expected;if(expected==-116){failures+=changed;refusals+=error==-116;}
    return error;
   };
   result=attempt(31,counterexample?-125:-116);auto cancel_ns=operation_ns;
   stale_cancellations+=result==-125;
   if(!report("delayed_cancel_after_reuse",result,previous,1))return 7;
   if(counterexample){
    failures+=data.domain.cursor.phase!=EBPFOS_MIGRATION_ABORTED || (data.inventory.generation&1);
    failures+=invoke(false,1)!=0;failures+=invoke(false,6,candidate)!=0;failures+=invoke(false,20)!=0;failures+=invoke(false,21,0)!=0;
   }
   for(unsigned slot=1;slot<3;++slot)failures+=invoke(false,21,slot)!=0;
   if(!report("fresh_transaction_copies_complete_before_publication",0,previous,1))return 7;
   result=attempt(33,-116);if(!report("delayed_advance_refused",result,previous,1))return 7;
   result=attempt(32,counterexample?0:-116);auto stale_pub_ns=operation_ns;
   stale_publications+=result==0;
   if(!report("delayed_publication_after_reuse",result,counterexample?candidate:previous,counterexample?0:1))return 7;
   auto start=std::chrono::steady_clock::now();
   if(!counterexample){result=invoke(false,22,candidate);failures+=result!=0;}
   auto pub_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
   publications+=result==0;if(!report("current_owner_publication_complete",result,candidate,0))return 7;
   for(unsigned slot=0;slot<3;++slot){failures+=!retained_equal(old.objects[slot],next.objects[slot]) || next.objects[slot].reserved;
    failures+=invoke(true,11,slot,trial*17+slot+9,slot==1)!=0;source_calls+=2;}
   if(!report("source_calls_after_owner_publication",0,candidate,0))return 7;
   failures+=invoke(false,3)!=0;failures+=invoke(false,1)!=0;failures+=invoke(false,9,previous)!=0;
   failures+=invoke(false,4,candidate)!=0;failures+=invoke(false,25)!=0;
   times<<trial<<','<<cancel_ns<<','<<stale_pub_ns<<','<<pub_ns<<'\n';
  }
  std::ofstream("/output/verdict.csv")<<"trials,cancellations,stale_cancellations,stale_publications,stale_refusals,publications,observations,source_calls,denials,failures\n8,"<<cancellations<<','<<stale_cancellations<<','<<stale_publications<<','<<refusals<<','<<publications<<','<<observations<<','<<source_calls<<','<<denials<<','<<failures<<'\n';
  if(object)bpf_object__close(object);return failures?10:0;
 }
 if(recovery){
  unsigned cancellations=0,refusals=0,validation_aborts=0,unsafe=0;
  std::ofstream times("/output/timings.csv");times<<"trial,cancellation_ns,publication_ns\n";
  unsigned trials=counterexample?1:8;
  for(unsigned trial=0;trial<trials;++trial){
   unsigned previous=trial%2,candidate=1-previous;
   auto report=[&](const char *stage,int result,unsigned active,unsigned closed,bool coherent=true){return observe(trial,stage,result,active+1,closed,coherent);};
   auto scan=[&](){return invoke(false,1);};
   failures+=invoke(false,6,candidate)!=0;
   int actor_results[2]={-999,-999};std::thread actors[2];
   for(unsigned slot=0;slot<2;++slot)actors[slot]=std::thread([&,slot]{if(!pin(slot+1)){actor_results[slot]=-998;return;}actor_results[slot]=invoke(true,0,slot,trial*17+slot,slot);});
   auto started=std::chrono::steady_clock::now();
   for(;;){unsigned waiting;if(compiled){if(!read())return 7;waiting=data.waiting;}else waiting=__sync_val_compare_and_swap(&native_layout_control_data.waiting,0,0);
    if(waiting==3){if(!read())return 7;break;}
    if(std::chrono::steady_clock::now()-started>std::chrono::seconds(10)){invoke(false,0,0);invoke(false,0,1);for(auto &actor:actors)actor.join();return 8;}
    std::this_thread::yield();}
   failures+=invoke(false,3)!=0;failures+=scan()!=-16;failures+=invoke(false,20)!=-16;
   if(!report("held_source_calls_block_cancellation_transaction",-16,previous,1))return 7;
   for(unsigned slot=0;slot<2;++slot){failures+=invoke(false,0,slot)!=0;actors[slot].join();failures+=actor_results[slot]!=0;source_calls+=2;}
   failures+=scan()!=0;if(!report("post_drain_current_objects",0,previous,1))return 7;
   auto active_old=old;auto active_new=next;
   failures+=invoke(false,6,candidate,2)!=0;failures+=invoke(false,20)!=0;
   for(unsigned slot=0;slot<3;++slot)failures+=invoke(false,21,slot)!=0;
   int result=invoke(false,27,candidate);failures+=result!=-116;
   if(!report("first_export_changed_second_refused",result,previous,1,false))return 7;
   failures+=data.domain.journal.applied!=1 || data.domain.exports.cells[0].owner!=versions[candidate] ||
    data.domain.exports.cells[0].target!=targets[candidate][0] || data.domain.exports.cells[1].owner!=versions[previous];
   if(counterexample){
    result=invoke(false,unrelated?29:23,candidate);failures+=result!=-125;++cancellations;
    if(!report("unsafe_abort_releases_writer_with_changed_export",result,previous,1,false))return 7;
    failures+=data.domain.cursor.phase!=EBPFOS_MIGRATION_ABORTED || (data.inventory.generation&1) || data.domain.journal.applied!=1;
    result=invoke(false,4,previous);failures+=result!=0;unsafe+=result==0;
    failures+=invoke(true,11,0,trial)!=-116;failures+=invoke(true,11,1,trial,1)!=0;source_calls+=2;
    if(!report("unsafe_old_graph_reopened_min_refuses_max_executes",result,previous,0,false))return 7;
    break;
   }
   auto deny=[&](){auto current=data;auto a=old;auto z=next;
    for(unsigned n=0;n<8;++n){int error=invoke(true,11,2,trial);failures+=error!=-11;denials+=error==-11;}
    if(!read())return false;failures+=memcmp(&current,&data,sizeof(data))||memcmp(&a,&old,sizeof(old))||memcmp(&z,&next,sizeof(next));return true;};
   if(unrelated){
    result=invoke(false,29,candidate);failures+=result!=-125;cancellations+=result==-125;
    if(!report("unrelated_preparation_cannot_redirect_cancellation",result,previous,1) || !deny())return 7;
    failures+=data.domain.journal.applied || data.domain.journal.state!=EBPFOS_EFFECT_ROLLED_BACK ||
     data.unrelated.applied || data.unrelated.state!=EBPFOS_EFFECT_PREPARED || (data.inventory.generation&1);
    failures+=previous?memcmp(&active_new,&next,sizeof(next)):memcmp(&active_old,&old,sizeof(old));
    failures+=scan()!=0;failures+=invoke(false,6,candidate,2)!=0;failures+=invoke(false,20)!=0;
    for(unsigned slot=0;slot<3;++slot)failures+=invoke(false,21,slot)!=0;
    result=invoke(false,27,candidate);failures+=result!=-116;
    if(!report("second_partial_export_attempt_owns_fresh_journal",result,previous,1,false))return 7;
   }
   // A deliberately damaged inverse must keep both the writer and admission
   // closed. Repair only that injected journal word before retrying cancellation.
   failures+=invoke(false,28,candidate)!=0;result=invoke(false,23,candidate);failures+=result!=-116;refusals+=result==-116;
   if(!report("unrepresentable_inverse_keeps_writer_reserved",result,previous,1,false) || !deny())return 7;
   failures+=!(data.inventory.generation&1) || data.domain.cursor.phase!=EBPFOS_MIGRATION_COPYING || data.domain.journal.applied!=1;
   failures+=invoke(false,4,previous)!=-11;failures+=invoke(false,22,candidate)!=-116;
   if(!report("reopen_and_publish_refuse_while_inverse_unavailable",-116,previous,1,false))return 7;
   failures+=invoke(false,28,candidate)!=0;
   auto start=std::chrono::steady_clock::now();result=invoke(false,23,candidate);
   auto cancel_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
   failures+=result!=-125;cancellations+=result==-125;
   if(!report("cancellation_reverses_export_before_writer_release",result,previous,1) || !deny())return 7;
   failures+=data.inventory.generation&1 || data.domain.cursor.phase!=EBPFOS_MIGRATION_ABORTED || data.ledgers[candidate].applied ||
    data.ledgers[candidate].state!=EBPFOS_EFFECT_ROLLED_BACK;
   failures+=previous?memcmp(&active_new,&next,sizeof(next)):memcmp(&active_old,&old,sizeof(old));
   failures+=invoke(false,23,candidate)!=-116;
   failures+=invoke(false,4,previous)!=0;
   for(unsigned slot=0;slot<2;++slot){failures+=invoke(true,11,slot,trial*17+slot+3,slot)!=0;source_calls+=2;}
   if(!report("old_min_and_max_execute_after_recovery",0,previous,0))return 7;
   failures+=invoke(false,3)!=0;failures+=scan()!=0;failures+=invoke(false,6,candidate)!=0;
   // All copies succeed, but the command names the predecessor. The
   // compiled driver cancels its retained candidate journal.
   result=invoke(false,26,previous);failures+=result!=-116;validation_aborts+=result==-116;
   if(!report("publication_validation_failure_cancels_candidate",result,previous,1) || !deny())return 7;
   failures+=data.domain.cursor.phase!=EBPFOS_MIGRATION_ABORTED || (data.inventory.generation&1) || data.domain.cursor.completed!=3;
   failures+=invoke(false,6,candidate)!=0;failures+=scan()!=0;
   start=std::chrono::steady_clock::now();result=invoke(false,26,candidate);
   auto pub_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
   failures+=result!=0;publications+=result==0;
   if(!report("fresh_layout_publication_after_cancelled_attempt",result,candidate,0))return 7;
   for(unsigned slot=0;slot<3;++slot){failures+=!retained_equal(old.objects[slot],next.objects[slot]) || next.objects[slot].reserved;
    failures+=invoke(true,11,slot,trial*17+slot+9,slot==1)!=0;source_calls+=2;}
   if(!report("new_graph_calls_after_recovery",0,candidate,0))return 7;
   failures+=invoke(false,3)!=0;failures+=scan()!=0;failures+=invoke(false,9,previous)!=0;failures+=invoke(false,4,candidate)!=0;
   failures+=invoke(false,25)!=0;
   times<<trial<<','<<cancel_ns<<','<<pub_ns<<'\n';
  }
  std::ofstream("/output/verdict.csv")<<"trials,cancellations,inverse_refusals,publication_validation_aborts,publications,observations,source_calls,denials,unsafe_reopens,failures\n"<<trials<<','<<cancellations<<','<<refusals<<','<<validation_aborts<<','<<publications<<','<<observations<<','<<source_calls<<','<<denials<<','<<unsafe<<','<<failures<<'\n';
  if(object)bpf_object__close(object);return failures?10:0;
 }
 std::ofstream timings("/output/timings.csv");timings<<"trial,close_ns,release_join_ns,publication_ns,request_to_publication_ns\n";
#ifdef RT_LAYOUT_PCPU
 std::ofstream ordinary_times("/output/ordinary-times.csv");ordinary_times<<"iteration,version,entry_ns\n";
#endif
 for(unsigned trial=0;trial<8;++trial){
  unsigned previous=trial%2,candidate=1-previous;
  if(!read())return 7;
  unsigned before[3];for(unsigned slot=0;slot<3;++slot)before[slot]=data.calls[slot];
  auto scan=[&](){return invoke(false,1);};
  auto report=[&](const char *stage,int result,unsigned active,unsigned closed){return observe(trial,stage,result,active+1,closed);};
#ifdef RT_LAYOUT_ARRIVALS
  ebpfos_u64 tokens[3]={};
  unsigned seeds[3]={};ebpfos_u64 operations[3]={};
  auto accept=[&](unsigned slot,unsigned seed,ebpfos_u64 operation){int error=invoke(false,40,slot,seed,slot==1,operation);
   failures+=error!=0;if(!read())return false;
   tokens[slot]=data.arrivals[slot].acceptance;failures+=!tokens[slot] || data.arrivals[slot].state!=EBPFOS_ARRIVAL_WAITING;
   seeds[slot]=seed;operations[slot]=operation;++accepted;return true;};
  auto retained_waiting=[&](unsigned count){if(!read())return false;
   for(unsigned slot=0;slot<count;++slot)failures+=data.arrivals[slot].acceptance!=tokens[slot] ||
     data.arrivals[slot].state!=EBPFOS_ARRIVAL_WAITING || data.arrivals[slot].claimant ||
     data.arrivals[slot].arguments.first!=seeds[slot] || data.arrivals[slot].arguments.second!=(slot==1) ||
     data.arrivals[slot].operation!=operations[slot];
   return true;};
#endif
  failures+=invoke(false,6,candidate)!=0;failures+=scan()!=0;
  int result=invoke(false,20);failures+=result!=-16;if(!report("open_migration_refused",result,previous,0))return 7;
  int actor_results[2]={-999,-999};std::thread actors[2];
  for(unsigned slot=0;slot<2;++slot)actors[slot]=std::thread([&,slot]{if(!pin(slot+1)){actor_results[slot]=-998;return;}actor_results[slot]=invoke(true,0,slot,trial*17+slot,slot);});
  auto wait_start=std::chrono::steady_clock::now();
  for(;;){
   unsigned waiting;if(compiled){if(!read())return 7;waiting=data.waiting;}else waiting=__sync_val_compare_and_swap(&native_layout_control_data.waiting,0,0);
   // Copy source/control objects only once both actors reached their held
   // point. Native polling otherwise reads just the independent atomic flag.
   if(waiting==3){if(!read())return 7;if(data.calls[0]==before[0]+1 && data.calls[1]==before[1]+1)break;}
   if(std::chrono::steady_clock::now()-wait_start>std::chrono::seconds(10)){invoke(false,0,0);invoke(false,0,1);for(auto &actor:actors)actor.join();return 8;}
   std::this_thread::yield();
  }
#ifdef RT_LAYOUT_ARRIVALS
  for(unsigned slot=0;slot<2;++slot)if(!accept(slot,trial*17+slot+9,1001+trial*3+slot))return 7;
  if(!report("accepted_while_old_users_execute",0,previous,0))return 7;
#endif
  auto start=std::chrono::steady_clock::now();failures+=invoke(false,3)!=0;
  auto close_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
  failures+=scan()!=-16;result=invoke(false,20);failures+=result!=-16;
  if(!report("old_layout_users_block_migration",result,previous,1))return 7;
  auto deny=[&](){auto current=data;auto a=old;auto z=next;for(unsigned n=0;n<8;++n){int error=invoke(true,11,2,trial);failures+=error!=-11;denials+=error==-11;}if(!read())return false;
   failures+=memcmp(&current,&data,sizeof(data))||memcmp(&a,&old,sizeof(old))||memcmp(&z,&next,sizeof(next));return true;};
  if(!deny())return 7;
#ifdef RT_LAYOUT_ARRIVALS
  for(unsigned slot=0;slot<2;++slot)failures+=invoke(true,11,slot,999,0,tokens[slot])!=-11;
  if(!retained_waiting(2) || !report("closed_entries_retain_accepted_inputs",-11,previous,1))return 7;
#endif
  auto release=std::chrono::steady_clock::now();
  for(unsigned slot=0;slot<2;++slot){failures+=invoke(false,0,slot)!=0;actors[slot].join();failures+=actor_results[slot]!=0;failures+=scan()!=(slot?0:-16);if(!read())return 7;
   failures+=data.calls[slot]!=before[slot]+2 || data.first[slot]!=previous+1 || data.second[slot]!=previous+1;source_calls+=2;}
  auto join_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-release).count();
  if(!report("all_old_layout_users_returned",0,previous,1))return 7;
  auto active_old=old;auto active_new=next;
  failures+=invoke(false,20)!=0;result=invoke(false,22,candidate);failures+=result!=-11;
  if(!report("incomplete_migration_cannot_publish",result,previous,1) || !deny())return 7;
  failures+=invoke(false,24,0)!=-116;failures+=invoke(false,21,0)!=0;
  if(!report("first_inactive_object_copied",0,previous,1))return 7;
#ifdef RT_LAYOUT_ARRIVALS
  auto before_accept=data.arrivals[2];result=invoke(false,40,2,trial*17+11,0,1003+trial*3);
  failures+=result!=-11;reserved_refusals+=result==-11;
  if(!read())return 7;failures+=memcmp(&before_accept,&data.arrivals[2],sizeof(before_accept));
  if(!retained_waiting(2) || !report("reserved_migration_defers_unaccepted_input",result,previous,1))return 7;
#endif
  result=invoke(false,21,1,1);failures+=result!=-22;aborts+=result==-22;
  if(!report("second_object_copy_refused_and_aborted",result,previous,1) || !deny())return 7;
  failures+=previous?memcmp(&active_new,&next,sizeof(next)):memcmp(&active_old,&old,sizeof(old));
#ifdef RT_LAYOUT_ARRIVALS
  if(!retained_waiting(2) || !accept(2,trial*17+11,1003+trial*3) ||
     !report("closed_post_abort_acceptance_retained",0,previous,1))return 7;
#endif
  failures+=invoke(false,4,previous)!=0;failures+=invoke(true,11,2,trial*17+2)!=0;source_calls+=2;
  if(!report("old_entry_retains_completed_work_after_abort",0,previous,0))return 7;
  if(previous==1){
   failures+=invoke(true,12,1,7,1)!=0;source_calls+=2;failures+=invoke(false,3)!=0;failures+=scan()!=0;
   failures+=invoke(false,6,candidate)!=0;failures+=invoke(false,20)!=0;failures+=invoke(false,21,0)!=0;
   if(!read())return 7;active_new=next;
   result=invoke(false,21,1);failures+=result!=-34;inverse_refusals+=result==-34;
   if(!report("nondefault_new_field_refuses_inverse",result,previous,1))return 7;
   failures+=memcmp(&active_new,&next,sizeof(next));
   failures+=invoke(false,4,previous)!=0;failures+=invoke(true,12,1,0,1)!=0;source_calls+=2;
   if(!report("current_new_field_and_samples_restored_to_inverse_domain",0,previous,0))return 7;
  }
  failures+=invoke(false,3)!=0;failures+=scan()!=0;failures+=invoke(false,6,candidate,2)!=0;
  if(!read())return 7;active_old=old;active_new=next;
  result=invoke(false,26,candidate);failures+=result!=-116;aborts+=result==-116;
  if(!report("partial_export_publication_reversed_after_all_copies",result,previous,1) || !deny())return 7;
#ifdef RT_LAYOUT_ARRIVALS
  if(!retained_waiting(3))return 7;
#endif
  failures+=previous?memcmp(&active_new,&next,sizeof(next)):memcmp(&active_old,&old,sizeof(old));
  failures+=data.ledgers[candidate].records[0].state!=EBPFOS_EFFECT_REVERSED || data.ledgers[candidate].applied;
  failures+=invoke(false,6,candidate)!=0;failures+=scan()!=0;
  auto publish_start=std::chrono::steady_clock::now();result=invoke(false,26,candidate);
  auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-publish_start).count();
  auto switch_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
  failures+=result!=0;publications+=result==0;if(!report("new_code_and_layout_epoch_published",result,candidate,0))return 7;
  // Independent retained-field check before any new ordinary user runs.
  for(unsigned slot=0;slot<3;++slot){failures+=!retained_equal(old.objects[slot],next.objects[slot]);failures+=next.objects[slot].reserved!=0;}

  for(unsigned slot=0;slot<3;++slot){
#ifdef RT_LAYOUT_ARRIVALS
   failures+=invoke(true,11,slot,999,0,tokens[slot])!=0;++completed;
#else
   failures+=invoke(true,11,slot,trial*17+slot+9,slot==1)!=0;
#endif
   source_calls+=2;
   if(!read())return 7;failures+=data.first[slot]!=candidate+1 || data.second[slot]!=candidate+1;}
  for(unsigned slot=0;slot<3;++slot)failures+=data.calls[slot]!=before[slot]+4+((previous==1 && slot==1)?4:0);
  if(!report("all_three_objects_called_in_new_layout",0,candidate,0))return 7;
  failures+=invoke(false,3)!=0;failures+=scan()!=0;failures+=invoke(false,9,previous)!=0;
  failures+=invoke(false,4,candidate)!=0;if(!report("superseded_registration_removed_current_graph_kept",0,candidate,0))return 7;
  // Reset only delay flags, through the compiled fixture manager; never copy
  // source objects or a previous inventory back into the live map.
  failures+=invoke(false,25)!=0;
  timings<<trial<<','<<close_ns<<','<<join_ns<<','<<publish_ns<<','<<switch_ns<<'\n';
#ifdef RT_LAYOUT_PCPU
  // BusyBox is a concurrent producer through a FIFO; arguments refer only to
  // the private owned records. Actual kernel allocations remain separate.
  for(unsigned request=0;request<16;++request){unsigned iteration,seed;
   if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+request+1)return 12;
   unsigned slot=request%3;
#ifdef RT_LAYOUT_ARRIVALS
   if(!read())return 7;auto previous_record=data.arrivals[slot];
   if(!accept(slot,seed,iteration))return 7;
   auto accepted_record=data.arrivals[slot];auto previous_slot=data.slots[slot];unsigned prior_calls=data.calls[slot];
   int stale=invoke(true,11,slot,999,0,previous_record.acceptance);failures+=stale!=-116;stale_entries+=stale==-116;
   stale=invoke(false,41,slot,0,0,previous_record.claimant);failures+=stale!=-116;stale_completions+=stale==-116;
   if(!read())return 7;
   failures+=memcmp(&accepted_record,&data.arrivals[slot],sizeof(accepted_record)) ||
    memcmp(&previous_slot,&data.slots[slot],sizeof(previous_slot)) || data.calls[slot]!=prior_calls;
   if(!report("delayed_entry_and_completion_refused_after_reuse",stale,candidate,0))return 7;
#endif
   auto called=std::chrono::steady_clock::now();int error=invoke(true,11,slot,seed,slot==1,
#ifdef RT_LAYOUT_ARRIVALS
     tokens[slot]
#else
     0
#endif
    );
   auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-called).count();
   ordinary_times<<iteration<<','<<candidate+1<<','<<elapsed<<'\n';
   failures+=error!=0;source_calls+=2;
#ifdef RT_LAYOUT_ARRIVALS
   ++completed;if(!read())return 7;failures+=data.arrivals[slot].state!=EBPFOS_ARRIVAL_DONE;
#endif
   if(!report("busybox_allocation_ranges",error,candidate,0))return 7;
   std::ofstream("/ack")<<iteration;
  }
  failures+=invoke(false,25)!=0;
#endif
 }
#ifdef RT_LAYOUT_ARRIVALS
 failures+=accepted!=completed;
 std::ofstream("/output/arrival-verdict.csv")<<"accepted,completed,stale_entries,stale_completions,reserved_refusals,failures\n"<<accepted<<','<<completed<<','<<stale_entries<<','<<stale_completions<<','<<reserved_refusals<<','<<failures<<'\n';
#endif
 std::ofstream("/output/verdict.csv")<<"trials,publications,observations,source_calls,copy_and_publication_aborts,inverse_refusals,denials,failures\n8,"<<publications<<','<<observations<<','<<source_calls<<','<<aborts<<','<<inverse_refusals<<','<<denials<<','<<failures<<'\n';
 if(object)bpf_object__close(object);return failures?10:0;
}
