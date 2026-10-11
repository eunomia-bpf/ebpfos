// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cerrno>
#include <fstream>
#include <vector>
#include <cstring>
#include <cstdlib>
#include "abi.h"
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0){bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
static unsigned negative(const char*name,std::vector<bpf_insn>code,bool sleep){
 code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));static char log[1<<20];log[0]=0;bpf_attr a={};a.prog_type=BPF_PROG_TYPE_RAW_TRACEPOINT;a.prog_flags=sleep?BPF_F_SLEEPABLE:0;a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";a.log_buf=(unsigned long)log;a.log_size=sizeof(log);a.log_level=2;
 int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),err=fd<0?errno:0;
 std::ofstream(std::string("/")+name+".log")<<log;
 int link=-1,attach_errno=0;
 if(sleep&&fd>=0){link=bpf_raw_tracepoint_open("px3_context_nmi_tp",fd);attach_errno=link<0?errno:0;}
 printf("PX3_NMICTX_TYPE case=%s admitted=%d errno=%d attach_attempted=%d attached=%d attach_errno=%d executed=0\n",name,fd>=0,err,sleep&&fd>=0,link>=0,attach_errno);
 if(link>=0)close(link);
 if(fd>=0)close(fd);
 return sleep?(fd<0||link>=0):(fd>=0);
}
int main(){
 unsigned failures=0;
 failures+=negative("sleepable_raw_entry",{},true);
 failures+=negative("sleepable_user_copy",{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0),I(BPF_ALU64|BPF_MOV|BPF_X,1,10),I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8),I(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,8),I(BPF_ALU64|BPF_MOV|BPF_K,3),I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_copy_from_user)},false);
 static char log[2<<20];bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log;opts.kernel_log_size=sizeof(log);opts.kernel_log_level=2;
 bpf_object*o=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(o))return 2;int e=bpf_object__load(o);std::ofstream("/verifier.log")<<log;if(e)return 2;
 auto*p=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(p);auto*m=bpf_object__find_map_by_name(o,".bss");if(!m||bpf_map__value_size(m)!=sizeof(px3_stats))return 2;int map=bpf_map__fd(m);
 bpf_prog_info info={};__u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 2;
 printf("PX3_NMICTX_PROGRAM admitted=1 insns=%u jited_bytes=%u\n",info.xlated_prog_len/8,info.jited_prog_len);
 int link=bpf_raw_tracepoint_open("px3_context_nmi_tp",fd);if(link<0)return 2;
 int dev=open("/dev/px3-nmi-context",O_RDWR);if(dev<0)return 2;
 for(unsigned mode=0;mode<2;mode++)for(unsigned cpu=0;cpu<4;cpu++){
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(cpu,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 2;
  __u32 key=0;px3_stats before={},after={};if(bpf_map_lookup_elem(map,&key,&before))return 2;
  px3_request r={};r.mode=mode;if(ioctl(dev,PX3_RUN,&r))return 2;if(bpf_map_lookup_elem(map,&key,&after))return 2;
  px3_cell c=mode?after.cpu[cpu]:r.native;if(mode){c.calls-=before.cpu[cpu].calls;c.local_errors-=before.cpu[cpu].local_errors;c.pid_errors-=before.cpu[cpu].pid_errors;c.cpu_errors-=before.cpu[cpu].cpu_errors;}
  unsigned wrong=0;for(unsigned other=0;other<4;other++)if(other!=cpu)wrong+=after.cpu[other].calls!=before.cpu[other].calls;
  bool bad=r.cpu!=cpu||r.fires!=PX3_CALLS||r.delivered!=PX3_CALLS||r.timeouts||r.not_nmi||r.irq_enabled||r.missing_regs||r.changed_state||c.calls!=PX3_CALLS||c.local_errors||c.pid_errors||c.cpu_errors||wrong||c.last_pid!=r.pid||c.last_cpu!=cpu||!c.last_ns;
  failures+=bad;printf("PX3_NMICTX_CASE mode=%u cpu=%u pid=%u fires=%llu delivered=%llu timeouts=%llu not_nmi=%llu irq_enabled=%llu missing_regs=%llu changed_state=%llu calls=%llu local_errors=%llu pid_errors=%llu cpu_errors=%llu other_cpu_changes=%u last_ns=%llu last_pid=%llu last_cpu=%llu elapsed_ns=%llu errors=%u\n",mode,cpu,r.pid,r.fires,r.delivered,r.timeouts,r.not_nmi,r.irq_enabled,r.missing_regs,r.changed_state,c.calls,c.local_errors,c.pid_errors,c.cpu_errors,wrong,c.last_ns,c.last_pid,c.last_cpu,r.elapsed_ns,bad);
 }
 info={};size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 2;failures+=info.recursion_misses!=0;
 printf("PX3_NMICTX_DONE native_calls=256 compiled_calls=256 delivered=512 recursion_misses=%llu failures=%u\n",info.recursion_misses,failures);
 close(link);close(dev);bpf_object__close(o);return failures!=0;
}
