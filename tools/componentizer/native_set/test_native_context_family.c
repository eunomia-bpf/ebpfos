// SPDX-License-Identifier: GPL-2.0-only
// One native boundary family. Unsafe-context controls are load-only; the
// separate source lifetime/copy families execute their valid contexts.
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
static int load(unsigned function,unsigned lock,unsigned unlock,unsigned disable,unsigned enable,
    unsigned irq_save,unsigned irq_restore,unsigned target,unsigned mode,int noargs,const char *directory)
{
 count=0;
 if(mode==2 || mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock);
 if(mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock);
 if(mode==3 || mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,disable);
 if(mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,disable);
 if(mode==4) {
  emit(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
  emit(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-24);
  emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,irq_save);
 }
 if(!noargs) {
  emit(BPF_ST|BPF_DW|BPF_MEM,10,0,-16,0);
  emit(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1);
  emit(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
  emit(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-16);
  emit(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,0);
 }
 emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,function);
 if(noargs)emit(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
 if(mode>=2)emit(BPF_ALU64|BPF_MOV|BPF_X,6,0,0,0);
 if(mode==4) {
  emit(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0);
  emit(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-24);
  emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,irq_restore);
 }
 if(mode==3 || mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,enable);
 if(mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,enable);
 if(mode==2 || mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);
 if(mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);
 if(mode>=2)emit(BPF_ALU64|BPF_MOV|BPF_X,0,6,0,0);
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
 if(argc!=3 && argc!=4)return 2;int after=!strcmp(argv[2],"after"),noargs=argc==4;
 struct btf *types=btf__load_vmlinux_btf();if(libbpf_get_error(types))return 2;
 int function=btf__find_by_name_kind(types,noargs?argv[3]:"put_timespec64",BTF_KIND_FUNC);
 int lock=btf__find_by_name_kind(types,"bpf_rcu_read_lock",BTF_KIND_FUNC);
 int unlock=btf__find_by_name_kind(types,"bpf_rcu_read_unlock",BTF_KIND_FUNC);
 int disable=btf__find_by_name_kind(types,"bpf_preempt_disable",BTF_KIND_FUNC);
 int enable=btf__find_by_name_kind(types,"bpf_preempt_enable",BTF_KIND_FUNC);
 int irq_save=btf__find_by_name_kind(types,"bpf_local_irq_save",BTF_KIND_FUNC);
 int irq_restore=btf__find_by_name_kind(types,"bpf_local_irq_restore",BTF_KIND_FUNC);
 int target=btf__find_by_name_kind(types,"sched_clock",BTF_KIND_FUNC);
 if(function<=0 || lock<=0 || unlock<=0 || target<=0)return 2;
 if(noargs && (disable<=0 || enable<=0 || irq_save<=0 || irq_restore<=0))return 2;
 if(noargs) {
  const struct btf_type *f=btf__type_by_id(types,function),*p=btf__type_by_id(types,f->type);
  if(!btf_is_func_proto(p) || btf_vlen(p) || p->type)return 2;
 }
 int failures=0;
 puts("context,expected_admission,admitted,executed");
 const char *names[]={"non_sleepable","sleepable","sleepable_in_rcu","sleepable_in_preempt","sleepable_irqs_disabled","sleepable_nested_rcu_preempt"};
 for(unsigned mode=0;mode<(noargs?6:3);++mode) {
  int fd=load(function,lock,unlock,disable,enable,irq_save,irq_restore,target,mode,noargs,argv[1]);int expected=!after || mode==1;
  printf("%s,%d,%d,0\n",names[mode],expected,fd>=0);
  failures+=(fd>=0)!=expected;
  // These are admission controls, never an execution of the old unsafe path.
  if(fd>=0) {
   if(mode==1) {
    struct bpf_prog_info info={};unsigned size=sizeof(info);
    if(bpf_prog_get_info_by_fd(fd,&info,&size))return 1;
    printf("jit_bytes,%u,%u,0\n",info.jited_prog_len,info.jited_prog_len);
    if(info.jited_prog_len) {
     unsigned bytes=info.jited_prog_len;void *code=malloc(bytes);uint64_t address=0;
     if(!code)return 2;
     struct bpf_prog_info dump_info={};dump_info.jited_prog_len=bytes;
     dump_info.jited_prog_insns=(uint64_t)(uintptr_t)code;
     dump_info.nr_jited_ksyms=1;dump_info.jited_ksyms=(uint64_t)(uintptr_t)&address;size=sizeof(dump_info);
     if(bpf_prog_get_info_by_fd(fd,&dump_info,&size)) {perror("context JIT export");return 2;}
     if(dump_info.jited_prog_len!=bytes || !address)return 2;
     char path[512];snprintf(path,sizeof(path),"%s/context-1.jit",argv[1]);FILE *dump=fopen(path,"wb");
     if(!dump || fwrite(code,1,bytes,dump)!=bytes || fclose(dump))return 2;
     free(code);snprintf(path,sizeof(path),"%s/context-1.address",argv[1]);dump=fopen(path,"w");
     if(!dump || fprintf(dump,"%llu\n",(unsigned long long)address)<0 || fclose(dump))return 2;
    }
   }
   close(fd);
  }
 }
 btf__free(types);return !!failures;
}
