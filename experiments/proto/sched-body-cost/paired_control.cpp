// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>
#include <array>
#include "abi.h"
static void need(bool ok,const char *s){if(!ok){perror(s);exit(2);}}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
using Input=std::array<U64,4>;
static U64 execute(int dev,unsigned mode,unsigned reps,const Input &args,U64 *elapsed=nullptr){trial t={};t.mode=mode;t.repetitions=reps;for(unsigned i=0;i<4;i++)t.args[i]=args[i];need(!ioctl(dev,SCHED_RUN,&t),"execute");if(elapsed)*elapsed=t.elapsed;return t.result;}
int main(int argc,char **argv){need(argc==2,"argument");bool compiled=std::string(argv[1])=="compiled";cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"CPU0");int dev=open("/dev/px2-sched-body",O_RDWR);need(dev>=0,"device");
 FILE *samples=fopen("/output/samples.csv","w"),*validation=fopen("/output/validation.csv","w"),*admission=fopen("/output/admission.csv","w"),*bindings=fopen("/output/bindings.csv","w"),*clocks=fopen("/output/clocks.csv","w");
 fputs("id,function,variant,copy,orientation,cohort,mode,repetitions,trial,elapsed_ns,result\n",samples);fputs("id,variant,copy,orientation,index,input0,input1,input2,input3,expected,baseline,candidate\n",validation);fputs("id,variant,copy,slots,jit_bytes,verified,root_bytes,base_bytes,opt_bytes,base_index,opt_index\n",admission);fputs("id,variant,copy,orientation,patch_ns,grace_ns,root_refused\n",bindings);fputs("id,variant,copy,orientation,before,after\n",clocks);
 const Input cohorts[4]={Input{0,0,0,0},Input{1,256,512,1},Input{31,512,768,7},Input{63,1023,1024,2147483647}};
 std::ifstream selection("/pairs.txt");unsigned id;std::string name,variant;
 while(selection>>id>>name>>variant){std::vector<Input> cases;
  if(variant=="table"){std::vector<U64> periods;for(U64 n=0;n<=64;n++)periods.push_back(n);for(U64 n:{127ULL,255ULL,1023ULL,2015ULL,2016ULL,2017ULL,~0ULL})periods.push_back(n);for(U64 n:periods)for(U64 a:{0ULL,1ULL,1023ULL,4294967295ULL})for(U64 b:{0ULL,1023ULL,4294967295ULL})cases.push_back({n,a,b,0});}
  else for(U64 n:{0ULL,1ULL,2ULL,3ULL,7ULL,31ULL,63ULL,65535ULL,2147483647ULL,4294967295ULL})for(U64 exp:{0ULL,1ULL,1023ULL,2047ULL,2048ULL})for(Input input:{Input{0,exp,0,n},Input{1,exp,2,n},Input{2,exp,1,n},Input{~0ULL,exp,0,n},Input{0,exp,~0ULL,n},Input{~0ULL,exp,~0ULL,n}})cases.push_back(input);
  for(unsigned copy=0;copy<(compiled?3U:1U);copy++){
   bpf_object *object=nullptr;int fd=-1;unsigned base=0,opt=0;bool refused=true;
   if(compiled){std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;std::string stem=std::to_string(id)+"-"+variant+"-"+std::to_string(copy);object=bpf_object__open_file(("/"+std::to_string(id)+"-"+variant+"-paired.o").c_str(),&opts);need(!libbpf_get_error(object),"open pair");int rc=bpf_object__load(object);std::ofstream("/output/"+stem+"-verifier.log")<<log.data();need(!rc,"load pair");fd=bpf_program__fd(bpf_object__find_program_by_name(object,"root"));bpf_prog_info count={};unsigned size=sizeof(count);need(!bpf_obj_get_info_by_fd(fd,&count,&size),"counts");std::vector<bpf_func_info> functions(count.nr_func_info);std::vector<unsigned> lengths(count.nr_jited_func_lens);std::vector<char> code(count.jited_prog_len);bpf_prog_info info={};info.nr_func_info=functions.size();info.func_info=(U64)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=code.size();info.jited_prog_insns=(U64)code.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(fd,&info,&size),"functions");
    for(unsigned i=0;i<functions.size();i++){auto *t=btf__type_by_id(bpf_object__btf(object),functions[i].type_id);std::string n=btf__name_by_offset(bpf_object__btf(object),t->name_off);if(n=="body_base")base=i;else if(n=="body_opt")opt=i;}
    need(base&&opt&&base!=opt&&functions.size()==lengths.size(),"paired global names");fprintf(admission,"%u,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",id,variant.c_str(),copy,count.xlated_prog_len/8,count.jited_prog_len,count.verified_insns,lengths[0],lengths[base],lengths[opt],base,opt);std::ofstream binary("/output/"+stem+"-jit.bin",std::ios::binary);binary.write(code.data(),code.size());
    paired_binding bad={fd,base,0,id,0,0};refused=ioctl(dev,SCHED_PAIR_BIND,&bad)==-1&&errno==EINVAL;need(refused,"root refusal before either patch");
   }
   for(unsigned orientation=0;orientation<(compiled?2U:1U);orientation++){
    std::string before=clock_name();need(before=="kvm-clock","clock before");
    if(compiled){paired_binding b={fd,orientation?opt:base,orientation?base:opt,id,0,0};need(!ioctl(dev,SCHED_PAIR_BIND,&b),"bind pair");fprintf(bindings,"%u,%s,%u,%u,%llu,%llu,%u\n",id,variant.c_str(),copy,orientation,b.patch_ns,b.grace_ns,refused);}
    else {binding b={-1,0,id,0,0};need(!ioctl(dev,SCHED_BIND,&b),"native bind");}
    for(unsigned cohort=0;cohort<4;cohort++){U64 expected=execute(dev,2,1,cohorts[cohort]);std::vector<unsigned> modes=compiled?std::vector<unsigned>{0,1,2}:std::vector<unsigned>{2};for(unsigned warm=0;warm<4;warm++)for(unsigned mode:modes)need(execute(dev,mode,4096,cohorts[cohort])==expected*4096,"warm result");for(unsigned reps:{1U,1024U})for(unsigned round=0;round<(reps==1?127U:31U);round++)for(unsigned position=0;position<modes.size();position++){unsigned mode=modes[(round+position)%modes.size()];U64 elapsed,value=execute(dev,mode,reps,cohorts[cohort],&elapsed);need(value==expected*reps,"timed result");fprintf(samples,"%u,%s,%s,%u,%u,%u,%u,%u,%u,%llu,%llu\n",id,name.c_str(),variant.c_str(),copy,orientation,cohort,mode,reps,round,elapsed,value);}}
    for(unsigned i=0;i<cases.size();i++){auto &input=cases[i];U64 expected=execute(dev,2,1,input),left=compiled?execute(dev,orientation?1:0,1,input):expected,right=compiled?execute(dev,orientation?0:1,1,input):expected;need(left==expected&&right==expected,"source/changed differential");fprintf(validation,"%u,%s,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",id,variant.c_str(),copy,orientation,i,input[0],input[1],input[2],input[3],expected,left,right);}
    std::string after=clock_name();need(after==before,"clock unchanged");fprintf(clocks,"%u,%s,%u,%u,%s,%s\n",id,variant.c_str(),copy,orientation,before.c_str(),after.c_str());
   }
   binding b={-1,0,id,0,0};need(!ioctl(dev,SCHED_BIND,&b),"unbind");bpf_object__close(object);fflush(samples);fflush(validation);fflush(admission);fflush(bindings);
  }
 }
 fclose(samples);fclose(validation);fclose(admission);fclose(bindings);fclose(clocks);close(dev);return 0;
}
