// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <time.h>
#include <sched.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
using U64=unsigned long long;
extern "C" unsigned px2_native(U64,unsigned,unsigned);
struct Input {U64 periods;unsigned first,last;};
static const Input inputs[]={
#define CASE(n,p,a,b) {p,a,b},
#include "cases.h"
#undef CASE
};
static void need(bool okay,const char *what){if(!okay){perror(what);exit(2);}}
static U64 now(){timespec time{};need(!clock_gettime(CLOCK_MONOTONIC,&time),"clock");return U64(time.tv_sec)*1000000000ULL+time.tv_nsec;}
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
int main(int argc,char **argv){
 need(argc==2,"mode");bool compiled=!strcmp(argv[1],"compiled");cpu_set_t set;CPU_ZERO(&set);CPU_SET(0,&set);need(!sched_setaffinity(0,sizeof(set),&set),"CPU0");
 FILE *samples=fopen("/output/samples.csv","w"),*loads=fopen("/output/loads.csv","w"),*checks=fopen("/output/checks.csv","w");need(samples&&loads&&checks,"tables");
 fputs("copy,case,round,arm,count,elapsed_ns,sum\n",samples);fputs("copy,arm,rc,program,functions,verified,slots,jit_bytes\n",loads);fputs("copy,case,arm,source_result,result\n",checks);
 const char *labels[]={"proof","checked","cvp","local"};
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options,.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_options);need(handler>=0,"handler");
 for(unsigned copy=0;copy<(compiled?3U:1U);++copy){
  std::vector<bpf_object *> objects;std::vector<std::string> arms;
  if(compiled)for(auto *label:labels){
   std::vector<char> log(16<<20);LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=1);
   auto *o=bpf_object__open_file((std::string("/")+label+".o").c_str(),&opts);need(!libbpf_get_error(o),"open");int rc=bpf_object__load(o);
   std::string prefix="/output/"+std::to_string(copy)+"-"+label;std::ofstream(prefix+".verifier")<<log.data();
   if(rc){fprintf(loads,"%u,%s,%d,,0,0,0,0\n",copy,label,rc);bpf_object__close(o);continue;}
   objects.push_back(o);arms.emplace_back(label);bpf_program *program;
   bpf_object__for_each_program(program,o){bpf_prog_info info{};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size),"info");need(info.nr_func_info==2,"entry plus independent global");
    fprintf(loads,"%u,%s,0,%s,%u,%u,%u,%u\n",copy,label,bpf_program__name(program),info.nr_func_info,info.verified_insns,info.xlated_prog_len/8,info.jited_prog_len);
    if(!copy)dump(program,o,prefix+"-"+bpf_program__name(program));
   }
  }
  if(compiled){bool found=false;for(auto &arm:arms)found|=arm=="checked";need(found,"checked object must load");}
  for(unsigned n=0;n<8;++n){const auto input=inputs[n];unsigned expected=px2_native(input.periods,input.first,input.last);
   for(unsigned arm=0;arm<objects.size();++arm){auto *value=bpf_object__find_program_by_name(objects[arm],("value_"+std::to_string(n)).c_str());need(value,"value entry");LIBBPF_OPTS(bpf_test_run_opts,test);need(!bpf_prog_test_run_opts(bpf_program__fd(value),&test),"value execution");need(test.retval==expected,"source result");fprintf(checks,"%u,%u,%s,%u,%u\n",copy,n,arms[arm].c_str(),expected,test.retval);}
   auto run=[&](unsigned arm,unsigned round,bool record){U64 elapsed,sum=0;
    if(arm==objects.size()){U64 start=now();for(unsigned i=0;i<1024;++i)sum+=px2_native(input.periods,input.first,input.last);elapsed=now()-start;}
    else{auto *o=objects[arm];auto *entry=bpf_object__find_program_by_name(o,("time_"+std::to_string(n)).c_str());LIBBPF_OPTS(bpf_test_run_opts,test);need(!bpf_prog_test_run_opts(bpf_program__fd(entry),&test)&&test.retval<0x80000000U,"time and sum execution");elapsed=test.retval;sum=U64(expected)*1024;}
    need(sum==U64(expected)*1024,"timed sum");if(record)fprintf(samples,"%u,%u,%u,%s,1024,%llu,%llu\n",copy,n,round,arm==objects.size()?"native":arms[arm].c_str(),elapsed,sum);
   };
   for(unsigned warm=0;warm<7;++warm)for(unsigned arm=0;arm<=objects.size();++arm)run(arm,warm,false);
   for(unsigned round=0;round<63;++round)for(unsigned position=0;position<=objects.size();++position)run((copy+round+position)%(objects.size()+1),round,true);
  }
  for(auto *o:objects)bpf_object__close(o);fflush(samples);fflush(loads);fflush(checks);
 }
 libbpf_unregister_prog_handler(handler);fclose(samples);fclose(loads);fclose(checks);return 0;
}
