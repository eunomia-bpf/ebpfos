// SPDX-License-Identifier: GPL-2.0-only
// One actual linked-set boundary in three contexts. Unsafe-context controls
// are load-only; the separate user-copy family executes the valid context.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static struct bpf_insn instructions[32];static unsigned count;
static void emit(unsigned code,unsigned dst,unsigned src,int off,int imm)
{instructions[count++]=(struct bpf_insn){.code=code,.dst_reg=dst,.src_reg=src,.off=off,.imm=imm};}
static int load(unsigned function,unsigned lock,unsigned unlock,unsigned target,unsigned mode,const char *directory)
{
 count=0;
 if(mode==2)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock);
 emit(BPF_ST|BPF_DW|BPF_MEM,10,0,-16,0);
 emit(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1);
 emit(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
 emit(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-16);
 emit(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,0);
 emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,function);
 if(mode==2){emit(BPF_ALU64|BPF_MOV|BPF_X,6,0,0,0);emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);emit(BPF_ALU64|BPF_MOV|BPF_X,0,6,0,0);}
 emit(BPF_JMP|BPF_EXIT,0,0,0,0);
 char *log=calloc(1,131072);if(!log)exit(2);
 LIBBPF_OPTS(bpf_prog_load_opts,options,.prog_flags=BPF_F_EBPFOS_COMPONENT|(mode?BPF_F_SLEEPABLE:0),
     .expected_attach_type=mode?0:BPF_TRACE_REPLACE,.attach_btf_id=mode?0:target,
     .log_buf=log,.log_size=131072,.log_level=1);
 enum bpf_prog_type type=mode?BPF_PROG_TYPE_SYSCALL:BPF_PROG_TYPE_TRACING;
 int fd=bpf_prog_load(type,"native_context","GPL",instructions,count,&options);int error=errno;
 char path[512];snprintf(path,sizeof(path),"%s/context-%u.verifier",directory,mode);
 FILE *output=fopen(path,"w");if(!output)exit(2);fprintf(output,"fd=%d errno=%d\n%s",fd,error,log);fclose(output);free(log);
 return fd;
}
int main(int argc,char **argv)
{
 if(argc!=3)return 2;int after=!strcmp(argv[2],"after");
 struct btf *types=btf__load_vmlinux_btf();if(libbpf_get_error(types))return 2;
 int function=btf__find_by_name_kind(types,"put_timespec64",BTF_KIND_FUNC);
 int lock=btf__find_by_name_kind(types,"bpf_rcu_read_lock",BTF_KIND_FUNC);
 int unlock=btf__find_by_name_kind(types,"bpf_rcu_read_unlock",BTF_KIND_FUNC);
 int target=btf__find_by_name_kind(types,"sched_clock",BTF_KIND_FUNC);
 if(function<=0 || lock<=0 || unlock<=0 || target<=0)return 2;
 int failures=0;
 puts("context,expected_admission,admitted,executed");
 for(unsigned mode=0;mode<3;++mode) {
  int fd=load(function,lock,unlock,target,mode,argv[1]);int expected=!after || mode==1;
  printf("%s,%d,%d,0\n",mode==0?"non_sleepable":mode==1?"sleepable":"sleepable_in_rcu",expected,fd>=0);
  failures+=(fd>=0)!=expected;
  // These are admission controls, never an execution of the old unsafe path.
  if(fd>=0) {
   if(mode==1) {
    struct bpf_prog_info info={};unsigned size=sizeof(info);
    if(bpf_prog_get_info_by_fd(fd,&info,&size))return 1;
    printf("jit_bytes,%u,%u,0\n",info.jited_prog_len,info.jited_prog_len);
   }
   close(fd);
  }
 }
 btf__free(types);return !!failures;
}
