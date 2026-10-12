// SPDX-License-Identifier: GPL-2.0-only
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
#include "vm_fixture.h"
extern "C" int native_vm_worker(const rt_vm_request *);
extern "C" int native_vm_manager(const rt_vm_request *);
extern "C" struct rt_vm_data native_vm_data;
static bool pin(unsigned cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);return !sched_setaffinity(0,sizeof(set),&set);}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 if(!pin(0))return 3;
 bpf_object *object=nullptr;int worker=-1,manager=-1,map=-1;unsigned offset=0,key=0;
 std::vector<char> bytes;
 if(compiled){
  object=bpf_object__open_file("/vm.o",nullptr);if(libbpf_get_error(object))return 4;
  bpf_program *program;unsigned count=0;bpf_object__for_each_program(program,object)++count;
  std::vector<std::vector<char>> logs(count,std::vector<char>(32<<20));unsigned n=0;
  bpf_object__for_each_program(program,object){bpf_program__set_log_level(program,!strcmp(bpf_program__name(program),"rt_vm_worker")?4:2);bpf_program__set_log_buf(program,logs[n++].data(),32<<20);}
  int error=bpf_object__load(object);n=0;
  bpf_object__for_each_program(program,object){std::ofstream(std::string(bpf_program__name(program))+".verifier")<<logs[n++].data();bpf_program__set_log_buf(program,nullptr,0);}
  printf("LOAD error=%d roots=%u\n",error,count);if(error)return 5;
  worker=bpf_program__fd(bpf_object__find_program_by_name(object,"rt_vm_worker"));
  manager=bpf_program__fd(bpf_object__find_program_by_name(object,"rt_vm_manager"));
  bpf_map *candidate;bpf_object__for_each_map(candidate,object)if(strstr(bpf_map__name(candidate),".bss")){map=bpf_map__fd(candidate);bytes.resize(bpf_map__value_size(candidate));}
  if(map<0)return 6;auto *btf=bpf_object__btf(object);int section=btf__find_by_name_kind(btf,".bss",BTF_KIND_DATASEC);
  if(section<0)return 6;auto *type=btf__type_by_id(btf,section);auto *entries=btf_var_secinfos(type);bool found=false;
  for(unsigned i=0;i<btf_vlen(type);++i){auto *variable=btf__type_by_id(btf,entries[i].type);
   if(!strcmp(btf__name_by_offset(btf,variable->name_off),"rt_vm_data")){offset=entries[i].offset;found=entries[i].size==sizeof(rt_vm_data);}}
  if(!found || offset+sizeof(rt_vm_data)>bytes.size())return 6;
 }
 struct rt_vm_data initial={};
#ifdef RT_VM_EFFECTS
 initial.binding.closed=1;
#else
 initial.binding.code_version=41;
#endif
 for(unsigned i=0;i<2;++i){initial.providers[i].version=41+i;
  std::ifstream file("/contract-v"+std::to_string(i+1)+".bin",std::ios::binary);file.read((char *)&initial.providers[i].contract,sizeof(ebpfos_link_contract));if(!file)return 7;}
 if(memcmp(&initial.providers[0].contract,&initial.providers[1].contract,sizeof(ebpfos_link_contract)))return 7;
 initial.required=initial.providers[0].contract;
 if(compiled){if(bpf_map_lookup_elem(map,&key,bytes.data()))return 8;memcpy(bytes.data()+offset,&initial,sizeof(initial));if(bpf_map_update_elem(map,&key,bytes.data(),BPF_ANY))return 8;}
 else native_vm_data=initial;
 auto call=[&](bool control,const rt_vm_request &request){
  if(!compiled)return control?native_vm_manager(&request):native_vm_worker(&request);
  bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&request;options.ctx_size_in=sizeof(request);
  int error=bpf_prog_test_run_opts(control?manager:worker,&options);if(error){fprintf(stderr,"test-run error=%d\n",error);return -999;}return (int)options.retval;
 };
 auto control=[&](unsigned operation,unsigned slot=0){rt_vm_request request={operation,slot,0,0,0,0};return call(true,request);};
 struct rt_vm_data data={};unsigned failures=0,requests=0,switches=0,denied=0;
 auto read=[&](){if(compiled){std::vector<char> snapshot(bytes.size());if(bpf_map_lookup_elem(map,&key,snapshot.data()))return false;memcpy(&data,snapshot.data()+offset,sizeof(data));}else memcpy(&data,&native_vm_data,sizeof(data));return true;};
