// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/prctl.h>
#include <sched.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <vector>
#include <string>
using U64=unsigned long long;
struct measurement { U64 start,range,word,repetitions,elapsed,result,inner; };
struct call_frame {unsigned version,flags;U64 method,object,epoch;unsigned input_size,output_capacity;U64 input[16];int status;unsigned output_size;U64 output[16];};
struct Loaded {bpf_object *o;int fd,map;unsigned mode,copy;};
static void need(bool ok,const char *why){if(!ok){perror(why);exit(2);}}
#include "real_control.h"
int main(int argc,char **argv){
 bool oracle=argc>1&&std::string(argv[1])=="oracle";
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"affinity");need(!prctl(PR_SET_NAME,"busybox"),"comm");
 FILE *info=fopen("/output/programs.csv","w"),*timing=fopen("/output/samples.csv","w");
 fprintf(info,"mode,copy,id,slots,jit_bytes,verified\n");fprintf(timing,"clock,observer,mode,copy,repetitions,trial,elapsed_ns,result\n");
 FILE *source=fopen("/output/real-source.csv","w"),*words=fopen("/output/real-words.csv","w"),*clocks=fopen("/output/clocks.csv","w");fprintf(source,"clock,compiled,observer,index,task,start,range,result,begin,end\n");fprintf(words,"clock,compiled,observer,index,task,time,word\n");fprintf(clocks,"clock,observer,position,observed\n");
 std::vector<Loaded> all;
 if(!oracle)for(unsigned mode=0;mode<6;mode++)for(unsigned copy=0;copy<3;copy++){
  std::string name="/mode"+std::to_string(mode)+".o";std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;
  auto *o=bpf_object__open_file(name.c_str(),&opts);need(!libbpf_get_error(o),"open");auto *p=bpf_object__find_program_by_name(o,"measure");need(p,"root");bpf_program__set_flags(p,BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE);
  bpf_map *map_object;bpf_object__for_each_map(map_object,o)bpf_map__set_map_flags(map_object,bpf_map__map_flags(map_object)&~BPF_F_MMAPABLE);
  need(!bpf_object__prepare(o),"prepare");usleep(500000);
  int rc=bpf_object__load(o);std::ofstream("/output/verifier-"+std::to_string(mode)+"-"+std::to_string(copy)+".log")<<log.data();need(!rc,"load");int map=-1;
  int fd=bpf_program__fd(p);bpf_prog_info pi={};unsigned len=sizeof(pi);need(!bpf_obj_get_info_by_fd(fd,&pi,&len),"info");fprintf(info,"%u,%u,%u,%u,%u,%u\n",mode,copy,pi.id,pi.xlated_prog_len/8,pi.jited_prog_len,pi.verified_insns);
  std::vector<char> jit(pi.jited_prog_len);pi={};pi.jited_prog_len=jit.size();pi.jited_prog_insns=(U64)jit.data();len=sizeof(pi);need(!bpf_obj_get_info_by_fd(fd,&pi,&len),"jit");std::ofstream j("/output/jit-"+std::to_string(mode)+"-"+std::to_string(copy)+".bin",std::ios::binary);j.write(jit.data(),jit.size());
  all.push_back({o,fd,map,mode,copy});
 }
 fclose(info);
 for(const char *clock:{"tsc","hpet"})for(unsigned observer=0;observer<2;observer++){
  select_clock(clock);fprintf(clocks,"%s,%u,before,%s\n",clock,observer,clock_name().c_str());
  bpf_object *ob=nullptr;bpf_link *link=nullptr;
  if(observer){ob=bpf_object__open_file("/random-words.o",nullptr);need(!libbpf_get_error(ob)&&!bpf_object__load(ob),"observer load");auto *p=bpf_object__next_program(ob,nullptr);link=bpf_program__attach_trace(p);need(!libbpf_get_error(link),"observer attach");}
  real_entry(!oracle,clock,observer,ob,source,words);
  for(unsigned reps:{1U,32U})for(unsigned trial=0;trial<(reps==1?127U:31U);trial++){
  reset_words(ob);
  for(unsigned pos=0;pos<all.size();pos++){
   auto &l=all[(pos+trial)%all.size()];call_frame frame={};frame.version=1;frame.input_size=32;frame.output_capacity=128;frame.input[0]=reps;frame.input[1]=6352896;frame.input[2]=1073741824;frame.input[3]=0x123456789abcdef0ULL;
   bpf_test_run_opts t={};t.sz=sizeof(t);t.ctx_in=&frame;t.ctx_size_in=sizeof(frame);need(!bpf_prog_test_run_opts(l.fd,&t)&&!t.retval,"execute");
   fprintf(timing,"%s,%u,%u,%u,%u,%u,%llu,%llu\n",clock,observer,l.mode,l.copy,reps,trial,frame.output[0],frame.output[1]);
  }
  }
  fprintf(clocks,"%s,%u,after,%s\n",clock,observer,clock_name().c_str());need(clock_name()==clock,"clock unchanged");
  if(observer){bpf_link__destroy(link);bpf_object__close(ob);}
 }
 fclose(timing);fclose(source);fclose(words);fclose(clocks);for(auto &l:all)bpf_object__close(l.o);return 0;
}
