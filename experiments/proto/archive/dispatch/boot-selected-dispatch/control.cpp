// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sched.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "functions.h"
using Work=unsigned(*)(unsigned,unsigned);
static Work dispatch[]={nullptr,nullptr,dispatch_2,dispatch_3,dispatch_4,dispatch_5,dispatch_6,dispatch_7,dispatch_8};
using Target=unsigned(*)(unsigned);
static Target targets[]={target_0,target_1,target_2,target_3,target_4,target_5,target_6,target_7};
static uint64_t reference(unsigned selector){uint64_t sum=0;for(unsigned i=0;i<4096;i++)sum+=i^(0x01010101u*(selector+1));return sum;}
struct Loaded {bpf_object *object;int fd,mapfd;};
static Loaded load(const std::string &name,std::ofstream &admission) {
 std::vector<char> log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=5;
 auto *object=bpf_object__open_file("/component.o",&options);if(libbpf_get_error(object))return {nullptr,-1,-1};
 bpf_program *prog; bpf_object__for_each_program(prog,object)bpf_program__set_autoload(prog,name==bpf_program__name(prog));
 int rc=bpf_object__load(object);std::ofstream("/output/"+name+".verifier")<<log.data();
 if(rc){admission<<name<<','<<rc<<",0,0\n";admission.flush();return {object,-1,-1};}
 auto *selected=bpf_object__find_program_by_name(object,name.c_str());int fd=bpf_program__fd(selected),mapfd=-1;bpf_map *map;
 bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(State))mapfd=bpf_map__fd(map);
 bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return {object,-1,-1};
 admission<<name<<",0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<'\n';admission.flush();return {object,fd,mapfd};
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 3;
 if(native){puts("targets,selector,direct_result,switch_result,reference,errors");unsigned errors=0;
  for(unsigned n=2;n<=8;n++)for(unsigned selector=0;selector<n;selector++){uint64_t a=0,b=0;for(unsigned i=0;i<4096;i++){a+=targets[selector](i);b+=dispatch[n](i,selector);}auto ref=reference(selector);bool bad=a!=ref || b!=ref;errors+=bad;printf("%u,%u,%llu,%llu,%llu,%u\n",n,selector,(unsigned long long)a,(unsigned long long)b,(unsigned long long)ref,bad);}return errors?4:0;}
 perf_event_attr attr={};attr.size=sizeof(attr);attr.type=PERF_TYPE_HARDWARE;attr.config=PERF_COUNT_HW_CPU_CYCLES;attr.exclude_hv=1;
 int perf=syscall(SYS_perf_event_open,&attr,0,-1,-1,0);if(perf<0){perror("hardware CPU cycles");return 5;}
 auto counter=[&](){uint64_t v=0;if(read(perf,&v,8)!=8)return uint64_t(0);return v;};
 std::ofstream admission("/output/admission.csv");admission<<"program,rc,instructions,jit_bytes\n";
 std::vector<Loaded> direct,sw;
 for(unsigned i=0;i<8;i++){direct.push_back(load("direct_"+std::to_string(i),admission));if(direct.back().fd<0)return 6;}
 for(unsigned n=2;n<=8;n++){sw.push_back(load("switch_"+std::to_string(n),admission));if(sw.back().fd<0)return 6;}
 puts("targets,selector,sample,order,baseline_cycles,direct_cycles,switch_cycles,direct_result,switch_result,reference,errors");unsigned errors=0;
 auto measure=[&](Loaded &p,unsigned selector,uint64_t &sum){unsigned key=0;State state={selector,0,0};if(bpf_map_update_elem(p.mapfd,&key,&state,BPF_ANY))return uint64_t(0);
  int link=bpf_raw_tracepoint_open("sys_enter",p.fd);if(link<0)return uint64_t(0);for(unsigned warm=0;warm<3;warm++)syscall(SYS_getpid);
  uint64_t start=counter();syscall(SYS_getpid);uint64_t cycles=counter()-start;close(link);
  if(bpf_map_lookup_elem(p.mapfd,&key,&state))return uint64_t(0);sum=state.result;return cycles;};
 for(unsigned n=2;n<=8;n++)for(unsigned selector=0;selector<n;selector++)for(unsigned sample=0;sample<31;sample++){
  auto start=counter();syscall(SYS_getpid);uint64_t baseline=counter()-start,a=0,b=0,ac,bc;
  if(sample%2){bc=measure(sw[n-2],selector,b);ac=measure(direct[selector],selector,a);}else{ac=measure(direct[selector],selector,a);bc=measure(sw[n-2],selector,b);}
  auto ref=reference(selector);bool bad=!baseline || !ac || !bc || a!=ref || b!=ref;errors+=bad;
  printf("%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",n,selector,sample,sample%2,(unsigned long long)baseline,(unsigned long long)ac,(unsigned long long)bc,(unsigned long long)a,(unsigned long long)b,(unsigned long long)ref,bad);
 }
 for(auto &p:direct)bpf_object__close(p.object);for(auto &p:sw)bpf_object__close(p.object);close(perf);return errors?7:0;
}