#ifdef RT_VM_ARRIVALS
 std::ofstream arrivals("arrivals.csv");
 arrivals<<"request,stage,index,result,operation,acceptance,claimant,state,flags,pages,binding,closed,source_calls\n";
 unsigned accepted=0,delivered=0,duplicate_refusals=0,stale_completions=0,stale_scans=0,held_arrivals=0;
 ebpfos_u64 previous_claims[RT_VM_ARRIVAL_SLOTS]={};
#ifdef RT_VM_DISPATCH_TEST
 std::ofstream dispatch("dispatch.csv");
 dispatch<<"request,result,expected_acceptance,current_acceptance,operation,state,claimant,slot_before,slot_after,holders,calls_before,calls_after\n";
 ebpfos_u64 previous_acceptances[RT_VM_ARRIVAL_SLOTS]={};
 unsigned stale_dispatches=0,wrong_dispatches=0;
#endif
 auto arrival_observe=[&](const char *stage,unsigned index,int result){
  if(!read())return false;auto &record=data.arrivals[index];
  arrivals<<requests<<','<<stage<<','<<index<<','<<result<<','<<record.operation<<','<<record.acceptance<<','<<record.claimant<<','<<record.state
   <<','<<record.arguments.first<<','<<record.arguments.second<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.observations[2].calls<<'\n';return true;
 };
 auto queued_call=[&](unsigned index,unsigned hold=0,ebpfos_u64 acceptance=0){
  if(!acceptance)acceptance=data.arrivals[index].acceptance;
  rt_vm_request request={20,2,hold,index,0,(long long)acceptance};return call(false,request);
 };
#endif
#ifdef RT_VM_EFFECTS
 std::ofstream effects("effects.csv");
 effects<<"request,stage,result,binding,closed,binding_identity,cell0_owner,cell0_target,cell0_identity,cell1_owner,cell1_target,cell1_identity,ledger0_state,ledger1_state,ledger0_applied,ledger1_applied\n";
 unsigned rollbacks=0,removals=0,reactivations=0,refused_removals=0;
 auto effect_observe=[&](const char *stage,int result){
  if(!read())return false;
  effects<<requests<<','<<stage<<','<<result<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.binding.incarnation;
  for(unsigned i=0;i<2;++i){auto &cell=data.exports.cells[i];effects<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation;}
  effects<<','<<data.ledgers[0].state<<','<<data.ledgers[1].state<<','<<data.ledgers[0].applied<<','<<data.ledgers[1].applied<<'\n';return true;
 };
 auto exports_match=[&](unsigned version){
  for(unsigned i=0;i<2;++i){auto &cell=data.exports.cells[i];
   if(cell.owner!=version || cell.target!=version || cell.incarnation!=(version?data.binding.incarnation:0))return false;
  }return true;
 };
 // The two registry entries describe the statically bound mapping-add and
 // mapping-remove call sites. They are never read on the source call path.
 failures+=control(6,0)!=0;failures+=control(1)!=0;int initial_publication=control(7);
 failures+=initial_publication!=0;if(!effect_observe("initial_publication",initial_publication))return 8;
 failures+=!exports_match(41) || data.binding.closed;
