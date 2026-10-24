/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sched.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <new>
#include <llvm/Support/FormatVariadic.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <fstream>
#include <stdexcept>
#include "../../experiments/rt-live/task_views_client.h"
#include "native_btf.h"
#include "source_compatibility.h"

static void require(bool condition,const char *message){if(!condition)throw std::runtime_error(message);}
static uint64_t now(){timespec t{};clock_gettime(CLOCK_MONOTONIC_RAW,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static void pin(unsigned cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);require(!sched_setaffinity(0,sizeof(set),&set),"pin CPU");}
struct Shared {alignas(64) uint64_t blocks=0;alignas(64) int stop=0,ready=0;};
static uint64_t block(uint64_t value){for(unsigned i=0;i<4096;++i)value=(value^(value>>11))*0x2545f4914f6cdd1dULL+i;asm volatile("" : "+r"(value));return value;}
static int select(bpf_object *manager,int view){return rt_task_view_select(manager,view);}
static void phase(bpf_object *manager,int view,Shared *shared,unsigned round,const char *name,unsigned iterations){
 auto selection=now();require(!select(manager,view),"select/restore syscall table");selection=now()-selection;
 rusage before{},after{};getrusage(RUSAGE_SELF,&before);auto peer=__atomic_load_n(&shared->blocks,__ATOMIC_ACQUIRE),begin=now();
 uint64_t value=17;unsigned errors=0;
 for(unsigned i=0;i<iterations;++i){value=block(value);errors+=syscall(SYS_sched_yield)!=0;}
 auto elapsed=now()-begin,progress=__atomic_load_n(&shared->blocks,__ATOMIC_ACQUIRE)-peer;getrusage(RUSAGE_SELF,&after);
 printf("phase,%u,%s,%llu,%llu,%ld,%ld,%llu,%llu,%u,%u\n",round,name,(unsigned long long)elapsed,(unsigned long long)selection,
  after.ru_nvcsw-before.ru_nvcsw,after.ru_nivcsw-before.ru_nivcsw,(unsigned long long)progress,(unsigned long long)value,errors,iterations);fflush(stdout);
 require(!errors,"sched_yield result");
}

int main(int argc,char **argv){
 try{
  require(argc==3,"rounds iterations required");unsigned rounds=atoi(argv[1]),iterations=atoi(argv[2]);pin(1);
  auto *manager=bpf_object__open_file("/manager.o",nullptr);require(!libbpf_get_error(manager),"open manager");
  auto *control=bpf_object__find_program_by_name(manager,"task_control");require(control,"manager entry");bpf_program__set_flags(control,BPF_F_SLEEPABLE);require(!bpf_object__load(manager),"load manager");
  RtSourceCompatibility compatibility;
  auto old=RtSourceCompatibility::read("/original.json"),candidate=RtSourceCompatibility::read("/policy.json"),bad=RtSourceCompatibility::read("/write.json"),extension=RtSourceCompatibility::read("/declaration.json");
  compatibility.baseline({"__x64_sys_sched_yield",old});std::string reason;unsigned compared=0;
  puts("kind,round,phase,elapsed_ns,select_ns,voluntary,involuntary,peer_blocks,checksum,result,iterations");
  auto check=[&](const char *name,const llvm::json::Value &effects,const llvm::json::Value &declaration,RtSourceCompatibility::Domain domain,bool allowed){
   int error=compatibility.check({{"__x64_sys_sched_yield",effects,declaration}},reason,compared,domain);
   printf("preflight,0,%s,0,0,0,0,0,0,%d,0\n",name,error);fflush(stdout);require((error==0)==allowed,"source effects preflight");return error;
  };
  check("undeclared",candidate,nullptr,RtSourceCompatibility::Domain::ClosedSyscall,false);
  check("internal_function",candidate,extension,RtSourceCompatibility::Domain::Function,false);
  check("global_write",bad,extension,RtSourceCompatibility::Domain::ClosedSyscall,false);
  check("declared_empty_syscall",candidate,extension,RtSourceCompatibility::Domain::ClosedSyscall,true);
  auto *native=btf__load_vmlinux_btf();require(!libbpf_get_error(native),"native BTF");int descriptor=-1;
  auto *types=rt_module_btf_open("rt_yield_policy",native,&descriptor);require(types,"module BTF");
  std::ifstream manifest("/functions.tsv");std::string source,target,other;require(bool(manifest>>source>>target>>other)&&source=="__x64_sys_sched_yield","one syscall source");
  std::string extra;require(!(manifest>>extra),"one changed function required");
  int original=btf__find_by_name_kind(native,source.c_str(),BTF_KIND_FUNC),replacement=btf__find_by_name_kind(types,target.c_str(),BTF_KIND_FUNC);
  require(original>0&&replacement>0,"native source/export types");
  rt_task_request request{};request.operation=9;request.count=1;request.generation=1;request.descriptor=descriptor;request.native_sources[0]={unsigned(original),unsigned(replacement)};
  int provider=rt_task_view_request(manager,&request);require(provider>=0,"native provider");request={};request.operation=8;request.generation=1;request.descriptor=provider;
  int view=rt_task_view_request(manager,&request);require(view>=0,"actual syscall-table import");close(provider);close(descriptor);btf__free(types);btf__free(native);
  compatibility.published({{"__x64_sys_sched_yield",candidate,extension}});
  auto receipt=ebpfos::effects::closedSyscallNoEffects(old,candidate,extension);receipt["kernel_slot_validated"]=true;
  std::ofstream("/output/effects.json")<<llvm::formatv("{0}",llvm::json::Value(std::move(receipt))).str();
  printf("binding,0,one_changed_syscall,0,0,0,0,0,0,0,1\n");fflush(stdout);
  errno=0;int removal=syscall(SYS_delete_module,"rt_yield_policy",O_NONBLOCK);require(removal<0&&errno==EWOULDBLOCK,"module lease while view open");
  void *memory=mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);require(memory!=MAP_FAILED,"shared workload counters");auto *shared=new(memory) Shared;
  pid_t peer=fork();require(peer>=0,"fork peer");
  if(!peer){pin(0);close(view);uint64_t value=23,count=0;__atomic_store_n(&shared->ready,1,__ATOMIC_RELEASE);
   while(!__atomic_load_n(&shared->stop,__ATOMIC_ACQUIRE)){value=block(value);__atomic_store_n(&shared->blocks,++count,__ATOMIC_RELEASE);}asm volatile(""::"r"(value));_exit(0);}
  auto deadline=now()+5000000000ULL;while(!__atomic_load_n(&shared->ready,__ATOMIC_ACQUIRE)&&now()<deadline)usleep(1000);require(shared->ready,"peer ready");
  pid_t worker=fork();require(worker>=0,"fork selected worker");
  if(!worker){pin(0);
   for(unsigned round=0;round<rounds;++round){
    if(!(round&1))phase(manager,-1,shared,round,"native",iterations);
    phase(manager,view,shared,round,"private",iterations);
    phase(manager,-1,shared,round,"restored",iterations);
    if(round&1)phase(manager,-1,shared,round,"native",iterations);
   }
   require(!select(manager,-1),"worker final restoration");fflush(stdout);_exit(0);}
  int status=0;require(waitpid(worker,&status,0)==worker&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"selected worker");
  __atomic_store_n(&shared->stop,1,__ATOMIC_RELEASE);require(waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"global peer");
  printf("peer,0,global,0,0,0,0,%llu,0,0,0\n",(unsigned long long)shared->blocks);munmap(shared,sizeof(Shared));
  close(view);int error=-1;unsigned attempts=0;deadline=now()+5000000000ULL;
  do{++attempts;errno=0;error=syscall(SYS_delete_module,"rt_yield_policy",O_NONBLOCK);if(!error)break;require(errno==EWOULDBLOCK,"module retirement errno");usleep(25000);}while(now()<deadline);
  printf("retirement,0,module,0,0,0,0,0,0,%d,%u\n",error,attempts);fflush(stdout);require(!error,"module retired after views/tasks drain");
  bpf_object__close(manager);return 0;
 }catch(const std::exception &error){fprintf(stderr,"%s\n",error.what());return 1;}
}
