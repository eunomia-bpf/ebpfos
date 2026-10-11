// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <string>
#include "abi.h"
static bool machine(int fd,const char *name,bpf_prog_info initial){
 std::vector<unsigned char> x(initial.xlated_prog_len),j(initial.jited_prog_len);
 std::vector<__u32> lengths(initial.nr_jited_func_lens);bpf_prog_info info={};
 info.xlated_prog_len=x.size();info.xlated_prog_insns=(unsigned long)x.data();
 info.jited_prog_len=j.size();info.jited_prog_insns=(unsigned long)j.data();
 info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(unsigned long)lengths.data();
 __u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return false;
 std::string base=std::string("/output/")+name;
 std::ofstream xf(base+"-translated.bin",std::ios::binary),jf(base+"-jit.bin",std::ios::binary),lf(base+"-lengths.csv");
 xf.write((char *)x.data(),x.size());jf.write((char *)j.data(),j.size());
 lf<<"function,bytes\n";for(unsigned i=0;i<lengths.size();i++)lf<<i<<','<<lengths[i]<<'\n';return xf&&jf&&lf;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled&&strcmp(argv[1],"native"))return 2;
 bpf_object *object=nullptr;int map=-1,programs[2]={-1,-1},links[2]={-1,-1};
 if(compiled){
  static char log[2<<20],program_logs[2][2<<20];
  const char *names[]={"task_entry","nmi_entry"};
  bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log;opts.kernel_log_size=sizeof(log);opts.kernel_log_level=2;
  object=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(object))return 3;
  for(unsigned i=0;i<2;i++){
   auto *p=bpf_object__find_program_by_name(object,names[i]);
   if(!p||bpf_program__set_log_buf(p,program_logs[i],sizeof(program_logs[i]))||bpf_program__set_log_level(p,2))return 3;
  }
  int error=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log;
  for(unsigned i=0;i<2;i++)std::ofstream(std::string("/output/")+names[i]+"-verifier.log")<<program_logs[i];
  std::ofstream("/output/admission.csv")<<"error\n"<<error<<'\n';if(error)return 4;
  bpf_map *m=nullptr;while((m=bpf_object__next_map(object,m)))if(bpf_map__value_size(m)==sizeof(gate_stats)){
   if(map>=0)return 5;map=bpf_map__fd(m);
  }
  if(map<0)return 5;
  std::ofstream metadata("/output/programs.csv");metadata<<"name,instructions,jit_bytes\n";
  const char *entries[]={"nmi_gate_task_tp","nmi_gate_entry_tp"};
  for(unsigned i=0;i<2;i++){
   auto *p=bpf_object__find_program_by_name(object,names[i]);if(!p)return 6;programs[i]=bpf_program__fd(p);
   bpf_prog_info info={};__u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(programs[i],&info,&size)||!machine(programs[i],names[i],info))return 6;
   metadata<<names[i]<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<'\n';
   links[i]=bpf_raw_tracepoint_open(entries[i],programs[i]);if(links[i]<0)return 7;
  }
 }
 int dev=open("/dev/nmi-interrupted-lock",O_RDWR);if(dev<0)return 8;
 printf("mode,cpu,budget,outer_calls,outer_errors,held_payload_errors,release_errors,held_calls,held_acquired,held_denied,held_attempts,held_local_errors,held_value_errors,free_calls,free_acquired,free_denied,free_attempts,free_local_errors,free_value_errors,final_gate,final_payload,fires,delivered,timeouts,not_nmi,irq_enabled,missing_regs,changed_state,outer_live,errors\n");
 unsigned failures=0;
 for(unsigned cpu=0;cpu<4;cpu++)for(unsigned index=0;index<3;index++){
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(cpu,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 9;
  unsigned key=0,budget=index==0?1:index==1?8:64;gate_stats stats={};
  if(compiled&&bpf_map_update_elem(map,&key,&stats,BPF_ANY))return 10;
  gate_request r={};r.compiled=compiled;r.budget_index=index;if(ioctl(dev,GATE_RUN,&r))return 11;
  if(compiled){if(bpf_map_lookup_elem(map,&key,&stats))return 12;}else stats=r.native;
  const auto &held=stats.nmi[0],&free=stats.nmi[1];
  bool bad=r.cpu!=cpu||stats.outer_calls!=GATE_CALLS||stats.outer_errors||r.outer_errors||stats.held_payload_errors||stats.release_errors||stats.gate||stats.payload!=(r.seed^GATE_CHANGED)||r.fires!=2*GATE_CALLS||r.delivered!=2*GATE_CALLS||r.outer_live!=2*GATE_CALLS||r.timeouts||r.not_nmi||r.irq_enabled||r.missing_regs||r.changed_state||held.calls!=GATE_CALLS||held.acquired||held.denied!=GATE_CALLS||held.attempts!=GATE_CALLS*budget||held.local_errors||held.value_errors||free.calls!=GATE_CALLS||free.acquired!=GATE_CALLS||free.denied||free.attempts!=GATE_CALLS||free.local_errors||free.value_errors;
  failures+=bad;
  printf("%s,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llx,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",compiled?"compiled":"native",cpu,budget,stats.outer_calls,stats.outer_errors,stats.held_payload_errors,stats.release_errors,held.calls,held.acquired,held.denied,held.attempts,held.local_errors,held.value_errors,free.calls,free.acquired,free.denied,free.attempts,free.local_errors,free.value_errors,stats.gate,stats.payload,r.fires,r.delivered,r.timeouts,r.not_nmi,r.irq_enabled,r.missing_regs,r.changed_state,r.outer_live,bad);
 }
 std::ofstream done("/output/completion.csv");done<<"name,recursion_misses\n";for(unsigned i=0;compiled&&i<2;i++){
  bpf_prog_info info={};__u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(programs[i],&info,&size))return 13;
  done<<(i?"nmi_entry":"task_entry")<<','<<info.recursion_misses<<'\n';failures+=info.recursion_misses!=0;
 }
 std::ofstream("/output/verdict.csv")<<"failures\n"<<failures<<'\n';
 for(int link:links)if(link>=0)close(link);close(dev);if(object)bpf_object__close(object);return failures?14:0;
}
