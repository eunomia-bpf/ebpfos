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
#define RT_ADMISSION_TEST
#include "boundary_fixture.h"
#include "../../tools/componentizer/component_link/loaded_exports.h"
extern "C" int native_boundary_worker(const rt_boundary_request *);
extern "C" int native_boundary_control(const rt_boundary_request *);
extern "C" struct rt_boundary_data native_boundary_data;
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
 bpf_object *object=nullptr; int worker=-1,manager=-1,map=-1;
 unsigned key=0,failures=0,calls=0,snapshots=0;
 ebpfos_u64 version=41;
 if(compiled){
  bpf_object_open_opts options={};options.sz=sizeof(options);
  object=bpf_object__open_file("/boundary.o",&options);
  if(libbpf_get_error(object))return 4;
  bpf_program *program;unsigned count=0;
  bpf_object__for_each_program(program,object)++count;
  std::vector<std::vector<char>> logs(count,std::vector<char>(8<<20));unsigned index=0;
  bpf_object__for_each_program(program,object){bpf_program__set_log_level(program,1);bpf_program__set_log_buf(program,logs[index++].data(),8<<20);}
  int error=bpf_object__load(object);
  std::ofstream("/output/admission.csv")<<"error,programs,log_level,log_capacity\n"<<error<<','<<count<<",1,"<<(8<<20)<<'\n';index=0;
  bpf_object__for_each_program(program,object){
   std::ofstream(std::string("/output/")+bpf_program__name(program)+"-verifier.log")<<logs[index++].data();
   bpf_program__set_log_buf(program,nullptr,0);
  }
  if(error)return 5;
  auto *entry=bpf_object__find_program_by_name(object,"rt_boundary_worker");
  auto *control=bpf_object__find_program_by_name(object,"rt_boundary_control");
  if(!entry||!control)return 5;
  worker=bpf_program__fd(entry);manager=bpf_program__fd(control);
  bpf_map *candidate;
  bpf_object__for_each_map(candidate,object)
   if(strstr(bpf_map__name(candidate),".bss") && bpf_map__value_size(candidate)==sizeof(rt_boundary_data))map=bpf_map__fd(candidate);
  if(map<0)return 6;
  component_link::LoadedExport source;
  if(component_link::loadedExport(object,entry,"minmax_running_min",source))return 6;
  version=source.handle();
  std::ofstream("/output/export.csv")<<"program_id,btf_id,function_btf_id,function_index,instructions,jit_bytes,jit_functions\n"
   <<source.program_id<<','<<source.btf_id<<','<<source.function_btf_id<<','<<source.function_index<<','
   <<source.instructions<<','<<source.jit_bytes<<','<<source.jit_functions<<'\n';
 }
 auto invoke=[&](bool body,const rt_boundary_request &request){
  if(!compiled)return body?native_boundary_worker(&request):native_boundary_control(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(body?worker:manager,&run))return -1000;
  return (int)run.retval;
 };
 struct rt_boundary_data data={};
 auto read=[&](){if(compiled)return bpf_map_lookup_elem(map,&key,&data);data=native_boundary_data;return 0;};
 printf("trial,stage,result,remaining,blockers,kinds,finished,error,generation,closed,slot,incarnation,holders,version_correct,returned,calls,t0,v0,t1,v1,t2,v2\n");
 std::ofstream timings("/output/timings.csv");timings<<"trial,close_ns,release_join_scan_ns,reopen_ns\n";
 unsigned denied=0,stale_aborts=0;
 for(unsigned trial=0;trial<8;++trial){
  if(read())return 7;
  data.binding.code_version=version;
  data.waiting=0;data.local_errors=0;data.preentry_waiting=0;data.preentry_released=0;
  for(auto &release:data.released)release=0;
  if(compiled){if(bpf_map_update_elem(map,&key,&data,BPF_ANY))return 7;}else native_boundary_data=data;
  // The retained context deliberately carries an obsolete hint. Only the
  // compiled reservation may select the live binding; the body ignores it.
  rt_boundary_request retained={10,2,trial*17+2,0,version+1,0};
  int results[3]={-999,-999,-999};std::vector<std::thread> actors;
  for(unsigned slot=0;slot<3;++slot)actors.emplace_back([&,slot]{
   if(!pin(slot+1)){results[slot]=-998;return;}
   rt_boundary_request request={0,slot,trial*17+slot,0,version+1,0};
   results[slot]=invoke(true,slot==2?retained:request);
  });
  auto start=std::chrono::steady_clock::now();
  for(;;){
   if(compiled && read())return 7;
   unsigned waiting=compiled?data.waiting:__sync_val_compare_and_swap(&native_boundary_data.waiting,0,0);
   unsigned preentry=compiled?data.preentry_waiting:__sync_val_compare_and_swap(&native_boundary_data.preentry_waiting,0,0);
   if(waiting==3 && preentry)break;
   if(std::chrono::steady_clock::now()-start>std::chrono::seconds(10)){
    for(unsigned slot=0;slot<3;++slot){rt_boundary_request r={0,slot,0,0,version,0};invoke(false,r);}
    rt_boundary_request r={5,0,0,0,version,0};invoke(false,r);
    for(auto &actor:actors)actor.join();return 8;
   }
   std::this_thread::yield();
  }
  auto inspect=[&](const char *stage,int expected,unsigned blockers,unsigned closed){
   rt_boundary_request request={1,0,0,0,version,0};int result=invoke(false,request);
   if(read())return false;
   failures+=result!=expected || data.scan.blockers!=blockers || data.scan.remaining || !data.scan.finished || data.local_errors || data.binding.closed!=closed;
   for(unsigned slot=0;slot<3;++slot){auto &s=data.slots[slot];auto &o=data.observations[slot];auto &scan=data.scan;
    bool correct=s.record.holders?s.record.code_version==version:s.record.code_version==0;
    failures+=!correct;
    printf("%u,%s,%d,%llu,%llu,%u,%u,%d,%llu,%llu,%u,%llu,%u,%u,%u,%u",trial,stage,result,scan.remaining,scan.blockers,
     scan.blocked_kinds,scan.finished,scan.error,data.inventory.generation,data.binding.closed,slot,s.incarnation,s.record.holders,correct,o.returned,o.calls);
    for(auto &sample:o.state.s)printf(",%u,%u",sample.t,sample.v);
    puts("");++snapshots;
   }
   if(failures)fprintf(stderr,"trial %u stage %s: cumulative failures %u, local errors %u\n",trial,stage,failures,data.local_errors);
   return true;
  };
  if(!inspect("two_held_one_before_entry",-16,2,0))return 9;
  auto measured=[&](unsigned operation){
   rt_boundary_request request={operation,0,0,0,version,0};
   auto before=std::chrono::steady_clock::now();failures+=invoke(false,request)!=0;
   return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-before).count();
  };
  auto close_ns=measured(3);
  if(!inspect("closed_with_two_held",-16,2,1))return 9;
  auto before_preentry=data;
  // Release the actual pre-entry frame after closure. Its slot and source
  // state must be untouched; retain the request for retry after abort.
  rt_boundary_request release_preentry={5,0,0,0,version,0};failures+=invoke(false,release_preentry)!=0;
  actors[2].join();failures+=results[2]!=-11;denied+=results[2]==-11;
  if(!inspect("preentry_parked",-16,2,1))return 9;
  failures+=data.inventory.generation!=before_preentry.inventory.generation ||
   memcmp(data.slots,before_preentry.slots,sizeof(data.slots)) ||
   memcmp(data.observations,before_preentry.observations,sizeof(data.observations));
  auto before_denials=data;
  auto deny=[&](){
   auto late=retained;late.operation=11;
   for(unsigned attempt=0;attempt<32;++attempt){int result=invoke(true,late);failures+=result!=-11;denied+=result==-11;}
   if(read())return false;
   if(memcmp(&data,&before_denials,sizeof(data))){
    ++failures;
    for(size_t byte=0;byte<sizeof(data);++byte)
     if(((const unsigned char *)&data)[byte]!=((const unsigned char *)&before_denials)[byte])
      fprintf(stderr,"trial %u: denial changed byte %zu from %u to %u\n",trial,byte,
       ((const unsigned char *)&before_denials)[byte],((const unsigned char *)&data)[byte]);
   }
   return true;
  };
  if(!deny() || !inspect("late_entries_parked",-16,2,1))return 9;
  rt_boundary_request stale={4,0,0,0,version+1,0};int error=invoke(false,stale);
  failures+=error!=-116;stale_aborts+=error==-116;
  if(!inspect("stale_abort_refused",-16,2,1))return 9;
  auto release_start=std::chrono::steady_clock::now();
  for(unsigned slot=0;slot<2;++slot){
   rt_boundary_request request={0,slot,0,0,version,0};failures+=invoke(false,request)!=0;
   actors[slot].join();failures+=results[slot]!=0;
   if(results[slot])fprintf(stderr,"trial %u slot %u returned %d\n",trial,slot,results[slot]);
   if(!inspect(slot==0?"one_returned_closed":"all_returned_closed",slot==1?0:-16,1-slot,1))return 9;
   failures+=data.observations[slot].calls!=2 || data.slots[slot].record.holders || data.slots[slot].incarnation!=trial+1;
   calls+=data.observations[slot].calls;
  }
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-release_start).count();
  before_denials=data;
  if(!deny() || !inspect("zero_stays_closed",0,0,1))return 9;
  auto post_drain=data;
  auto reopen_ns=measured(4);
  if(!inspect("abort_reopened",0,0,0))return 9;
  failures+=memcmp(data.observations,post_drain.observations,sizeof(data.observations))!=0;
  auto retry=retained;retry.operation=11;failures+=invoke(true,retry)!=0;
  if(!inspect("retained_request_completed",0,0,0))return 9;
  failures+=data.observations[2].calls!=2 || data.slots[2].record.holders || data.slots[2].incarnation!=trial+1;
  calls+=data.observations[2].calls;
  timings<<trial<<','<<close_ns<<','<<elapsed<<','<<reopen_ns<<'\n';
 }
 std::ofstream("/output/verdict.csv")<<"trials,snapshots,source_calls,denied_entries,stale_aborts,failures\n8,"<<snapshots<<','<<calls<<','<<denied<<','<<stale_aborts<<','<<failures<<'\n';
 if(object)bpf_object__close(object);
 return failures?10:0;
}
