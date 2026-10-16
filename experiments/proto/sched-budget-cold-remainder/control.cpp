// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <sched.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
using U64=unsigned long long;
static void need(bool okay,const char *what){if(!okay){perror(what);exit(2);}}
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long){opts->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;return 0;}
static void dump(bpf_program *p,bpf_object *o,const std::string &prefix){
 bpf_prog_info count{};unsigned size=sizeof(count);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&count,&size),"counts");
 std::vector<char> jit(count.jited_prog_len),bytecode(count.xlated_prog_len);
 std::vector<bpf_func_info> functions(count.nr_func_info);std::vector<unsigned> lengths(count.nr_jited_func_lens);
 bpf_prog_info info{};info.jited_prog_len=jit.size();info.jited_prog_insns=(U64)jit.data();info.xlated_prog_len=bytecode.size();info.xlated_prog_insns=(U64)bytecode.data();
 info.nr_func_info=functions.size();info.func_info=(U64)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();size=sizeof(info);
 need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"code");
 std::ofstream(prefix+".jit",std::ios::binary).write(jit.data(),jit.size());std::ofstream(prefix+".bpf",std::ios::binary).write(bytecode.data(),bytecode.size());
 std::ofstream table(prefix+".csv");table<<"function,bpf_offset,jit_offset,jit_bytes\n";unsigned offset=0;
 for(unsigned i=0;i<functions.size();++i){auto *t=btf__type_by_id(bpf_object__btf(o),functions[i].type_id);table<<btf__name_by_offset(bpf_object__btf(o),t->name_off)<<','<<functions[i].insn_off<<','<<offset<<','<<lengths[i]<<'\n';offset+=lengths[i];}
}
#include "oracle.h"
static U64 oracle(unsigned n){U64 x=1337;for(unsigned i=0;i<n;++i)x=(x^(x>>7))*0x9e3779b1ULL+i;return x;}
int main(){
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);need(!sched_setaffinity(0,sizeof(cpu),&cpu),"CPU0");
 const unsigned lengths[]={0,1,2,8,64};const U64 expected[]={EXPECTED_0,EXPECTED_1,EXPECTED_2,EXPECTED_8,EXPECTED_64};
 for(unsigned i=0;i<5;++i)need(oracle(lengths[i])==expected[i],"independent constants");
 FILE *samples=fopen("/output/samples.csv","w"),*loads=fopen("/output/loads.csv","w"),*checks=fopen("/output/checks.csv","w");need(samples&&loads&&checks,"extracts");
 fputs("copy,iterations,count,round,arm,total_ns\n",samples);fputs("copy,mode,program,rc,functions,verified,slots,jit_bytes\n",loads);fputs("copy,control,iterations,result,expected\n",checks);
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options,.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_options);need(handler>=0,"handler");
 auto open=[&](std::vector<char> &log,const char *mode){
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=1);
  auto *object=bpf_object__open_file("/cost.o",&options);need(!libbpf_get_error(object),"open");
  auto *types=bpf_object__btf(object);unsigned bytes=0;auto *data=btf__raw_data(types,&bytes);
  // A prior extraction misdescribed a global as static and changed which
  // caller facts the verifier saw. Check the actual loader-facing linkage.
  for(const char *name:{"loop_before","loop_checked","loop_cold","loop_cold_sunk","loop_before_twin","loop_remainder","loop_remainder_sunk"}){
   int id=btf__find_by_name_kind(types,name,BTF_KIND_FUNC);need(id>0,"worker BTF function");auto *type=btf__type_by_id(types,id);
   bool local=!strncmp(name,"loop_remainder",14);need(btf_vlen(type)==(local?BTF_FUNC_STATIC:BTF_FUNC_GLOBAL),"actual static/global BTF linkage");
  }
  LIBBPF_OPTS(bpf_btf_load_opts,btf_options,.log_buf=log.data(),.log_level=1,.log_size=static_cast<unsigned>(log.size()));
  int fd=bpf_btf_load(data,bytes,&btf_options);if(fd<0){std::ofstream("/output/btf.verifier")<<log.data();need(false,"BTF");}close(fd);std::fill(log.begin(),log.end(),0);
  bpf_program *p;bpf_object__for_each_program(p,object){auto *name=bpf_program__name(p);bool active;
   if(!strcmp(mode,"positive"))active=strncmp(name,"bad_",4)&&strncmp(name,"stress_",7);
   else active=!strcmp(mode,"stress")?!strncmp(name,"stress_",7):!strcmp(name,mode);
   bpf_program__set_autoload(p,active);
  }return object;
 };
 auto execute=[&](bpf_object *object,const std::string &name){auto *p=bpf_object__find_program_by_name(object,name.c_str());need(p,"entry");LIBBPF_OPTS(bpf_test_run_opts,test);need(!bpf_prog_test_run_opts(bpf_program__fd(p),&test),"execution");return test.retval;};
 auto record=[&](bpf_object *object,unsigned copy,const char *mode){bpf_program *p;bpf_object__for_each_program(p,object)if(bpf_program__autoload(p)){
  bpf_prog_info info{};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"program info");
  unsigned functions=!strncmp(bpf_program__name(p),"cold_",5)||!strncmp(bpf_program__name(p),"sunk_",5)||!strcmp(bpf_program__name(p),"stress_cold")||!strcmp(bpf_program__name(p),"stress_sunk")?3:2;
  need(info.nr_func_info==functions,"source and helper functions");fprintf(loads,"%u,%s,%s,0,%u,%u,%u,%u\n",copy,mode,bpf_program__name(p),info.nr_func_info,info.verified_insns,info.xlated_prog_len/8,info.jited_prog_len);
  if(!copy)dump(p,object,"/output/"+std::string(bpf_program__name(p)));
 }};
 const char *arms[]={"proof","checked","cold","twin","sunk"};
 for(unsigned copy=0;copy<3;++copy){std::vector<char> log(8<<20);auto *object=open(log,"positive");int rc=bpf_object__load(object);std::ofstream("/output/copy"+std::to_string(copy)+".verifier")<<log.data();need(!rc,"ordinary verifier");record(object,copy,"positive");
  for(unsigned n:lengths){for(auto *arm:arms){std::string name=std::string(arm)+"_value_"+std::to_string(n);unsigned okay=execute(object,name);need(okay==1,"full64-bit result");fprintf(checks,"%u,%s,%u,%u,1\n",copy,name.c_str(),n,okay);}
   for(unsigned warm=0;warm<7;++warm)for(auto *arm:arms)need(execute(object,std::string(arm)+"_"+std::to_string(n))<0x80000000U,"warmup sum");
   for(unsigned round=0;round<63;++round)for(unsigned position=0;position<5;++position){unsigned arm=(copy+round+position)%5;unsigned ns=execute(object,std::string(arms[arm])+"_"+std::to_string(n));need(ns<0x80000000U,"timed result/sum/non-exhaustion");fprintf(samples,"%u,%u,256,%u,%s,%u\n",copy,n,round,arms[arm],ns);}
  }bpf_object__close(object);fflush(samples);fflush(loads);fflush(checks);
  std::fill(log.begin(),log.end(),0);auto *negative=open(log,"bad_bound");int refusal=bpf_object__load(negative);std::ofstream("/output/"+std::to_string(copy)+"-bad_bound.verifier")<<log.data();need(refusal<0,"proof contract refusal");fprintf(loads,"%u,negative,bad_bound,%d,0,0,0,0\n",copy,refusal);bpf_object__close(negative);
 }
 {std::vector<char> log(8<<20);auto *object=open(log,"stress");int rc=bpf_object__load(object);std::ofstream("/output/stress.verifier")<<log.data();need(!rc,"stress verifier");record(object,0,"stress");
  for(const char *name:{"stress_checked","stress_cold","stress_sunk"}){unsigned result=execute(object,name);need(result==static_cast<unsigned>(-110),"actual stock budget escape");fprintf(checks,"0,%s,4294967295,%u,%u\n",name,result,static_cast<unsigned>(-110));}bpf_object__close(object);
 }
 libbpf_unregister_prog_handler(handler);fclose(samples);fclose(loads);fclose(checks);return 0;
}
