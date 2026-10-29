// SPDX-License-Identifier: GPL-2.0-only
/* Follow one ancestor stack pointer through the maximum static call depth. */
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <unistd.h>

#define I(C,D,S,O,V) { .code=(C), .dst_reg=(D), .src_reg=(S), .off=(O), .imm=(V) }

int main(void)
{
 struct bpf_insn code[] = {
  I(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0),
  I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8),
  I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,42),
  I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),
  I(BPF_JMP|BPF_EXIT,0,0,0,0),
#define STEP I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2), \
             I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,1), I(BPF_JMP|BPF_EXIT,0,0,0,0)
  STEP, STEP, STEP, STEP, STEP, STEP,
  I(BPF_LDX|BPF_DW|BPF_MEM,0,1,0,0), I(BPF_JMP|BPF_EXIT,0,0,0,0),
 };
 static char log[1024*1024];
 for (int out_of_bounds=0; out_of_bounds<2; out_of_bounds++) {
  if (out_of_bounds)
   code[1].imm=0;
  struct bpf_prog_load_opts opts={.sz=sizeof(opts), .prog_flags=BPF_F_SLEEPABLE, .log_level=2,
   .log_buf=log, .log_size=sizeof(log)};
  int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"deep_stack","GPL",code,
                       sizeof(code)/sizeof(code[0]),&opts);
  FILE *out=fopen(out_of_bounds?"/output/out_of_bounds.log":"/output/initialized.log","w");
  if (!out) return 1;
  fputs(log,out); fclose(out);
  if (out_of_bounds) {
   if (fd>=0) { close(fd); return 2; }
   puts("out_of_bounds_rejected");
  } else {
   struct bpf_prog_info info={}; unsigned size=sizeof(info);
   if (fd<0 || bpf_prog_get_info_by_fd(fd,&info,&size) ||
       info.tier!=BPF_PROG_TIER_VERIFIED || !info.verified_insns) return 3;
   unsigned long input=0;
   struct bpf_test_run_opts run={.sz=sizeof(run),.ctx_in=&input,.ctx_size_in=sizeof(input)};
   if (bpf_prog_test_run_opts(fd,&run) || run.retval!=48) return 4;
   close(fd); puts("initialized_verified_return_48");
  }
 }
 return 0;
}
