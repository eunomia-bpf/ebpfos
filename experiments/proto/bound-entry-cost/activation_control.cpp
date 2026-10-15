// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <atomic>
#include <chrono>
#include <thread>
#include <fstream>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <string>
#include "activation.h"
static void need(bool ok,const char *why){if(!ok){perror(why);exit(2);}}
static void cpu(unsigned n){cpu_set_t set;CPU_ZERO(&set);CPU_SET(n,&set);need(!sched_setaffinity(0,sizeof(set),&set),"cpu");}
struct Loaded {bpf_object *object;int fd;unsigned generation,held,copy;};
int main(int argc,char **argv){
 need(argc==2,"mode");bool compiled=std::string(argv[1])=="compiled";cpu(0);int dev=open("/dev/px2-bound-entry",O_RDWR);need(dev>=0,"device");
 FILE *programs=fopen("/output/programs.csv","w"),*samples=fopen("/output/samples.csv","w"),*bindings=fopen("/output/bindings.csv","w"),*checks=fopen("/output/checks.csv","w");
 fprintf(programs,"generation,held,copy,id,slots,jit_bytes,verified\n");fprintf(samples,"copy,mode,repetitions,trial,elapsed_ns,result\n");fprintf(bindings,"fd,patch_ns,grace_ns\n");fprintf(checks,"case,trial,old_calls,new_calls,bad,late,old_result,drained_before_release\n");std::vector<Loaded> all;
 auto bind=[&](int fd){entry_binding r={fd,0,0,0};need(!ioctl(dev,ENTRY_BIND,&r),"bind");fprintf(bindings,"%d,%llu,%llu\n",fd,r.patch_ns,r.grace_ns);fflush(bindings);};
 auto status=[&](){entry_status s={};need(!ioctl(dev,ENTRY_STATUS,&s),"status");return s;};
 auto load=[&](unsigned gen,unsigned held,unsigned copy){std::string path="/entry-"+std::to_string(gen)+"-"+std::to_string(held)+".o";std::vector<char> log(4<<20);bpf_object_open_opts op={};op.sz=sizeof(op);op.kernel_log_buf=log.data();op.kernel_log_size=log.size();op.kernel_log_level=1;auto *o=bpf_object__open_file(path.c_str(),&op);need(!libbpf_get_error(o),"open");int rc=bpf_object__load(o);std::ofstream("/output/verifier-"+std::to_string(gen)+"-"+std::to_string(held)+"-"+std::to_string(copy)+".log")<<log.data();need(!rc,"load");auto *p=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(p);bpf_prog_info pi={};unsigned sz=sizeof(pi);need(!bpf_obj_get_info_by_fd(fd,&pi,&sz),"info");fprintf(programs,"%u,%u,%u,%u,%u,%u,%u\n",gen,held,copy,pi.id,pi.xlated_prog_len/8,pi.jited_prog_len,pi.verified_insns);std::vector<char> jit(pi.jited_prog_len);pi={};pi.jited_prog_len=jit.size();pi.jited_prog_insns=(U64)jit.data();sz=sizeof(pi);need(!bpf_obj_get_info_by_fd(fd,&pi,&sz),"jit");std::ofstream out("/output/jit-"+std::to_string(gen)+"-"+std::to_string(held)+"-"+std::to_string(copy)+".bin",std::ios::binary);out.write(jit.data(),jit.size());all.push_back({o,fd,gen,held,copy});return fd;};
 int ordinary[2]={-1,-1},held[2]={-1,-1};
 for(unsigned copy=0;copy<(compiled?3U:1U);copy++){
  if(compiled){int fd=load(1,0,copy);if(copy==0)ordinary[0]=fd;bind(fd);}
  for(unsigned reps:{1U,4096U})for(unsigned trial=0;trial<(reps==1?201U:101U);trial++)for(unsigned order=0;order<(compiled?6U:3U);order++){
   unsigned which=(order+trial)%(compiled?6:3),mode=compiled?which:which==2?4:which;entry_trial t={mode,reps,123,0,0};need(!ioctl(dev,ENTRY_RUN,&t),"run");need(t.result==reps*(123ULL+(mode>=4?7:0)+(1ULL<<16)),"result");fprintf(samples,"%u,%u,%u,%u,%llu,%llu\n",copy,mode,reps,trial,t.elapsed,t.result);
  }
 }
 if(compiled){
  ordinary[1]=load(2,0,0);held[0]=load(1,1,0);held[1]=load(2,1,0);
  for(unsigned trial=0;trial<4;trial++){
   bind(held[trial%2]);need(!ioctl(dev,ENTRY_RESET),"reset");std::atomic<bool> done{false};long result=-1;
   std::thread caller([&](){cpu(1);result=ioctl(dev,ENTRY_HOLD);});auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(8);cpu(2);
   while(!status().ready&&std::chrono::steady_clock::now()<deadline)std::this_thread::yield();need(status().ready,"old held");
   std::thread publisher([&](){cpu(0);bind(ordinary[trial%2^1]);done=true;});
   while(!status().patched&&std::chrono::steady_clock::now()<deadline)std::this_thread::yield();need(status().patched,"patched");usleep(20000);auto before=status();need(!done&&!before.drained,"grace waits for old task");need(!ioctl(dev,ENTRY_RELEASE),"release");caller.join();publisher.join();need(result==long(123+((trial%2+1)<<16))&&!status().expired,"held result");fprintf(checks,"held,%u,0,0,0,0,%ld,%llu\n",trial,result,before.drained);
  }
  cpu(0);bind(ordinary[0]);need(!ioctl(dev,ENTRY_START),"workers");usleep(10000);
  for(unsigned trial=0;trial<16;trial++){
   unsigned retired=trial%2;bind(ordinary[retired^1]);auto before=status();usleep(2000);auto after=status();U64 a=retired?before.new_calls:before.old_calls,b=retired?after.new_calls:after.old_calls;need(a==b&&!after.bad,"retirement");fprintf(checks,"stress,%u,%llu,%llu,%llu,%llu,0,0\n",trial,after.old_calls,after.new_calls,after.bad,b-a);
  }
  need(!ioctl(dev,ENTRY_STOP),"stop");bind(-1);
 }
 fclose(programs);fclose(samples);fclose(bindings);fclose(checks);for(auto &l:all)bpf_object__close(l.object);close(dev);return 0;
}
