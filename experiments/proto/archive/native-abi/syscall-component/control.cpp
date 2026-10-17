// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cerrno>
#include <chrono>
#include <fstream>
using Clock=std::chrono::steady_clock;
static unsigned long long ticks(){unsigned a,d;asm volatile("lfence;rdtsc":"=a"(a),"=d"(d)::"memory");return ((unsigned long long)d<<32)|a;}
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0) {bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
static int reject(const char *name,short offset,bool dereference) {
 bpf_insn code[3]={I(BPF_LDX|BPF_W|BPF_MEM,0,1,offset),I(BPF_JMP|BPF_EXIT),I(BPF_JMP|BPF_EXIT)};
 if(dereference)code[1]=I(BPF_LDX|BPF_W|BPF_MEM,0,0);
 static char log[1<<20];LIBBPF_OPTS(bpf_prog_load_opts,opts,.log_level=2,.log_size=sizeof(log),.log_buf=log);
 int fd=bpf_prog_load(BPF_PROG_TYPE_SOCKET_FILTER,name,"GPL",code,dereference?3:2,&opts);
 std::ofstream(std::string("/")+name+".log")<<log;
 printf("PX3_CONTEXT case=%s admitted=%d errno=%d\n",name,fd>=0,errno);
 if(fd>=0){close(fd);return 1;}return 0;
}
int main(){
 static char log[1<<20];LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *obj=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(obj))return 2;
 int err=bpf_object__load(obj);std::ofstream("/verifier.log")<<log;if(err)return 2;
 int prog=bpf_program__fd(bpf_object__next_program(obj,nullptr));
 bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(prog,&info,&size))return 2;
 printf("PX3_COMPONENT insns=%u jit_bytes=%u prog_type=%u\n",info.xlated_prog_len/8,info.jited_prog_len,info.type);
 int fd=open("/dev/px3-syscall",O_RDWR);if(fd<0||ioctl(fd,_IO(0xf5,1),prog)) {perror("bind");return 2;}
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity)){perror("affinity");return 2;}
 printf("PX3_BOUND fd=%d cpus=%ld\n",fd,sysconf(_SC_NPROCESSORS_ONLN));
 unsigned bad=reject("ctx_outside",4096,false)+reject("scalar_ptr",0,true);
 for(unsigned i=0;i<4096;++i){unsigned argument=i*7919;long a=ioctl(fd,_IO(0xf5,2),argument),b=ioctl(fd,_IO(0xf5,3),argument);unsigned wanted=((argument*33)^7)&0x7fffffff;if(a!=wanted||b!=wanted)++bad;}
 for(unsigned round=0;round<11;++round)for(unsigned mode=0;mode<2;++mode){
  unsigned long sum=0;auto start=Clock::now();auto cycle=ticks();
  for(unsigned i=0;i<20000;++i){int v=ioctl(fd,_IO(0xf5,mode+2),i);if(v<0){perror("run ioctl");return 2;}sum+=v;}
  auto elapsed=ticks()-cycle;auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
  printf("PX3_ENTRY round=%u mode=%u calls=20000 ns=%lld tsc_ticks=%llu checksum=%lu\n",round,mode,(long long)ns,elapsed,sum);
 }
 if(ioctl(fd,_IO(0xf5,4),0))return 2;
 printf("PX3_SYSCALL_DONE inputs=4096 mismatches=%u\n",bad);close(fd);bpf_object__close(obj);return bad!=0;
}
