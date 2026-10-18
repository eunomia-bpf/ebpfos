// SPDX-License-Identifier: GPL-2.0-only
// Ordinary BPF load workload for matched native/compiled verifier calls.
// Programs are only submitted to the verifier; none are executed or attached.
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define INSN(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static int load(unsigned mask, unsigned width, int expected)
{
 struct bpf_insn program[] = {
  INSN(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0),
  INSN(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_prandom_u32),
  INSN(BPF_ALU64|BPF_MOV|BPF_X,6,0,0,0),
  INSN(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_prandom_u32),
  INSN(BPF_ALU64|BPF_MOV|BPF_X,2,0,0,0),
  INSN(BPF_ALU64|BPF_MOV|BPF_X,0,6,0,0),
  INSN(BPF_ALU64|BPF_AND|BPF_K,0,0,0,mask),
  INSN(BPF_ALU64|BPF_AND|BPF_K,2,0,0,mask),
  INSN(BPF_JMP|BPF_JEQ|BPF_X,0,2,1,0),
  INSN(BPF_ALU64|BPF_XOR|BPF_K,0,0,0,0),
  INSN(BPF_ALU64|BPF_MUL|BPF_K,0,0,0,width),
  INSN(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0),
  INSN(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8),
  INSN(BPF_ALU64|BPF_ADD|BPF_X,1,0,0,0),
  INSN(BPF_LDX|BPF_MEM|(width==8?BPF_DW:width==4?BPF_W:width==2?BPF_H:BPF_B),0,1,0,0),
  INSN(BPF_JMP|BPF_EXIT,0,0,0,0),
 };
 union bpf_attr request;
 char log[16384]={0};
 memset(&request,0,sizeof(request));
 request.prog_type=BPF_PROG_TYPE_SYSCALL;
 request.prog_flags=BPF_F_SLEEPABLE;
 request.insn_cnt=sizeof(program)/sizeof(program[0]);
 request.insns=(uintptr_t)program;request.license=(uintptr_t)"GPL";
 request.log_buf=(uintptr_t)log;request.log_size=sizeof(log);request.log_level=1;
 int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&request,sizeof(request));
 if(fd<0 && expected)fprintf(stderr,"BPF load errno=%d: %s\n",errno,log);
 if(fd>=0)close(fd);
 return fd>=0;
}
int main(void)
{
 unsigned accepted=0,rejected=0,checks=0;
 for(unsigned repeat=0;repeat<16;++repeat)
  for(unsigned width=1;width<=8;width*=2)
   for(unsigned mask=0;mask<=15;mask=mask*2+1) {
    int expected=(mask+1)*width<=8,actual=load(mask,width,expected);
    if(actual!=expected) {
     fprintf(stderr,"BPF load mismatch width=%u mask=%u expected=%d got=%d\n",width,mask,expected,actual);
     return 1;
    }
    accepted+=actual;rejected+=!actual;++checks;
   }
 printf("bpf-admission checks=%u accepted=%u rejected=%u\n",checks,accepted,rejected);
 return 0;
}
