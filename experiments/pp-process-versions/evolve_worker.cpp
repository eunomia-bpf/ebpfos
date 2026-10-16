// SPDX-License-Identifier: GPL-2.0-only
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <pthread.h>
#include <atomic>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_view_process.h"
#include "../rt-live/function_view_evolve_client.h"
static rt_function_view_process owner=RT_FUNCTION_VIEW_PROCESS_INITIALIZER(PP_PROCESS_VIEW_FD);
static bpf_object *manager;
static unsigned group,mode,round_number,memory_id,scheduler_id;
static int device,views[4];
static pthread_barrier_t phase;
static std::atomic<unsigned> stage,reader_stop,reader_windows,reader_allowed;
static unsigned char *maps[2][2];
static void fail(int line)
{printf("evolve-error,%u,%u,%u,%d,%d\n",group,mode,round_number,line,errno);_exit(100);}
#define CHECK(value) do{if(!(value))fail(__LINE__);}while(0)
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static int expected(unsigned version,unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-EINVAL:0;}
static void barrier()
{int result=pthread_barrier_wait(&phase);CHECK(!result||result==PTHREAD_BARRIER_SERIAL_THREAD);}
static int rebind(void *)
{return ioctl(device,PP_FILE_REBIND);}
static int generation()
{
 std::ifstream input("/proc/thread-self/fdinfo/127");std::string line;unsigned value;
 while(std::getline(input,line))if(sscanf(line.c_str(),"generation: %u",&value)==1)return value;
 return -1;
}
static unsigned export_program(unsigned native)
{
 std::ifstream input("/proc/thread-self/fdinfo/127");std::string line;unsigned id,program;
 while(std::getline(input,line))if(sscanf(line.c_str(),"function: %u %u",&id,&program)==2&&id==native)return program;
 return 0;
}
static unsigned char *mapping(unsigned shared,unsigned kind)
{
 unsigned long length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(nullptr,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(reservation!=MAP_FAILED);
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;if(kind)start+=61440;
 int file=open("/file-store/evolve-policy",O_RDWR);CHECK(file>=0);
 auto *p=(unsigned char*)mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,
  (shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);close(file);CHECK(p!=MAP_FAILED);
 if(start>(unsigned long)reservation)CHECK(!munmap(reservation,start-(unsigned long)reservation));
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;
 if(end<limit)CHECK(!munmap((void*)end,limit-end));
 pp_file_bind request={start,PP_ALIGNED_LENGTH};CHECK(!ioctl(device,PP_FILE_BIND,&request));return p;
}
static void *writer(void *argument)
{
 unsigned thread=(unsigned)(unsigned long)argument;
 unsigned desired=1+(round_number+group)%2;
 rt_function_view_import import=thread?
  rt_function_view_import{unsigned(scheduler_id?views[3]:PP_PROCESS_VIEW_FD),scheduler_id?scheduler_id:memory_id}:
  rt_function_view_import{unsigned(views[desired]),memory_id};
 unsigned generation_number=100+round_number*2+thread;
 int prepared=-1;
 if(!mode){
  rt_function_view_composition request={};request.base=PP_PROCESS_VIEW_FD;
  request.imports[0]=import;request.import_bytes=sizeof(import);request.generation=generation_number;
  /* Both derive from denial before either selects. The request map itself
   * must still be serialized, independently of the stale-base mistake. */
  if(thread)while(stage.load()!=1)sched_yield();
  CHECK(!rt_function_view_compose(manager,&request)&&request.result>=0);prepared=request.result;
  if(!thread)stage.store(1);
 }
 barrier();
 if(mode)CHECK(rt_function_view_evolve(&owner,manager,&import,1,generation_number,rebind,nullptr)>=0);
 else if(!thread){CHECK(rt_function_view_update(&owner,prepared,rebind,nullptr)>=0);stage.store(2);}
 else{while(stage.load()!=2)sched_yield();CHECK(rt_function_view_update(&owner,prepared,rebind,nullptr)>=0);}
 if(prepared>=0)close(prepared);
 return nullptr;
}
static void *reader(void *)
{
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 unsigned allowed=0,denied=0;
 while(!reader_stop.load()){
  pp_file_measure sample={};sample.address=(unsigned long)maps[1][1];
  CHECK(!ioctl(device,PP_FILE_MEASURE,&sample)&&sample.result.calls==1024);
  CHECK(sample.result.sum==0||sample.result.sum==-EINVAL*1024);
  if(sample.result.sum)denied++;else{allowed++;reader_allowed.fetch_add(1);}
  reader_windows.fetch_add(1);usleep(100);
 }
 printf("evolve-reader,%u,%u,%u,%u,%u,0\n",group,mode,round_number,allowed,denied);return nullptr;
}
static void observe(unsigned version,unsigned fresh)
{
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  auto *p=fresh?mapping(shared,kind):maps[shared][kind];unsigned long address=(unsigned long)p+4096;
  unsigned windows=fresh?1:32;
  for(unsigned window=0;window<windows;window++){
   pp_file_measure sample={};sample.address=(unsigned long)p;
   CHECK(!ioctl(device,PP_FILE_MEASURE,&sample)&&sample.result.calls==1024&&sample.result.sum==1024*expected(version,shared,address));
   printf("evolve-cost,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,mode,round_number,version,fresh,shared,kind,window,address,
    (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
  int actual=rc==-1&&error==EINVAL?-EINVAL:rc==0?0:1;CHECK(actual==expected(version,shared,address));
  if(!actual)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
  int file=open("/file-store/evolve-policy",O_RDWR);CHECK(file>=0);
  auto *alias=(unsigned char*)mmap(nullptr,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);CHECK(alias!=MAP_FAILED);
  unsigned long byte=1048576+8*group;CHECK(!p[byte]&&!alias[byte]);p[byte]=0x90+group;
  CHECK(p[byte]==0x90+group&&alias[byte]==(shared?0x90+group:0));p[byte]=0;
  CHECK(!p[byte]&&!alias[byte]&&!munmap(alias,PP_ALIGNED_LENGTH));
  printf("evolve-policy,%u,%u,%u,%u,%u,%u,%u,%lu,%d,1\n",group,mode,round_number,version,fresh,shared,kind,address,actual);
  if(fresh)CHECK(!munmap(p,PP_ALIGNED_LENGTH));
 }
}
static unsigned callbacks;
static int reject_apply(void *)
{callbacks++;errno=EIO;return -1;}
static int counted_apply(void *)
{callbacks++;return rebind(nullptr);}
static void refusals(unsigned version)
{
 for(unsigned test=0;test<4;test++){
  rt_function_view_import imports[2]={{unsigned(test==0?-1:views[version]),test==1?0:memory_id},{unsigned(views[version]),memory_id}};
  unsigned count=test==2?2:1;
  int before=generation(),flags=test%2?FD_CLOEXEC:0;CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
  callbacks=0;errno=0;
  int result=rt_function_view_evolve(&owner,manager,imports,count,999,test==3?reject_apply:counted_apply,nullptr),error=errno;
  CHECK(result==-1&&error==(test==0?EBADF:test==1?ENOENT:test==2?ENOTUNIQ:EIO)&&callbacks==unsigned(test==3));
  CHECK(generation()==before&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==flags);
  printf("evolve-refusal,%u,%u,%u,%d,%u,%d,%d,1\n",group,test,version,error,callbacks,flags,before);
  /* Retained objects use new unsplit boundaries; new objects bind the restored
   * selector. Neither observation reuses an earlier successful split. */
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
   unsigned long address=(unsigned long)maps[shared][kind]+4096+(test+1)*131072;
   errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
   int actual=rc==-1&&error==EINVAL?-EINVAL:rc==0?0:1;CHECK(actual==expected(version,shared,address));
   if(!actual)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
   printf("evolve-retained,%u,%u,%u,%u,%u,%lu,%d,1\n",group,test,version,shared,kind,address,actual);
  }
  observe(version,test+1);
 }
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,0));
}
int main(int argc,char **argv)
{
 if(argc!=11)return 2;alarm(60);setvbuf(stdout,nullptr,_IOLBF,0);
 group=atoi(argv[1]);device=atoi(argv[2]);for(unsigned i=0;i<4;i++)views[i]=atoi(argv[3+i]);
 memory_id=atoi(argv[7]);scheduler_id=atoi(argv[8]);int input=atoi(argv[9]),output=atoi(argv[10]);
 CHECK(rt_function_view_enter_private(views[0],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2+group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 static char log[1<<20];
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 manager=bpf_object__open_file("/compose-manager.o",&options);CHECK(!libbpf_get_error(manager));
 bpf_program *program;bpf_object__for_each_program(program,manager)bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 CHECK(!bpf_object__load(manager));std::ofstream("/output/evolve-manager-"+std::to_string(group)+".verifier")<<log;
 bpf_prog_info info={};unsigned size=sizeof(info);CHECK(!bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(manager,nullptr)),&info,&size));
 printf("evolve-identity,%u,%d,%d,%d,%d,%u,%u,%u,%u\n",group,getpid(),getppid(),getpgrp(),getuid(),scheduler_id,info.id,info.verified_insns,info.nr_func_info);
 for(mode=0;mode<2;mode++)for(round_number=0;round_number<4;round_number++){
  CHECK(rt_function_view_update(&owner,views[0],rebind,nullptr)>=0);
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)maps[shared][kind]=mapping(shared,kind);
  CHECK(token(output,'a',true)&&token(input,'b',false));
  stage.store(0);reader_stop.store(0);reader_windows.store(0);reader_allowed.store(0);CHECK(!pthread_barrier_init(&phase,nullptr,3));
  pthread_t writers[2],reading;CHECK(!pthread_create(&reading,nullptr,reader,nullptr));
  while(!reader_windows.load())sched_yield();
  for(unsigned thread=0;thread<2;thread++)CHECK(!pthread_create(&writers[thread],nullptr,writer,(void*)(unsigned long)thread));
  barrier();for(auto thread:writers)CHECK(!pthread_join(thread,nullptr));
  /* The first window precedes publication. Require the separate-CPU reader
   * to see the final allowed policy too, rather than stopping before its
   * next scheduled window and reporting only old-version observations. */
  if(mode)while(!reader_allowed.load())sched_yield();
  reader_stop.store(1);CHECK(!pthread_join(reading,nullptr)&&!pthread_barrier_destroy(&phase));
  unsigned desired=1+(round_number+group)%2,effective=mode?desired:0;
  printf("evolve-selection,%u,%u,%u,%u,%u,%d,%u,%u\n",group,mode,round_number,desired,effective,generation(),export_program(memory_id),export_program(scheduler_id));
  observe(effective,0);
  if(mode&&round_number==3)refusals(effective);
  CHECK(token(output,'c',true)&&token(input,'d',false));
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)CHECK(!munmap(maps[shared][kind],PP_ALIGNED_LENGTH));
 }
 bpf_object__close(manager);CHECK(!pthread_mutex_destroy(&owner.update_lock));
 printf("evolve-worker,%u,%d,0\n",group,getpid());return 0;
}
