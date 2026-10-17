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
int main(){
 cpu_set_t selected,actual;CPU_ZERO(&selected);CPU_SET(0,&selected);need(!sched_setaffinity(0,sizeof(selected),&selected),"pin CPU0");
 need(!sched_getaffinity(0,sizeof(actual),&actual),"native affinity oracle");U64 mask=0;
 for(unsigned cpu=0;cpu<CPU_SETSIZE;++cpu)if(CPU_ISSET(cpu,&actual)){need(cpu<64,"one source word");mask|=1ULL<<cpu;}need(mask==1,"expected CPU0 mask");
 FILE *samples=fopen("/output/samples.csv","w"),*loads=fopen("/output/loads.csv","w"),*checks=fopen("/output/checks.csv","w");need(samples&&loads&&checks,"extracts");
 fputs("copy,count,round,arm,total_ns\n",samples);fputs("copy,mode,program,rc,functions,verified,slots,jit_bytes\n",loads);fputs("copy,control,result,expected\n",checks);
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options,.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_options);need(handler>=0,"handler");
 auto open=[&](std::vector<char> &log,const char *only){
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=1);
  auto *object=bpf_object__open_file("/cost.o",&options);need(!libbpf_get_error(object),"open");bpf_program *p;
  auto *types=bpf_object__btf(object);unsigned bytes=0;auto *data=btf__raw_data(types,&bytes);
  LIBBPF_OPTS(bpf_btf_load_opts,btf_options,.log_buf=log.data(),.log_size=static_cast<unsigned>(log.size()),.log_level=1);
  int type_fd=bpf_btf_load(data,bytes,&btf_options);
  if(type_fd<0){std::ofstream("/output/btf.verifier")<<log.data();need(false,"BTF validation");}
  close(type_fd);std::fill(log.begin(),log.end(),0);
  bpf_object__for_each_program(p,object)bpf_program__set_autoload(p,only?!strcmp(bpf_program__name(p),only):strncmp(bpf_program__name(p),"bad_",4)!=0);
  return object;
 };
 for(unsigned copy=0;copy<3;++copy){
  std::vector<char> log(8<<20);auto *object=open(log,nullptr);int rc=bpf_object__load(object);
  std::ofstream("/output/copy"+std::to_string(copy)+".verifier")<<log.data();need(!rc,"ordinary verifier");bpf_program *p;
  bpf_object__for_each_program(p,object)if(bpf_program__autoload(p)){
   bpf_prog_info info{};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"program info");need(info.nr_func_info==2,"root and independent worker");
   fprintf(loads,"%u,positive,%s,0,%u,%u,%u,%u\n",copy,bpf_program__name(p),info.nr_func_info,info.verified_insns,info.xlated_prog_len/8,info.jited_prog_len);
   if(!copy)dump(p,object,"/output/"+std::string(bpf_program__name(p)));
  }
  auto run=[&](const std::string &name){auto *program=bpf_object__find_program_by_name(object,name.c_str());need(program,"entry");LIBBPF_OPTS(bpf_test_run_opts,test);need(!bpf_prog_test_run_opts(bpf_program__fd(program),&test),"execution");return test.retval;};
  for(const char *name:{"proof_value","checked_value","twin_value"}){unsigned value=run(name);need(value==mask,"same actual task mask");fprintf(checks,"%u,%s,%u,%llu\n",copy,name,value,mask);}
  for(const char *name:{"error_one","error_max","error_wrap"}){unsigned value=run(name);need(value==static_cast<unsigned>(-34),"checked logical index failure");fprintf(checks,"%u,%s,%u,%u\n",copy,name,value,static_cast<unsigned>(-34));}
  const char *labels[]={"proof","checked","twin"};
  for(unsigned count:{128U,1024U}){
   std::string suffix=count==128?"_short":"_long";
   for(unsigned warm=0;warm<7;++warm)for(auto *label:labels)need(run(label+suffix)<0x80000000U,"warmup result");
   for(unsigned round=0;round<63;++round)for(unsigned position=0;position<3;++position){unsigned arm=(copy+round+position)%3;unsigned duration=run(labels[arm]+suffix);need(duration<0x80000000U,"timed result and sum");fprintf(samples,"%u,%u,%u,%s,%u\n",copy,count,round,labels[arm],duration);}
  }
  bpf_object__close(object);fflush(samples);fflush(loads);fflush(checks);
  for(const char *name:{"bad_bound","bad_null"}){
   std::fill(log.begin(),log.end(),0);auto *negative=open(log,name);int refusal=bpf_object__load(negative);
   std::ofstream("/output/"+std::to_string(copy)+"-"+name+".verifier")<<log.data();need(refusal<0,"caller contract refusal");
   fprintf(loads,"%u,negative,%s,%d,0,0,0,0\n",copy,name,refusal);bpf_object__close(negative);
  }
 }
 libbpf_unregister_prog_handler(handler);fclose(samples);fclose(loads);fclose(checks);return 0;
}