#endif
 puts("request,stage,slot,result,binding,closed,holders,version,first,second,total,exec,stack,data,calls");
 auto observe=[&](const char *stage,unsigned slot,int result){
  if(!read())return false;auto &out=data.observations[slot];auto &record=data.slots[slot].record;
  printf("%u,%s,%u,%d,%llu,%llu,%u,%llu,%u,%u,%llu,%llu,%llu,%llu,%llu\n",requests,stage,slot,result,
   data.binding.code_version,data.binding.closed,record.holders,record.code_version,out.first,out.second,out.total,out.exec,out.stack,out.data,out.calls);return true;
 };
 unsigned long long flags;long long pages;
 while(scanf("%llu %lld",&flags,&pages)==2){
  if(pages<1 || pages>4096)return 10;
  rt_vm_request request={0,2,0,0,flags,pages};int result=call(false,request);failures+=result!=0;
  if(!observe("ordinary",2,result))return 8;
  auto &out=data.observations[2];failures+=out.total || out.exec || out.stack || out.data || out.first!=out.second || out.calls!=2*(requests+1
#ifdef RT_VM_ARRIVALS
   +delivered
#endif
  );
  ++requests;
  if(requests%16)continue;
  failures+=control(8)!=0;unsigned old=data.binding.code_version,target=old==41?1:0;
  failures+=control(6,target)!=0;
  int result0=-999,result1=-999;
  rt_vm_request held0={0,0,1,0,4,pages},held1={0,1,1,0,256,pages+1};
  std::thread a([&](){if(!pin(1)){result0=-998;return;}result0=call(false,held0);});
  std::thread b([&](){if(!pin(2)){result1=-998;return;}result1=call(false,held1);});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);bool ready=false;
  while(std::chrono::steady_clock::now()<deadline){
   unsigned waiting;
   if(compiled){if(!read())break;waiting=data.waiting;}
   else waiting=__sync_val_compare_and_swap(&native_vm_data.waiting,0,0);
   if(waiting==2){ready=true;break;}std::this_thread::yield();
  }
  if(!ready){control(0,0);control(0,1);a.join();b.join();return 11;}
  // The readiness copy may span the workers' last writes. Both are now
  // parked; collect the complete stable state before checking source values.
  if(!read()){control(0,0);control(0,1);a.join();b.join();return 8;}
  failures+=data.observations[0].total!=(unsigned long long)pages || data.observations[0].exec!=(unsigned long long)pages;
  failures+=data.observations[1].total!=(unsigned long long)pages+1 || data.observations[1].stack!=(unsigned long long)pages+1;
  failures+=control(3)!=0;
  int busy=control(1);failures+=busy!=-16;observe("held",0,busy);observe("held",1,busy);
  int early=control(7);failures+=early!=-16;observe("early_publication",0,early);
  int late=call(false,request);failures+=late!=-11;denied+=late==-11;observe("closed_entry",2,late);
#ifdef RT_VM_ARRIVALS
  for(unsigned index=0;index<RT_VM_ARRIVAL_SLOTS;++index){
   rt_vm_request arrival={12,0,requests*10+index+1,index,flags^(index==1?4:0),pages+index};
   int result=call(true,arrival);failures+=result<=0;++accepted;
   if(!arrival_observe("accepted_closed",index,result))return 8;
   auto conserved=data.arrivals[index];
   failures+=conserved.state!=EBPFOS_ARRIVAL_WAITING || conserved.operation!=arrival.hold || conserved.arguments.first!=arrival.flags || conserved.arguments.second!=(ebpfos_u64)arrival.pages;
   arrival.flags=256;arrival.pages+=17;arrival.hold+=9000;
   int duplicate=call(true,arrival);failures+=duplicate!=-16;++duplicate_refusals;
   if(!arrival_observe("occupied_record_refused",index,duplicate))return 8;
   failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;
   if(previous_claims[index]){
    rt_vm_request delayed={13,0,0,index,0,(long long)previous_claims[index]};int stale=call(true,delayed);failures+=stale!=-116;++stale_completions;
    if(!arrival_observe("stale_completion_refused",index,stale))return 8;
    failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;
   }
   int closed=queued_call(index);failures+=closed!=-11;
   if(!arrival_observe("accepted_entry_parked",index,closed))return 8;
   failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;
  }
#endif
  auto started=std::chrono::steady_clock::now();control(0,0);control(0,1);a.join();b.join();
  failures+=result0 || result1;failures+=control(7)!=-16; // retained busy scan must refuse after completion
  failures+=control(1)!=0;
#ifdef RT_VM_ARRIVALS
  // A refused accept on an occupied record still uses the inventory writer
  // invalidates the exact snapshot, while preserving its operation.
  rt_vm_request busy_accept={12,0,requests*10+999,0,flags,pages};
  failures+=call(true,busy_accept)!=-16;
  int stale_scan=control(7);failures+=stale_scan!=-116;++stale_scans;
  if(!arrival_observe("changed_inventory_publication_refused",0,stale_scan))return 8;
  failures+=control(1)!=0;
