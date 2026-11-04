// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cerrno>
#include <fstream>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0) {bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
int main(){
 static char log[1<<20];LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *obj=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(obj))return 2;
 int err=bpf_object__load(obj);std::ofstream("/verifier.log")<<log;if(err)return 2;
 int prog=bpf_program__fd(bpf_object__next_program(obj,nullptr));
 bpf_insn code[]={I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),I(BPF_JMP|BPF_EXIT)};
 LIBBPF_OPTS(bpf_prog_load_opts,sleepopts,.prog_flags=BPF_F_SLEEPABLE,.log_level=2,.log_size=sizeof(log),.log_buf=log);
 int sleep=bpf_prog_load(BPF_PROG_TYPE_SOCKET_FILTER,"sleepable","GPL",code,2,&sleepopts);
 std::ofstream("/sleepable.log")<<log;printf("PX3_SLEEPABLE admitted=%d errno=%d\n",sleep>=0,errno);if(sleep>=0){close(sleep);return 2;}
 cpu_set_t set;CPU_ZERO(&set);CPU_SET(0,&set);if(sched_setaffinity(0,sizeof(set),&set))return 2;
 int fd=open("/dev/px3-interrupt",O_RDWR);if(fd<0||ioctl(fd,_IO(0xf6,1),prog))return 2;
 for(unsigned i=0;i<15000;++i){int done=ioctl(fd,_IO(0xf6,2),0);if(done<0)return 2;if(done){puts("PX3_INTERRUPT_DONE");close(fd);bpf_object__close(obj);return 0;}usleep(1000);}
 return 2;
}
