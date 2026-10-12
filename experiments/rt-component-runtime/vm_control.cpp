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
  std::vector<std::vector<char>> logs(count,std::vector<char>(8<<20));unsigned n=0;
  bpf_object__for_each_program(program,object){bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,logs[n++].data(),8<<20);}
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
 struct rt_vm_data initial={};initial.binding.code_version=41;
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
  auto &out=data.observations[2];failures+=out.total || out.exec || out.stack || out.data || out.first!=out.second || out.calls!=2*(requests+1);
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
  auto started=std::chrono::steady_clock::now();control(0,0);control(0,1);a.join();b.join();
  failures+=result0 || result1;failures+=control(7)!=-16; // retained busy scan must refuse after completion
  failures+=control(1)!=0;int publication=control(7);failures+=publication!=0;
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  for(unsigned slot=0;slot<2;++slot){observe("published",slot,publication);auto &out=data.observations[slot];
   failures+=out.first!=old-40 || out.second!=old-40 || out.total || out.exec || out.stack || out.data;
   failures+=data.binding.code_version!=41+target || data.binding.closed || data.slots[slot].record.holders;}
  printf("TIMING switch=%u release_to_publication_ns=%lld\n",switches,(long long)elapsed);++switches;
 }
 if(!requests || requests%16)return 12;
 printf("RESULT requests=%u source_calls=%llu switches=%u denied=%u failures=%u\n",requests,
  data.observations[0].calls+data.observations[1].calls+data.observations[2].calls,switches,denied,failures);
 if(object)bpf_object__close(object);return failures?13:0;
}
