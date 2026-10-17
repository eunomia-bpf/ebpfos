// SPDX-License-Identifier: GPL-2.0-only
// One boundary family: native Linux's existing syscall caller versus verified
// eBPF's direct native put_timespec64 call, including complete accessible bytes.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <errno.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
struct request { uint64_t address; int64_t seconds,nanoseconds,result; };
static struct bpf_insn program[40];static unsigned used;
static void emit(unsigned code,unsigned dst,unsigned src,int off,int imm)
{ program[used++]=(struct bpf_insn){.code=code,.dst_reg=dst,.src_reg=src,.off=off,.imm=imm}; }
static int load(unsigned id,int kernel_pointer,const char *path)
{
 used=0;
 emit(BPF_ALU64|BPF_MOV|BPF_X,6,1,0,0);
 emit(BPF_LDX|BPF_DW|BPF_MEM,2,6,8,0);
 emit(BPF_STX|BPF_DW|BPF_MEM,10,2,-16,0);
 emit(BPF_LDX|BPF_DW|BPF_MEM,2,6,16,0);
 emit(BPF_STX|BPF_DW|BPF_MEM,10,2,-8,0);
 emit(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
 emit(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-16);
 if(kernel_pointer)emit(BPF_ALU64|BPF_MOV|BPF_X,2,1,0,0);
 else emit(BPF_LDX|BPF_DW|BPF_MEM,2,6,0,0);
 emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,id);
 emit(BPF_JMP|BPF_EXIT,0,0,0,0);
 char *log=calloc(1,131072);
 LIBBPF_OPTS(bpf_prog_load_opts,opts,.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT,
             .log_buf=log,.log_size=131072,.log_level=1);
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"user_forward","GPL",program,used,&opts);
 FILE *output=fopen(path,"w");if(!output)exit(2);fprintf(output,"fd=%d errno=%d\n%s",fd,errno,log);fclose(output);free(log);return fd;
}
int main(int argc,char **argv)
{
 if(argc!=3)return 2;int expect_refusal=!strcmp(argv[2],"before");
 struct btf *btf=btf__load_vmlinux_btf();if(libbpf_get_error(btf))return 2;
 int id=btf__find_by_name_kind(btf,"put_timespec64",BTF_KIND_FUNC);if(id<=0)return 2;
 char path[512];snprintf(path,sizeof(path),"%s/negative.verifier",argv[1]);
 int negative=load(id,1,path);
 if(negative>=0){close(negative);if(!expect_refusal){fprintf(stderr,"kernel pointer incorrectly accepted as user address\n");return 1;}}
 snprintf(path,sizeof(path),"%s/family.verifier",argv[1]);int fd=load(id,0,path);
 if(expect_refusal){if(fd>=0){close(fd);return 1;}puts("BEFORE_EXPECTED_REFUSAL");return 0;}
 if(fd<0){fprintf(stderr,"scalar user address still refused\n");return 1;}
 struct sched_param priority={.sched_priority=1};if(sched_setscheduler(0,SCHED_RR,&priority)){perror("SCHED_RR");return 1;}
 long page=sysconf(_SC_PAGESIZE);size_t bytes=3*page;
 unsigned char *mapping=mmap(NULL,5*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(mapping==MAP_FAILED || mprotect(mapping+page,bytes,PROT_READ|PROT_WRITE))return 1;
 unsigned char *buffer=mapping+page,*initial=malloc(bytes),*native=malloc(bytes);if(!initial||!native)return 1;
 puts("case,destination_kind,native_result,bpf_result,byte_differences,request_differences");
 for(unsigned trial=0;trial<4096;trial++) {
  struct timespec interval;if(syscall(SYS_sched_rr_get_interval,0,&interval))return 1;
  uintptr_t destinations[]={ (uintptr_t)buffer,(uintptr_t)buffer+1,(uintptr_t)buffer+7,
   (uintptr_t)buffer+page-8,(uintptr_t)buffer+bytes-16,(uintptr_t)buffer+bytes-8,
   (uintptr_t)buffer+bytes-1,(uintptr_t)buffer+bytes,(uintptr_t)buffer-1,0,1,
   UINT64_C(0xffff888000000000),UINT64_MAX };
  unsigned kind=trial%(sizeof(destinations)/sizeof(destinations[0]));
  for(size_t n=0;n<bytes;n++)initial[n]=(unsigned char)(trial*37+n*13);
  memcpy(buffer,initial,bytes);errno=0;
  long rc=syscall(SYS_sched_rr_get_interval,0,(void *)destinations[kind]);
  int result=rc ? -errno : 0;memcpy(native,buffer,bytes);memcpy(buffer,initial,bytes);
  struct request input={destinations[kind],interval.tv_sec,interval.tv_nsec,INT64_C(0x123456789abcdef)},output=input;
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&output,.ctx_size_in=sizeof(output));
  if(bpf_prog_test_run_opts(fd,&run)){perror("syscall test run");return 1;}
  unsigned differences=0;for(size_t n=0;n<bytes;n++)differences+=native[n]!=buffer[n];
  unsigned requests=memcmp(&output,&input,sizeof(input))!=0;
  int returned=(int32_t)run.retval;
  printf("%u,%u,%d,%d,%u,%u\n",trial,kind,result,returned,differences,requests);
  if(returned!=result || differences || requests){fprintf(stderr,"difference case=%u\n",trial);return 1;}
 }
 struct bpf_prog_info count={};unsigned size=sizeof(count);if(bpf_prog_get_info_by_fd(fd,&count,&size))return 1;
 void *jit=calloc(count.jited_prog_len,1);uint64_t address=0;
 struct bpf_prog_info info={.jited_prog_len=count.jited_prog_len,.jited_prog_insns=(unsigned long)jit,
                           .nr_jited_ksyms=1,.jited_ksyms=(unsigned long)&address};
 if(!jit || bpf_prog_get_info_by_fd(fd,&info,&size))return 1;
 snprintf(path,sizeof(path),"%s/family.jit",argv[1]);FILE *out=fopen(path,"wb");
 if(!out || fwrite(jit,1,info.jited_prog_len,out)!=info.jited_prog_len || fclose(out))return 1;
 fprintf(stderr,"USER_FORWARD_COMPARISONS 4096 mismatches=0 user_bytes=%zu jit_address=%llu jit_bytes=%u native_btf_id=%d\n",bytes,(unsigned long long)address,info.jited_prog_len,id);
 free(jit);free(initial);free(native);munmap(mapping,5*page);close(fd);btf__free(btf);return 0;
}