#endif
#ifdef RT_VM_EFFECTS
  auto predecessor=data.exports;
  failures+=control(9,target)!=0;int aborted=control(7);failures+=aborted!=-116;
  if(!effect_observe("partial_publication_reversed",aborted))return 8;
  failures+=memcmp(&predecessor,&data.exports,sizeof(predecessor))!=0 || !data.binding.closed || data.binding.code_version!=old;
  failures+=data.ledgers[target].state!=EBPFOS_EFFECT_ROLLED_BACK || data.ledgers[target].applied!=0;
  failures+=data.ledgers[target].records[0].state!=EBPFOS_EFFECT_REVERSED; // first effect really applied and reversed
  ++rollbacks;
  int after_abort=call(false,request);failures+=after_abort!=-11;
  if(!effect_observe("aborted_entry_closed",after_abort))return 8;
#ifdef RT_VM_ARRIVALS
  for(unsigned index=0;index<RT_VM_ARRIVAL_SLOTS;++index){
   auto conserved=data.arrivals[index];int parked=queued_call(index);failures+=parked!=-11;
   if(!arrival_observe("accepted_operation_survives_abort",index,parked))return 8;
   failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || conserved.state!=EBPFOS_ARRIVAL_WAITING;
  }
#endif
  failures+=control(6,target)!=0;failures+=control(1)!=0;
#endif
  int publication=control(7);failures+=publication!=0;
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  for(unsigned slot=0;slot<2;++slot){observe("published",slot,publication);auto &out=data.observations[slot];
   failures+=out.first!=old-40 || out.second!=old-40 || out.total || out.exec || out.stack || out.data;
   failures+=data.binding.code_version!=41+target || data.binding.closed || data.slots[slot].record.holders;}
  printf("TIMING switch=%u release_to_publication_ns=%lld\n",switches,(long long)elapsed);++switches;
#ifdef RT_VM_ARRIVALS
#ifdef RT_VM_DISPATCH_TEST
  if(previous_acceptances[0]){
   if(!read())return 8;auto record=data.arrivals[0];auto slot=data.slots[2];ebpfos_u64 calls=data.observations[2].calls;
   int stale=queued_call(0,0,previous_acceptances[0]);failures+=stale!=-116;stale_dispatches+=stale==-116;wrong_dispatches+=stale==0;
   if(!arrival_observe("delayed_dispatch",0,stale))return 8;
   failures+=memcmp(&record,&data.arrivals[0],sizeof(record))!=0 || data.observations[2].calls!=calls || memcmp(&slot,&data.slots[2],sizeof(slot))!=0;
   dispatch<<requests<<','<<stale<<','<<previous_acceptances[0]<<','<<data.arrivals[0].acceptance<<','<<data.arrivals[0].operation
    <<','<<data.arrivals[0].state<<','<<data.arrivals[0].claimant<<','<<slot.incarnation<<','<<data.slots[2].incarnation
    <<','<<data.slots[2].record.holders<<','<<calls<<','<<data.observations[2].calls<<'\n';
  }
#endif
  for(unsigned index=0;index<RT_VM_ARRIVAL_SLOTS;++index){
   int result;
   if(index==0 && data.arrivals[index].state!=EBPFOS_ARRIVAL_DONE){
    ebpfos_u64 acceptance=data.arrivals[index].acceptance;
    result=-999;std::thread queued([&,acceptance](){if(!pin(3)){result=-998;return;}result=queued_call(index,1,acceptance);});
    auto until=std::chrono::steady_clock::now()+std::chrono::seconds(10);bool parked=false;
    while(std::chrono::steady_clock::now()<until){
     unsigned waiting;
     if(compiled){if(!read())break;waiting=data.waiting;}
     else waiting=__sync_val_compare_and_swap(&native_vm_data.waiting,0,0);
     if(waiting==3){parked=true;break;}std::this_thread::yield();
    }
    if(!parked){control(0,2);queued.join();return 11;}
    if(!arrival_observe("accepted_operation_executing",index,0) || !observe("accepted_held",2,0)){control(0,2);queued.join();return 8;}
    auto conserved=data.arrivals[index];failures+=conserved.state!=EBPFOS_ARRIVAL_CLAIMED;++held_arrivals;
    rt_vm_request duplicate_claim={14,0,0,index,0,(long long)conserved.acceptance};
    int busy_claim=call(true,duplicate_claim);failures+=busy_claim!=-16;
    if(!arrival_observe("active_claim_refused",index,busy_claim)){control(0,2);queued.join();return 8;}
    failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;
    if(previous_claims[index]){
     rt_vm_request delayed={13,0,0,index,0,(long long)previous_claims[index]};int stale=call(true,delayed);failures+=stale!=-116;++stale_completions;
     if(!arrival_observe("executing_stale_completion_refused",index,stale)){control(0,2);queued.join();return 8;}
     failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;
    }
    control(0,2);queued.join();
   }else result=queued_call(index);
   failures+=result!=0;++delivered;
   if(!observe("accepted_delivered",2,result) || !arrival_observe("accepted_operation_completed",index,result))return 8;
   auto &record=data.arrivals[index];auto &out=data.observations[2];
   failures+=record.state!=EBPFOS_ARRIVAL_DONE || !record.claimant || out.first!=target+1 || out.second!=target+1;
   failures+=out.total || out.exec || out.stack || out.data || out.calls!=2*(requests+delivered);
   previous_claims[index]=record.claimant;auto conserved=record;ebpfos_u64 calls=out.calls;
#ifdef RT_VM_DISPATCH_TEST
   previous_acceptances[index]=record.acceptance;
#endif
   int duplicate=queued_call(index);failures+=duplicate!=-114;++duplicate_refusals;
   if(!arrival_observe("duplicate_delivery_refused",index,duplicate))return 8;
   failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || data.observations[2].calls!=calls;
  }
