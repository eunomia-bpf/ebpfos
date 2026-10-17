// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "abi.h"
static unsigned long long misses(int fd) {
 bpf_prog_info info={};unsigned size=sizeof(info);
 if (bpf_obj_get_info_by_fd(fd,&info,&size)) {perror("program info");exit(2);}
 return info.recursion_misses;
}
int main(int argc,char **argv) {
 if (argc!=2 || (strcmp(argv[1],"native") && strcmp(argv[1],"bpf"))) return 2;
 bool compiled=!strcmp(argv[1],"bpf");bpf_object *object=nullptr;int program=-1,map=-1;
 int links[2]={-1,-1};unsigned key=0,errors=0;
 if (compiled) {
  std::vector<char> log(8<<20);
  bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  object=bpf_object__open_file("/component.o",&opts);
  if (!object || libbpf_get_error(object)) return 3;
  int status=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();
  if (status) return 4;
  program=bpf_program__fd(bpf_object__next_program(object,nullptr));
  auto *storage=bpf_object__next_map(object,nullptr);
  if (!storage || bpf_object__next_map(object,storage) || bpf_map__value_size(storage)!=sizeof(frame_counts)) return 5;
  map=bpf_map__fd(storage);
  bpf_prog_info info={};unsigned size=sizeof(info);
  if (bpf_obj_get_info_by_fd(program,&info,&size) || !info.jited_prog_len || info.nr_func_info!=3) return 6;
  fprintf(stderr,"PROGRAM slots=%u jited_bytes=%u functions=%u\n",info.xlated_prog_len/8,info.jited_prog_len,info.nr_func_info);
  std::vector<char> jit(info.jited_prog_len),xlated(info.xlated_prog_len);
  bpf_func_info functions[3]={};unsigned lengths[3]={};
  info={};info.jited_prog_len=jit.size();info.jited_prog_insns=reinterpret_cast<unsigned long>(jit.data());
  info.xlated_prog_len=xlated.size();info.xlated_prog_insns=reinterpret_cast<unsigned long>(xlated.data());
  info.nr_func_info=3;info.func_info=reinterpret_cast<unsigned long>(functions);info.func_info_rec_size=sizeof(functions[0]);
  info.nr_jited_func_lens=3;info.jited_func_lens=reinterpret_cast<unsigned long>(lengths);
  if (bpf_obj_get_info_by_fd(program,&info,&size)) return 6;
  auto *types=bpf_object__btf(object);
  for (unsigned f=0;f<3;f++) {
   auto *type=btf__type_by_id(types,functions[f].type_id);
   fprintf(stderr,"FUNCTION frame=%u name=%s start_slot=%u jited_bytes=%u\n",f,btf__name_by_offset(types,type->name_off),functions[f].insn_off,lengths[f]);
  }
  std::ofstream j("/output/jit.bin",std::ios::binary);j.write(jit.data(),jit.size());j.close();
  std::ofstream x("/output/xlated.bin",std::ios::binary);x.write(xlated.data(),xlated.size());x.close();
  links[0]=bpf_raw_tracepoint_open("cross_frame_task_tp",program);
  links[1]=bpf_raw_tracepoint_open("cross_frame_nmi_tp",program);
  if (links[0]<0 || links[1]<0) {perror("attach");return 7;}
 }
 int device=open("/dev/cross-cpu-frames",O_RDWR);if (device<0) {perror("device");return 8;}
 puts("task_cpu,cpu,task_calls,nmi_calls,child_calls,local_errors,child_errors,parent_errors,delivered,overlap,timeouts,not_nmi,irq_enabled,changed_state,missing_regs,recursion_misses");
 for (unsigned task_cpu=0;task_cpu<4;task_cpu++) {
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(task_cpu,&mask);
  if (sched_setaffinity(0,sizeof(mask),&mask)) return 9;
  frame_counts counts={};unsigned long long before=0,skipped=0;
  if (compiled) {
   if (bpf_map_update_elem(map,&key,&counts,BPF_ANY)) return 10;
   before=misses(program);
  }
  frame_request request={};request.fd=program;request.compiled=compiled;request.task_cpu=task_cpu;
  int status=ioctl(device,FRAME_RUN,&request);
  if (status) {perror("run");fprintf(stderr,"RUN task_cpu=%u attempts=%llu status=%d\n",task_cpu,request.attempts,status);return 11;}
  if (compiled) {
   if (bpf_map_lookup_elem(map,&key,&counts)) return 10;
   skipped=misses(program)-before;
   fprintf(stderr,"FRAMES task_cpu=%u depth1=%u depth2=%u private1=%u private2=%u cpu_bases1=%u cpu_bases2=%u distinct_frames=%u\n",task_cpu,request.frame_depth[0],request.frame_depth[1],request.frame_private[0],request.frame_private[1],request.distinct_cpu_bases[0],request.distinct_cpu_bases[1],request.distinct_frames);
   errors+=!request.frame_private[0] || !request.frame_private[1] || !request.distinct_cpu_bases[0] || !request.distinct_cpu_bases[1] || !request.distinct_frames;
  } else counts=request.native;
  errors+=request.attempts!=FRAME_ROUNDS || request.fires!=FRAME_ROUNDS || skipped;
  for (unsigned cpu=0;cpu<4;cpu++) {
   auto &c=counts.cpu[cpu];unsigned task_calls=cpu==task_cpu?c.calls:0,nmi_calls=cpu!=task_cpu?c.calls:0;
   printf("%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",task_cpu,cpu,task_calls,nmi_calls,c.child_calls,c.local_errors,c.child_errors,c.parent_errors,request.delivered[cpu],request.overlap[cpu],request.timeouts[cpu],request.not_nmi[cpu],request.irq_enabled[cpu],request.changed_state[cpu],request.missing_regs[cpu],cpu==task_cpu?skipped:0);
   errors+=c.calls!=FRAME_ROUNDS || c.child_calls!=FRAME_ROUNDS || request.overlap[cpu]!=FRAME_ROUNDS ||
    request.delivered[cpu]!=(cpu==task_cpu?0:FRAME_ROUNDS) || c.local_errors || c.child_errors || c.parent_errors ||
    request.timeouts[cpu] || request.not_nmi[cpu] || request.irq_enabled[cpu] || request.changed_state[cpu] || request.missing_regs[cpu];
  }
 }
 fprintf(stderr,"DONE mode=%s task_calls=256 nmi_calls=768 failures=%u\n",compiled?"compiled":"native",errors);
 close(device);if (compiled) {close(links[0]);close(links[1]);bpf_object__close(object);}
 return errors?12:0;
}
