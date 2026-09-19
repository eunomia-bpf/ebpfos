// Minimal: does a may_goto loop iterate at all on this kernel?
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static char log_buffer[65536];
static int bpf(int cmd, union bpf_attr *a){ return syscall(__NR_bpf,cmd,a,sizeof(*a)); }
int main(void){
  union bpf_attr a={0}; struct bpf_insn c[16]; int n=0;
  /* r0 = 0 (count); L: r0 += 1; may_goto END; goto L; END: exit */
  c[n++]=I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
  int L=n;
  c[n++]=I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,1);
  int mg=n;
  c[n++]=I(BPF_JMP|BPF_JCOND,0,BPF_MAY_GOTO,1,0);   /* off=1 -> runtime target mg+2 */
  /* backedge to L. The offset must come from the index this instruction
   * occupies: `L-(n)` inside the push reads n unsequenced against the
   * increment. It happens to evaluate correctly on this toolchain, but the
   * sibling probes' `L-(n+1)` form compiled to a target one instruction low
   * (9bb94a2, 5049ad1), so save the index explicitly. */
  int backedge=n;
  c[n++]=I(BPF_JMP|BPF_JA,0,0,L-(backedge+1),0);    /* backedge to L */
  c[n++]=I(BPF_JMP|BPF_EXIT,0,0,0,0);
  (void)mg; (void)n;
  memset(&a,0,sizeof(a)); memset(log_buffer,0,sizeof(log_buffer));
  a.prog_type=BPF_PROG_TYPE_SYSCALL; a.prog_flags=BPF_F_SLEEPABLE;
  a.insn_cnt=n; a.insns=(unsigned long)c; a.license=(unsigned long)"GPL";
  a.log_buf=(unsigned long)log_buffer; a.log_size=sizeof(log_buffer); a.log_level=1;
  int fd=bpf(BPF_PROG_LOAD,&a);
  printf("load_fd=%d errno=%d\n",fd,fd<0?errno:0);
  if(fd<0){ printf("%s\n",log_buffer); return 1; }
  struct bpf_prog_info info={0};
  memset(&a,0,sizeof(a)); a.info.bpf_fd=fd; a.info.info_len=sizeof(info); a.info.info=(unsigned long)&info;
  bpf(BPF_OBJ_GET_INFO_BY_FD,&a);
  printf("jited=%u\n",info.jited_prog_len);
  memset(&a,0,sizeof(a)); a.test.prog_fd=fd;
  if(bpf(BPF_PROG_TEST_RUN,&a)){ printf("test-run errno=%d\n",errno); return 1; }
  printf("iterations=%u\n",a.test.retval);
  puts("MAY_GOTO_LOOP_PROBE_DONE");
  return 0;
}
