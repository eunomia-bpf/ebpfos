// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sched.h>
#include <string>
#include <vector>
#include "fixture.h"
extern "C" int native_scaling_entry(const request *);
extern "C" struct scaling_data native_scaling_data;
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 bool negative=!strcmp(argv[1],"null");
 bool compiled=negative || !strcmp(argv[1],"compiled");
 if(!compiled && strcmp(argv[1],"native"))return 2;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);
 if(sched_setaffinity(0,sizeof(cpus),&cpus))return 3;
 std::ofstream times("/output/timings.csv");
 times<<"copy,entries,held,trial,phase,elapsed_ns\n";
 std::ofstream admission("/output/admission.csv");
 admission<<"copy,load_rc,instructions,jit_bytes,map_bytes\n";
 puts("copy,entries,held,trial,phase,result,generation,closed,holders,remaining,blockers,finished,scan_error,errors");
 unsigned failures=0,observations=0;
 for(unsigned copy=0;copy<(negative?1U:3U);++copy){
  bpf_object *object=nullptr;int fd=-1,map=-1;unsigned key=0;
  struct scaling_data data={};
  if(compiled){
   bpf_object_open_opts options={};options.sz=sizeof(options);
   object=bpf_object__open_file(negative?"/null.o":"/scaling.o",&options);
   if(libbpf_get_error(object))return 4;
   auto *entry=bpf_object__find_program_by_name(object,"scaling_entry");
   if(!entry)return 4;
   std::vector<char> log(64<<20);
   bpf_program__set_log_level(entry,2);bpf_program__set_log_buf(entry,log.data(),log.size());
   int error=bpf_object__load(object);
   std::ofstream("/output/verifier-"+std::to_string(copy)+".log")<<log.data();
   bpf_program__set_log_buf(entry,nullptr,0);
   if(error){
    admission<<copy<<','<<error<<",0,0,0\n";
    if(negative && strstr(log.data(),"expected to be non-NULL")){bpf_object__close(object);return 0;}
    bpf_object__close(object);return 5;
   }
   if(negative){bpf_object__close(object);return 8;}
   fd=bpf_program__fd(entry);
   bpf_map *candidate;
   bpf_object__for_each_map(candidate,object)
    if(strstr(bpf_map__name(candidate),".bss") && bpf_map__value_size(candidate)==sizeof(data))map=bpf_map__fd(candidate);
   if(map<0)return 6;
   bpf_prog_info info={};unsigned size=sizeof(info);
   if(bpf_prog_get_info_by_fd(fd,&info,&size))return 6;
   admission<<copy<<",0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(data)<<'\n';
  }
  auto invoke=[&](unsigned op,unsigned n){
   request r={op,n};
   int result;
   if(compiled){
    bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&r;run.ctx_size_in=sizeof(r);
    if(bpf_prog_test_run_opts(fd,&run))return -1000;
    result=(int)run.retval;
    if(bpf_map_lookup_elem(map,&key,&data))return -1001;
   }else{result=native_scaling_entry(&r);data=native_scaling_data;}
   return result;
  };
  for(unsigned position=0;position<3;++position){
   unsigned counts[]={8,32,128};unsigned n=counts[(position+copy)%3];
   for(unsigned held=0;held<2;++held){
    for(unsigned trial=0;trial<111;++trial){
     unsigned errors=0;unsigned expected_closed=0,expected_holders=0,expected_incarnation=0;
     unsigned long long expected_generation=0;
     auto phase=[&](const char *name,unsigned op,int expected){
      int result=invoke(op,n);errors+=result!=expected || data.result!=expected;
      unsigned closed=0,holders=0;
      for(unsigned i=0;i<ENTRY_MAX;++i){
       auto &b=data.bindings[i];auto &s=data.slots[i];
       bool affected=i<n;
       errors+=b.code_version!=ENTRY_VERSION || b.incarnation!=0;
       errors+=b.closed!=(affected && expected_closed);
       errors+=s.record.holders!=(affected && expected_holders?EBPFOS_PENDING_ENTRY:0);
       errors+=s.record.code_version!=(affected && expected_holders?ENTRY_VERSION:0);
       errors+=s.incarnation!=(affected?expected_incarnation:0);
       errors+=s.record.kind!=(affected && expected_incarnation?EBPFOS_TASK_SEGMENT:0);
       closed+=b.closed!=0;holders+=s.record.holders!=0;
      }
      errors+=data.inventory.generation!=expected_generation;
      if(op==SCAN)errors+=data.scan.remaining!=0 || data.scan.blockers!=(expected_holders?n:0) ||
                         !data.scan.finished || data.scan.error || data.scan.inventory_generation!=expected_generation;
      if(trial>=10){
       printf("%u,%u,%u,%u,%s,%d,%llu,%u,%u,%llu,%llu,%u,%d,%u\n",copy,n,held,trial-10,name,result,
        data.inventory.generation,closed,holders,data.scan.remaining,data.scan.blockers,data.scan.finished,data.scan.error,errors);
       times<<copy<<','<<n<<','<<held<<','<<trial-10<<','<<name<<','<<data.elapsed_ns<<'\n';++observations;
      }
     };
     phase("setup",SETUP,0);
     phase("empty",EMPTY,0);
     if(held){expected_incarnation=1;expected_holders=1;expected_generation+=2*n;phase("reserve",RESERVE,0);}
     expected_closed=1;expected_generation+=2*n;phase("close",CLOSE,0);
     phase(held?"busy_scan":"idle_scan",SCAN,held?-16:0);
     // All bindings are closed. A late reservation must change no slot.
     phase("late_refused",RESERVE,-11);
     if(held){expected_holders=0;expected_generation+=2*n;phase("complete",COMPLETE,0);phase("drained_scan",SCAN,0);}
     expected_closed=0;expected_generation+=2*n;phase("reopen",REOPEN,0);
     failures+=errors;
    }
   }
  }
  if(object)bpf_object__close(object);
 }
 std::ofstream("/output/verdict.csv")<<"observations,errors\n"<<observations<<','<<failures<<'\n';
 return failures?7:0;
}
