// SPDX-License-Identifier: GPL-2.0-only
/* Focused verifier tests: deep ancestor reads and reused liveness instances. */
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#define I(C,D,S,O,V) ((struct bpf_insn){.code=(C),.dst_reg=(D),.src_reg=(S),.off=(O),.imm=(V)})
#define PUT(C,D,S,O,V) code[n++]=I(C,D,S,O,V)
struct test {const char *name;int offset,halves,reuse,variable,invalid,logging;};
static const struct test tests[]={
 {"deep_quiet",8,0,0,0,0,0},
 {"deep_logged",8,0,0,0,0,2},
 {"high_slot",7680,0,0,0,0,2},
 {"cross_word_halves",260,1,0,0,0,2},
 {"reused_callee",8,0,1,0,0,2},
 {"variable_ancestor",8,0,0,1,0,2},
 {"out_of_bounds",8,0,0,0,1,2},
 {"variable_out_of_bounds",8,0,0,1,1,2},
};
int main(void)
{
 static char log[2<<20];
 puts("case,verdict,tier,run_result,elapsed_ns");
 for(unsigned t=0;t<sizeof(tests)/sizeof(*tests);t++) {
  const struct test *test=&tests[t];struct bpf_insn code[128];int n=0,calls[2],nc=0;
  if(test->variable) {
   PUT(BPF_LDX|BPF_DW|BPF_MEM,2,1,0,0);
   PUT(BPF_ALU64|BPF_AND|BPF_K,2,0,0,1);
   PUT(BPF_ALU64|BPF_LSH|BPF_K,2,0,0,3);
   if(!test->invalid)PUT(BPF_ALU64|BPF_NEG,2,0,0,0);
  }
  if(test->halves) {
   PUT(BPF_ST|BPF_W|BPF_MEM,10,0,-test->offset,42);
   PUT(BPF_ST|BPF_W|BPF_MEM,10,0,-test->offset+4,0);
  } else PUT(BPF_ST|BPF_DW|BPF_MEM,10,0,-test->offset,42);
  if(test->reuse || test->variable)PUT(BPF_ST|BPF_DW|BPF_MEM,10,0,-16,43);
  PUT(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
  PUT(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,test->invalid && !test->variable?0:-test->offset);
  if(test->variable)PUT(BPF_ALU64|BPF_ADD|BPF_X,1,2,0,0);
  calls[nc++]=n;PUT(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,0);
  if(test->reuse) {
   PUT(BPF_ALU64|BPF_MOV|BPF_X,6,0,0,0);
   PUT(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
   PUT(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-16);
   calls[nc++]=n;PUT(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,0);
   PUT(BPF_ALU64|BPF_ADD|BPF_X,0,6,0,0);
  }
  PUT(BPF_JMP|BPF_EXIT,0,0,0,0);
  for(int c=0;c<nc;c++)code[calls[c]].imm=n-calls[c]-1;
  for(int depth=0;depth<6;depth++) {
   PUT(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2);
   PUT(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,1);
   PUT(BPF_JMP|BPF_EXIT,0,0,0,0);
  }
  if(test->halves) {
   PUT(BPF_LDX|BPF_W|BPF_MEM,0,1,0,0);
   PUT(BPF_LDX|BPF_W|BPF_MEM,2,1,4,0);
   PUT(BPF_ALU64|BPF_LSH|BPF_K,2,0,0,32);
   PUT(BPF_ALU64|BPF_OR|BPF_X,0,2,0,0);
  } else PUT(BPF_LDX|BPF_DW|BPF_MEM,0,1,0,0);
  PUT(BPF_JMP|BPF_EXIT,0,0,0,0);
  struct bpf_prog_load_opts opts={.sz=sizeof(opts),.prog_flags=BPF_F_SLEEPABLE|BPF_F_ANY_ALIGNMENT,
   .log_level=test->logging,.log_buf=log,.log_size=sizeof(log)};
  struct timespec before,after;clock_gettime(CLOCK_MONOTONIC,&before);
  int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"live_masks","GPL",code,n,&opts);
  char path[160];snprintf(path,sizeof(path),"/output/%s.verifier",test->name);FILE *file=fopen(path,"w");
  if(!file)return 6;fputs(log,file);fclose(file);
  struct bpf_prog_info info={};unsigned size=sizeof(info),result=0;
  if((fd<0)!=test->invalid){fprintf(stderr,"%s: unexpected load result %d\n",test->name,fd);return 2;}
  if(fd>=0) {
   if(bpf_prog_get_info_by_fd(fd,&info,&size) || info.tier!=BPF_PROG_TIER_VERIFIED || !info.verified_insns)return 3;
   for(unsigned long input=0;input<=(unsigned)test->variable;input++) {
    struct bpf_test_run_opts run={.sz=sizeof(run),.ctx_in=&input,.ctx_size_in=sizeof(input)};
    if(bpf_prog_test_run_opts(fd,&run))return 4;
    result=run.retval;
    if(result!=(test->reuse?97:48+(test->variable?input:0)))return 5;
   }
   close(fd);
  }
  clock_gettime(CLOCK_MONOTONIC,&after);
  long long elapsed=(long long)(after.tv_sec-before.tv_sec)*1000000000LL+after.tv_nsec-before.tv_nsec;
  if(fd<0)printf("%s,rejected,,,%lld\n",test->name,elapsed);
  else printf("%s,verified,%u,%u,%lld\n",test->name,info.tier,result,elapsed);
  fflush(stdout);
  log[0]=0;
 }
 return 0;
}
