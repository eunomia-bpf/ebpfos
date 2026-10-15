// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/resource.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"
static void need(bool b,const char *s){if(!b){perror(s);exit(2);}}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
struct member {unsigned id,category,offset;const char *name;};
int main(int argc,char **argv){need(argc==2,"arm");bool native=!strcmp(argv[1],"native");cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"pin CPU0");need(clock_name()=="tsc","TSC before");int fd=open("/dev/px2-task-cost",O_RDWR);need(fd>=0,"carrier device");
 FILE *negatives=fopen("/output/negative.csv","w");fputs("id,load_rc\n",negatives);
 if(!native)for(auto uid:{"4709","4421","4358","4740","4927"}){std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;auto *object=bpf_object__open_file(("/"+std::string(uid)+"-short-trusted-null.o").c_str(),&opts);need(!libbpf_get_error(object),"NULL control open");int rc=bpf_object__load(object);std::ofstream("/output/"+std::string(uid)+"-null.verifier")<<log.data();fprintf(negatives,"%s,%d\n",uid,rc);fflush(negatives);need(rc<0,"NULL caller must fail checked trusted precondition");bpf_object__close(object);}
 fclose(negatives);
 FILE *samples=fopen("/output/samples.csv","w"),*loads=fopen("/output/admission.csv","w"),*bindings=fopen("/output/bindings.csv","w");fputs("id,mode,copy,nice,direct_native,repetitions,trial,tsc_ticks,result,input_before,input_after,offset\n",samples);fputs("id,mode,copy,rc,slots,verified,jit_bytes,functions,body_jit_bytes\n",loads);fputs("id,mode,copy,index,patch_ticks,tsc_khz,root_refused\n",bindings);
 std::vector<bpf_object *> retained;
 const member members[]={{4709,1,108,"task_prio"},{4421,1,44,"task_can_attach"},{4358,2,104,"sched_task_on_rq"},{4740,3,20,"select_task_rq_idle"},{4927,3,20,"select_task_rq_stop"}};
 for(auto member:members)for(auto mode:native?std::vector<std::string>{"native"}:std::vector<std::string>{"base","trusted-guard","trusted"})for(unsigned copy=0;copy<3;copy++){
  binding bound={};bound.fd=-1;bound.id=member.id;bound.category=member.category;bound.offset=member.offset;bpf_object *object=nullptr;
  if(!native){std::string stem=std::to_string(member.id)+"-short-"+mode,label=stem+"-"+std::to_string(copy);std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;object=bpf_object__open_file(("/"+stem+".o").c_str(),&opts);need(!libbpf_get_error(object),"open");bpf_map *map;bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))need(!bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE),"map flags");int rc=bpf_object__load(object);std::ofstream("/output/"+label+".verifier")<<log.data();if(rc){fprintf(loads,"%u,%s,%u,%d,0,0,0,0,0\n",member.id,mode.c_str(),copy,rc);fflush(loads);bpf_object__close(object);continue;}
   bound.fd=bpf_program__fd(bpf_object__next_program(object,nullptr));bpf_prog_info counts={};unsigned size=sizeof(counts);need(!bpf_obj_get_info_by_fd(bound.fd,&counts,&size),"counts");need(counts.btf_id&&counts.nr_func_info==2,"root and independent body BTF");
   std::vector<bpf_func_info> functions(counts.nr_func_info);std::vector<unsigned> lengths(counts.nr_jited_func_lens);std::vector<char> bytes(counts.jited_prog_len);bpf_prog_info info={};info.nr_func_info=functions.size();info.func_info=(U64)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=bytes.size();info.jited_prog_insns=(U64)bytes.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(bound.fd,&info,&size),"JIT and BTF");bound.index=1;
   auto *t=btf__type_by_id(bpf_object__btf(object),functions[1].type_id);need(t&&btf_is_func(t)&&btf_vlen(t)==BTF_FUNC_GLOBAL,"independent GLOBAL body");std::ofstream("/output/"+label+".jit",std::ios::binary).write(bytes.data(),bytes.size());unsigned start=lengths[0];std::ofstream("/output/"+label+".body",std::ios::binary).write(bytes.data()+start,lengths[1]);fprintf(loads,"%u,%s,%u,0,%u,%u,%u,%u,%u\n",member.id,mode.c_str(),copy,counts.xlated_prog_len/8,counts.verified_insns,counts.jited_prog_len,counts.nr_func_info,lengths[1]);fflush(loads);
   binding bad=bound;bad.index=0;need(ioctl(fd,TASK_BIND,&bad)==-1&&errno==EINVAL,"context root refuses direct body ABI");
  }
  need(!ioctl(fd,TASK_BIND,&bound),"direct binding");fprintf(bindings,"%u,%s,%u,%u,%llu,%llu,%u\n",member.id,mode.c_str(),copy,bound.index,bound.patch_ticks,bound.tsc_khz,!native);fflush(bindings);
  auto run=[&](unsigned reps,unsigned direct){trial t={};t.mode=direct;t.repetitions=reps;need(!ioctl(fd,TASK_RUN,&t),"body call");need(t.input_before==t.input_after,"input stable inside window");return t;};
  for(int nice_value:{-10,0,10,19}){need(!setpriority(PRIO_PROCESS,0,nice_value),"set nice");for(unsigned warm=0;warm<4;warm++)for(unsigned direct:{0U,1U})run(1024,direct);auto reference=run(1,1);
   for(unsigned reps:{1U,1024U})for(unsigned trial=0;trial<(reps==1?127U:31U);trial++)for(unsigned pos=0;pos<2;pos++){unsigned direct=(trial+pos)%2;auto t=run(reps,direct);need(t.input_before==reference.input_before&&t.result==reference.result*reps,"native and compiled same input/result");fprintf(samples,"%u,%s,%u,%d,%u,%u,%u,%llu,%llu,%llu,%llu,%u\n",member.id,mode.c_str(),copy,nice_value,direct,reps,trial,t.elapsed,t.result,t.input_before,t.input_after,member.offset);}fflush(samples);
  }
  binding restore=bound;restore.fd=-1;need(!ioctl(fd,TASK_BIND,&restore),"native restore before object release");if(object)retained.push_back(object);
 }
 for(auto *object:retained)bpf_object__close(object);
 need(clock_name()=="tsc","TSC after");fclose(samples);fclose(loads);fclose(bindings);close(fd);return 0;}