#endif
#ifdef RT_VM_EFFECTS
  if(!effect_observe("replacement_published",publication))return 8;
  failures+=!exports_match(41+target) || data.binding.closed;
  // Removal is serialized with admission, and uses a fresh complete scan.
  failures+=control(3)!=0;failures+=control(1)!=0;int superseded=control(11,old-41);
  failures+=superseded!=0;if(!effect_observe("superseded_removed",superseded))return 8;
  failures+=!exports_match(41+target) || data.binding.code_version!=41+target;++removals;
  // A matching owner/identity with a wrong target must refuse atomically.
  failures+=control(10)!=0;if(!read())return 8;auto damaged=data.exports;
  failures+=control(1)!=0;int invalid_remove=control(11,target);failures+=invalid_remove!=-116;
  if(!effect_observe("invalid_current_removal_refused",invalid_remove))return 8;
  failures+=memcmp(&damaged,&data.exports,sizeof(damaged))!=0 || data.ledgers[target].state!=EBPFOS_EFFECT_PUBLISHED;
  failures+=!data.binding.closed || data.binding.code_version!=41+target;++refused_removals;
  failures+=control(10)!=0;failures+=control(1)!=0;int removed=control(11,target);failures+=removed!=0;
  if(!effect_observe("current_removed",removed))return 8;
  failures+=data.binding.code_version!=0 || data.binding.incarnation!=0 || !data.binding.closed || !exports_match(0);++removals;
  int absent=call(false,request);failures+=absent!=-11;
  if(!effect_observe("removed_entry_closed",absent))return 8;
  failures+=control(6,target)!=0;failures+=control(1)!=0;int reactivated=control(7);failures+=reactivated!=0;
  if(!effect_observe("current_reactivated",reactivated))return 8;
  failures+=!exports_match(41+target) || data.binding.closed;++reactivations;
#endif
 }
 if(!requests || requests%16)return 12;
 printf("RESULT requests=%u source_calls=%llu switches=%u denied=%u failures=%u\n",requests,
  data.observations[0].calls+data.observations[1].calls+data.observations[2].calls,switches,denied,failures);
#ifdef RT_VM_EFFECTS
 printf("EFFECTS rollbacks=%u removals=%u reactivations=%u refused_removals=%u failures=%u\n",rollbacks,removals,reactivations,refused_removals,failures);
#endif
#ifdef RT_VM_ARRIVALS
 printf("ARRIVALS accepted=%u delivered=%u duplicates_refused=%u stale_completions=%u stale_scans=%u held=%u failures=%u\n",accepted,delivered,duplicate_refusals,stale_completions,stale_scans,held_arrivals,failures);
#ifdef RT_VM_DISPATCH_TEST
 printf("DISPATCH stale_refused=%u wrong_operations=%u failures=%u\n",stale_dispatches,wrong_dispatches,failures);
#endif
#endif
 if(object)bpf_object__close(object);return failures?13:0;
}
