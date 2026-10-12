// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap preparation and observations; compiled C performs program load/close.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <fcntl.h>
#include <vector>
#include <unistd.h>
#include <sys/syscall.h>
#include "load_fixture.h"
#include "pcpu_types.h"
extern "C" int native_load_manager(const rt_load_request *);
extern "C" struct rt_load_data native_load_data;
extern "C" void v1_pcpu_block_update(pcpu_block_md *,int,int);
extern "C" long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size)
{ int result=syscall(__NR_bpf,cmd,attr,size);return result<0?-errno:result; }
extern "C" long ebpfos_test_sys_close(unsigned fd)
{ return close(fd)?-errno:0; }
struct rt_pcpu_call { pcpu_block_md block;unsigned start,end; };
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 bpf_object *loader=nullptr;int manager=-1,map=-1;unsigned map_size=0,offset=0,key=0,failures=0,loads=0,refusals=0,log_refusals=0,calls=0;
 struct rt_load_data data={};std::vector<unsigned char> memory;std::vector<char> child_log(8192);
 if(compiled){loader=bpf_object__open_file("/loader.o",nullptr);if(libbpf_get_error(loader))return 3;
  auto *program=bpf_object__find_program_by_name(loader,"rt_load_manager");if(!program)return 3;
  std::vector<char> log(8<<20);bpf_program__set_log_level(program,4);bpf_program__set_log_buf(program,log.data(),log.size());
  int error=bpf_object__load(loader);std::ofstream("/output/loader-admission.csv")<<"error\n"<<error<<'\n';std::ofstream("/output/loader-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)return 4;
  manager=bpf_program__fd(program);bpf_map *candidate;bpf_object__for_each_map(candidate,loader)if(strstr(bpf_map__name(candidate),".bss")){map=bpf_map__fd(candidate);map_size=bpf_map__value_size(candidate);}
  if(map<0)return 5;auto *btf=bpf_object__btf(loader);int id=btf__find_by_name_kind(btf,".bss",BTF_KIND_DATASEC);if(id<0)return 5;
  auto *type=btf__type_by_id(btf,id);bool found=false;
  for(unsigned i=0;i<btf_vlen(type);++i){auto &info=btf_var_secinfos(type)[i];auto *variable=btf__type_by_id(btf,info.type);
   if(!strcmp(btf__name_by_offset(btf,variable->name_off),"rt_load_data")){if(info.size!=sizeof(data))return 5;offset=info.offset;found=true;}}
  if(!found || offset+sizeof(data)>map_size)return 5;memory.resize(map_size);
 }
 auto write=[&](){if(!compiled){native_load_data=data;return true;}memcpy(memory.data()+offset,&data,sizeof(data));return !bpf_map_update_elem(map,&key,memory.data(),BPF_ANY);};
 auto read=[&](){if(!compiled){data=native_load_data;return true;}if(bpf_map_lookup_elem(map,&key,memory.data()))return false;memcpy(&data,memory.data()+offset,sizeof(data));return true;};
 auto invoke=[&](unsigned operation,unsigned fd=0){rt_load_request request={operation,fd};if(!compiled)return native_load_manager(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager,&run))return -10000;return (int)run.retval;};
 std::ofstream metadata("/output/loaded.csv");metadata<<"trial,program_id,btf_id,instructions,jit_bytes,functions\n";
 std::ofstream timings("/output/timings.csv");timings<<"trial,load_ns\n";
 printf("iteration,trial,scan,scan_start,contig,contig_start,left,right,first,bits\n");
 pcpu_block_md state={};state.first_free=128;state.nr_bits=128;int current=-1;unsigned current_id=0,retained=0;
 auto check_current=[&](){if(current<0)return; bpf_prog_info previous={};unsigned size=sizeof(previous);
  int checked=bpf_prog_get_info_by_fd(current,&previous,&size);
  if(checked || previous.id!=current_id)fprintf(stderr,"retained fd %d rc %d id %u expected %u\n",current,checked,previous.id,current_id);
  failures+=checked!=0 || previous.id!=current_id;++retained;};
 for(unsigned trial=0;trial<8;++trial){
  // Native preparation creates BTF/map references and resolves ordinary calls,
  // but never loads this component's programs.
  bpf_object *component=bpf_object__open_file("/component.o",nullptr);if(libbpf_get_error(component))return 6;
  if(bpf_object__prepare(component))return 6;auto *program=bpf_object__find_program_by_name(component,"rt_pcpu_loaded");if(!program)return 6;
  data={};data.description={(unsigned)bpf_program__type(program),bpf_program__flags(program),(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(component)),bpf_program__func_info_cnt(program),(unsigned)child_log.size(),4,(unsigned long long)child_log.data()};
  // libbpf applies SEC("syscall")'s sleepable context in its load callback;
  // the public explicit-flags accessor alone does not include that callback.
  if(data.description.type==BPF_PROG_TYPE_SYSCALL)data.description.flags|=BPF_F_SLEEPABLE;
  if(data.description.instructions>1024 || data.description.functions>32)return 7;
  memcpy(data.instructions,bpf_program__insns(program),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(program),data.description.functions*sizeof(bpf_func_info));
  // A failed candidate cannot replace the current code reference.
  unsigned good_btf=data.description.btf_fd;data.description.btf_fd=~0U;if(!write())return 8;
  int failed=invoke(0);failures+=failed!=-9;refusals+=failed==-9;if(!read())return 8;
  check_current();
  // The diagnostic buffer must remain in userspace. A bad user address must
  // fail rather than loading a candidate or replacing the live reference.
  data.description.btf_fd=good_btf;auto good_log=data.description.log_user_address;
  data.description.log_user_address=1;if(!write())return 8;
  failed=invoke(0);failures+=failed!=-14;log_refusals+=failed==-14;if(!read())return 8;check_current();
  data.description.log_user_address=good_log;memset(child_log.data(),0,child_log.size());if(!write())return 8;
  auto started=std::chrono::steady_clock::now();int fd=invoke(0);
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  if(!read())return 8;std::ofstream("/output/loaded-"+std::to_string(trial)+"-verifier.log")<<child_log.data();
  if(fd<0){fprintf(stderr,"load trial %u failed %d\n",trial,fd);return 9;}++loads;
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 10;
  metadata<<trial<<','<<info.id<<','<<info.btf_id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_func_info<<'\n';timings<<trial<<','<<elapsed<<'\n';
  if(info.xlated_prog_len/8!=data.description.instructions || info.nr_func_info!=data.description.functions)
   fprintf(stderr,"shape trial %u instructions %u/%u functions %u/%u\n",trial,info.xlated_prog_len/8,data.description.instructions,info.nr_func_info,data.description.functions);
  failures+=info.xlated_prog_len/8!=data.description.instructions || info.nr_func_info!=data.description.functions;
  if(current>=0){failures+=info.id==current_id;failures+=invoke(1,current)!=0;
   errno=0;int checked=fcntl(current,F_GETFD),error=errno;
   if(checked>=0 || error!=EBADF)fprintf(stderr,"retired trial %u fd %d rc %d errno %d\n",trial,current,checked,error);
   failures+=checked>=0 || error!=EBADF;}
  current=fd;current_id=info.id;
  for(unsigned request=0;request<16;++request){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+request+1)return 11;
   rt_pcpu_call call={state,(seed%8)*16,(seed%8)*16+8+seed%8};
   if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&call;run.ctx_size_in=sizeof(call);if(bpf_prog_test_run_opts(fd,&run) || run.retval)return 11;}
   else v1_pcpu_block_update(&call.block,call.start,call.end);
   state=call.block;++calls;
   printf("%u,%u,%d,%d,%d,%d,%d,%d,%d,%d\n",iteration,trial,state.scan_hint,state.scan_hint_start,state.contig_hint,state.contig_hint_start,state.left_free,state.right_free,state.first_free,state.nr_bits);
   std::ofstream("/ack")<<iteration;
  }
  bpf_object__close(component);
 }
 failures+=invoke(1,current)!=0;
 errno=0;int closed=fcntl(current,F_GETFD);failures+=closed>=0 || errno!=EBADF;
 std::ofstream("/output/verdict.csv")<<"loads,refused_btf,refused_logs,source_calls,retained_old_references,closed_references,failures\n"<<loads<<','<<refusals<<','<<log_refusals<<','<<calls<<','<<retained<<','<<loads<<','<<failures<<'\n';
 if(loader)bpf_object__close(loader);return failures?12:0;
}
