// SPDX-License-Identifier: GPL-2.0-only
// KVM bootstrap/observation; admission and record policy execute in compiled C.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <thread>
#include <sched.h>
#include <vector>
#include "switch_fixture.h"
#include "../../tools/componentizer/component_link/loaded_exports.h"
extern "C" int native_switch_worker(const rt_switch_request *);
extern "C" int native_switch_control(const rt_switch_request *);
extern "C" int native_switch_benchmark(const rt_switch_request *);
extern "C" struct rt_switch_data native_switch_data;
static bool pin(unsigned cpu)
{
 cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu,&set);
 return sched_setaffinity(0,sizeof(set),&set)==0;
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 bool compiled=!strcmp(argv[1],"compiled");
 if(!compiled && strcmp(argv[1],"native"))return 2;
 if(!pin(0))return 3;
 bpf_object *object=nullptr; int worker=-1,manager=-1,benchmark=-1,map=-1;
 unsigned key=0,failures=0,calls=0,snapshots=0;
 ebpfos_u64 versions[2]={41,42};
 if(compiled){
  bpf_object_open_opts options={};options.sz=sizeof(options);
  object=bpf_object__open_file("/switch.o",&options);
  if(libbpf_get_error(object))return 4;
  bpf_program *program;unsigned count=0;
  bpf_object__for_each_program(program,object)++count;
  std::vector<std::vector<char>> logs(count,std::vector<char>(8<<20));unsigned index=0;
  bpf_object__for_each_program(program,object){bpf_program__set_log_level(program,4);bpf_program__set_log_buf(program,logs[index++].data(),8<<20);}
  int error=bpf_object__load(object);
  std::ofstream("/output/admission.csv")<<"error,programs,log_level,log_capacity\n"<<error<<','<<count<<",4,"<<(8<<20)<<'\n';index=0;
  bpf_object__for_each_program(program,object){
   std::ofstream(std::string("/output/")+bpf_program__name(program)+"-verifier.log")<<logs[index++].data();
   bpf_program__set_log_buf(program,nullptr,0);
  }
  if(error)return 5;
  auto *entry=bpf_object__find_program_by_name(object,"rt_switch_worker");
  auto *control=bpf_object__find_program_by_name(object,"rt_switch_control");
  auto *bench=bpf_object__find_program_by_name(object,"rt_switch_benchmark");
  if(!entry||!control||!bench)return 5;
  benchmark=bpf_program__fd(bench);
  worker=bpf_program__fd(entry);manager=bpf_program__fd(control);
  bpf_map *candidate;
  bpf_object__for_each_map(candidate,object)
   if(strstr(bpf_map__name(candidate),".bss") && bpf_map__value_size(candidate)==sizeof(rt_switch_data))map=bpf_map__fd(candidate);
  if(map<0)return 6;
  std::ofstream exports("/output/export.csv");
  exports<<"version,member,program_id,btf_id,function_btf_id,function_index,instructions,jit_bytes,jit_functions\n";
  for(unsigned version=0;version<2;++version)for(const char *member:{"min","max"}){
   component_link::LoadedExport source;
   std::string name="v"+std::to_string(version+1)+"_minmax_running_"+member;
   if(component_link::loadedExport(object,entry,name.c_str(),source))return 6;
   if(!strcmp(member,"min"))versions[version]=source.handle();
   exports<<version+1<<','<<member<<','<<source.program_id<<','<<source.btf_id<<','<<source.function_btf_id<<','
    <<source.function_index<<','<<source.instructions<<','<<source.jit_bytes<<','<<source.jit_functions<<'\n';
  }

 }
 auto invoke=[&](bool body,const rt_switch_request &request){
  if(!compiled)return body?native_switch_worker(&request):native_switch_control(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(body?worker:manager,&run))return -1000;
  return (int)run.retval;
 };
 struct rt_switch_data data={};
 auto read=[&](){if(compiled)return bpf_map_lookup_elem(map,&key,&data);data=native_switch_data;return 0;};
 for(unsigned version=0;version<2;++version){
  auto path="/contract-v"+std::to_string(version+1)+"-min.bin";
  std::ifstream file(path,std::ios::binary);file.read((char *)&data.providers[version].contract,sizeof(ebpfos_link_contract));
  if(!file || file.peek()!=std::ifstream::traits_type::eof())return 6;
  data.providers[version].version=versions[version];
 }
 std::ifstream required("/required-min.bin",std::ios::binary);required.read((char *)&data.required,sizeof(data.required));
 if(!required || required.peek()!=std::ifstream::traits_type::eof())return 6;
 data.binding.code_version=versions[0];
 for(unsigned slot=0;slot<3;++slot)for(auto &sample:data.observations[slot].source.state.s){sample.t=0xfffffff0U+slot;sample.v=100+slot;}
 if(compiled){if(bpf_map_update_elem(map,&key,&data,BPF_ANY))return 7;}else native_switch_data=data;
 auto version_index=[&](ebpfos_u64 value){return value==versions[0]?1U:value==versions[1]?2U:0U;};
 printf("trial,stage,result,binding,closed,selected,scan_version,scan_generation,generation,remaining,blockers,kinds,finished,error,slot,incarnation,holders,record_version,first_version,second_version,returned,calls,t0,v0,t1,v1,t2,v2\n");
 std::ofstream timings("/output/timings.csv");timings<<"trial,close_ns,release_join_scan_ns,publication_ns,request_to_publication_ns\n";
 unsigned denied=0,published=0,busy=0,stale=0,benchmark_calls=0;
 std::ofstream ordinary("/output/ordinary.csv");ordinary<<"trial,version,managed,invocations,source_calls,elapsed_ns,returned,calls,t0,v0,t1,v1,t2,v2\n";
 auto bench_invoke=[&](const rt_switch_request &request){
  if(!compiled)return native_switch_benchmark(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(benchmark,&run))return -1000;
  return (int)run.retval;
 };
 for(unsigned trial=0;trial<8;++trial){
  if(read())return 7;
  unsigned old=trial%2,target=1-old;
  failures+=data.binding.code_version!=versions[old] || data.binding.closed;
  data.waiting=0;data.preentry_waiting=0;data.preentry_released=0;data.local_errors=0;
  for(auto &release:data.released)release=0;
  unsigned before_calls[3];for(unsigned slot=0;slot<3;++slot)before_calls[slot]=data.observations[slot].source.calls;
  if(compiled){if(bpf_map_update_elem(map,&key,&data,BPF_ANY))return 7;}else native_switch_data=data;
  auto control=[&](unsigned operation,unsigned slot=0,ebpfos_u64 incarnation=0){
   rt_switch_request request={operation,slot,0,0,versions[old],incarnation};return invoke(false,request);
  };
  auto observe=[&](const char *stage,int result,unsigned blockers,unsigned closed,unsigned binding){
   if(read())return false;
   failures+=data.binding.closed!=closed || version_index(data.binding.code_version)!=binding || data.scan.remaining ||
    data.scan.blockers!=blockers || !data.scan.finished || data.scan.error || data.local_errors;
   for(unsigned slot=0;slot<3;++slot){auto &s=data.slots[slot];auto &o=data.observations[slot];auto &scan=data.scan;
    unsigned record=version_index(s.record.code_version);
    failures+=s.record.holders?record!=binding:s.record.code_version!=0;
    printf("%u,%s,%d,%u,%llu,%u,%u,%llu,%llu,%llu,%llu,%u,%u,%d,%u,%llu,%u,%u,%u,%u,%u,%u",trial,stage,result,
     version_index(data.binding.code_version),data.binding.closed,version_index(data.selection.selected),version_index(scan.retiring_version),
     scan.inventory_generation,data.inventory.generation,scan.remaining,scan.blockers,scan.blocked_kinds,scan.finished,scan.error,
     slot,s.incarnation,s.record.holders,record,o.first_version,o.second_version,o.source.returned,o.source.calls);
    for(auto &sample:o.source.state.s)printf(",%u,%u",sample.t,sample.v);
    puts("");++snapshots;
   }
   if(failures)fprintf(stderr,"trial %u stage %s: cumulative failures %u\n",trial,stage,failures);
   return true;
  };
  auto scan=[&](const char *stage,unsigned blockers,unsigned closed,unsigned binding){
   int result=control(1);failures+=result!=(blockers?-16:0);return observe(stage,result,blockers,closed,binding);
  };
  failures+=control(6,target)!=0;
  if(!scan("prepared_before_entry",0,0,old+1))return 9;
  int error=control(7);failures+=error!=-16;busy+=error==-16;
  if(!observe("open_publication_refused",error,0,0,old+1))return 9;
  rt_switch_request retained={10,2,trial*17+2,0,versions[target],0};
  int results[3]={-999,-999,-999};std::vector<std::thread> actors;
  for(unsigned slot=0;slot<3;++slot)actors.emplace_back([&,slot]{
   if(!pin(slot+1)){results[slot]=-998;return;}
   rt_switch_request request={0,slot,trial*17+slot,slot==1,versions[target],0};
   results[slot]=invoke(true,slot==2?retained:request);
  });
  auto waiting_start=std::chrono::steady_clock::now();
  for(;;){
   if(compiled && read())return 7;
   unsigned waiting=compiled?data.waiting:__sync_val_compare_and_swap(&native_switch_data.waiting,0,0);
   unsigned preentry=compiled?data.preentry_waiting:__sync_val_compare_and_swap(&native_switch_data.preentry_waiting,0,0);
   if(waiting==3 && preentry)break;
   if(std::chrono::steady_clock::now()-waiting_start>std::chrono::seconds(10)){
    for(unsigned slot=0;slot<3;++slot)control(0,slot);control(5);
    for(auto &actor:actors)actor.join();return 8;
   }
   std::this_thread::yield();
  }
  if(!scan("two_old_calls_in_flight",2,0,old+1))return 9;
  auto switch_start=std::chrono::steady_clock::now();
  failures+=control(3)!=0;
  auto close_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-switch_start).count();
  if(!scan("closed_with_old_calls",2,1,old+1))return 9;
  error=control(7);failures+=error!=-16;busy+=error==-16;
  if(!observe("busy_publication_refused",error,2,1,old+1))return 9;
  auto preentry=data;
  failures+=control(5)!=0;actors[2].join();failures+=results[2]!=-11;denied+=results[2]==-11;
  if(!scan("preentry_parked",2,1,old+1))return 9;
  failures+=memcmp(data.slots,preentry.slots,sizeof(data.slots)) || memcmp(data.observations,preentry.observations,sizeof(data.observations));
  auto deny=[&](){
   auto before=data;auto late=retained;late.operation=11;
   for(unsigned attempt=0;attempt<8;++attempt){int result=invoke(true,late);failures+=result!=-11;denied+=result==-11;}
   if(read())return false;
   failures+=memcmp(&data,&before,sizeof(data))!=0;
   return true;
  };
  if(!deny() || !scan("late_entries_parked",2,1,old+1))return 9;
  auto release_start=std::chrono::steady_clock::now();
  for(unsigned slot=0;slot<2;++slot){
   failures+=control(0,slot)!=0;actors[slot].join();failures+=results[slot]!=0;
   if(!scan(slot?"old_callers_returned":"one_old_caller_returned",1-slot,1,old+1))return 9;
   auto &o=data.observations[slot];
   failures+=o.source.calls!=before_calls[slot]+2 || o.first_version!=old+1 || o.second_version!=old+1;
   calls+=2;
  }
  auto drain_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-release_start).count();
  if(!deny() || !observe("zero_stays_closed",0,0,1,old+1))return 9;
  error=control(2,0,0);failures+=error!=-116;
  error=control(7);failures+=error!=-116;stale+=error==-116;
  if(!observe("stale_zero_publication_refused",error,0,1,old+1))return 9;
  if(!scan("fresh_zero_before_publication",0,1,old+1))return 9;
  auto post_drain=data;
  auto publish_start=std::chrono::steady_clock::now();error=control(7);
  auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-publish_start).count();
  auto switch_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-switch_start).count();
  failures+=error!=0;published+=error==0;
  if(!observe("new_graph_published",error,0,0,target+1))return 9;
  failures+=memcmp(data.observations,post_drain.observations,sizeof(data.observations))!=0;
  auto retry=retained;retry.operation=11;failures+=invoke(true,retry)!=0;
  if(!scan("retained_request_in_new_graph",0,0,target+1))return 9;
  failures+=data.observations[2].source.calls!=before_calls[2]+2 || data.observations[2].first_version!=target+1 || data.observations[2].second_version!=target+1;
  calls+=2;
  for(unsigned slot=0;slot<2;++slot){
   rt_switch_request fresh={11,slot,trial*17+slot+7,slot==1,versions[old],0};failures+=invoke(true,fresh)!=0;
   if(!scan(slot?"new_max_on_live_state":"new_min_on_live_state",0,0,target+1))return 9;
   auto &o=data.observations[slot];failures+=o.source.calls!=before_calls[slot]+4 || o.first_version!=target+1 || o.second_version!=target+1;
   calls+=2;
  }
  struct rt_observation benchmark_results[2]={};
  // Alternate measurement order; both routes call the identical 4096-call
  // body in the same resident program. Include syscall/boundary costs.
  for(unsigned order=0;order<2;++order){
   unsigned managed=(order+trial)%2;
   rt_switch_request request={managed,2,trial,target,versions[old],0};
   auto start=std::chrono::steady_clock::now();
   for(unsigned repeat=0;repeat<32;++repeat)failures+=bench_invoke(request)!=0;
   auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
   if(read())return 7;
   auto &o=data.benchmarks[target];benchmark_results[managed]=o;
   failures+=o.calls!=4096 || data.slots[2].record.holders;
   benchmark_calls+=32*4096;
   ordinary<<trial<<','<<target+1<<','<<managed<<",32,"<<32*4096<<','<<elapsed<<','<<o.returned<<','<<o.calls;
   for(auto &sample:o.state.s)ordinary<<','<<sample.t<<','<<sample.v;
   ordinary<<'\n';
  }
  failures+=memcmp(&benchmark_results[0],&benchmark_results[1],sizeof(rt_observation))!=0;
  timings<<trial<<','<<close_ns<<','<<drain_ns<<','<<publish_ns<<','<<switch_ns<<'\n';
 }
 std::ofstream("/output/verdict.csv")<<"trials,publications,snapshots,source_calls,denied_entries,busy_refusals,stale_refusals,benchmark_source_calls,failures\n8,"<<published<<','<<snapshots<<','<<calls<<','<<denied<<','<<busy<<','<<stale<<','<<benchmark_calls<<','<<failures<<'\n';
 if(object)bpf_object__close(object);
 return failures?10:0;
}
