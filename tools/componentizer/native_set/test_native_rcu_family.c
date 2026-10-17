// SPDX-License-Identifier: GPL-2.0-only
// One real native RCU lookup family. Invalid lifetime controls are load-only.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
static struct bpf_insn instructions[64];static unsigned count;
static const char *source_object;
static void emit(unsigned code,unsigned dst,unsigned src,int off,int imm)
{instructions[count++]=(struct bpf_insn){.code=code,.dst_reg=dst,.src_reg=src,.off=off,.imm=imm};}
static int load(unsigned function,unsigned lock,unsigned unlock,unsigned acquire,unsigned release,unsigned pid_offset,unsigned mode,const char *directory)
{
 count=0;
 emit(BPF_ALU64|BPF_MOV|BPF_X,6,1,0,0);
 if(mode)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock);
 if(mode==4)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock);
 emit(BPF_LDX|BPF_W|BPF_MEM,1,6,0,0);
 emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,function);
 emit(BPF_ALU64|BPF_MOV|BPF_X,7,0,0,0);
 if(mode==2 || mode==4 || mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);
 if(mode==5)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock);
 unsigned branch=count;emit(BPF_JMP|BPF_JEQ|BPF_K,7,0,0,0);
 unsigned acquired_missing=0;
 if(mode==3 || mode>=7) {
  emit(BPF_ALU64|BPF_MOV|BPF_X,1,7,0,0);
  emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,acquire);
  emit(BPF_ALU64|BPF_MOV|BPF_X,7,0,0,0);
  acquired_missing=count;emit(BPF_JMP|BPF_JEQ|BPF_K,7,0,0,0);
  emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);
 }
 emit(BPF_LDX|BPF_W|BPF_MEM,8,7,pid_offset,0);
 if(mode==2 || mode==3 || mode==5 || mode>=6) {
  emit(BPF_ALU64|BPF_MOV|BPF_X,1,7,0,0);
  if(mode==2 || mode==5) {
   emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,acquire);
   unsigned empty=count;emit(BPF_JMP|BPF_JEQ|BPF_K,0,0,0,0);
   emit(BPF_ALU64|BPF_MOV|BPF_X,1,0,0,0);
   emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release);
   instructions[empty].off=count-empty-1;
  } else if(mode!=9) {
   if(mode==8)emit(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,8);
   emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release);
   if(mode==7) {
    emit(BPF_ALU64|BPF_MOV|BPF_X,1,7,0,0);
    emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release);
   }
  }
 }
 unsigned jump=count;emit(BPF_JMP|BPF_JA,0,0,0,0);
 unsigned missing=count;emit(BPF_ALU64|BPF_MOV|BPF_K,8,0,0,0);
 if(mode==3 || mode>=7)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);
 unsigned join=count;
 instructions[branch].off=missing-branch-1;instructions[jump].off=join-jump-1;
 if(acquired_missing)instructions[acquired_missing].off=missing-acquired_missing-1;
 if(mode==1 || mode==4 || mode==5 || mode==6)emit(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock);
 emit(BPF_ALU64|BPF_MOV|BPF_X,0,8,0,0);
 emit(BPF_JMP|BPF_EXIT,0,0,0,0);
 char *log=calloc(1,131072);if(!log)exit(2);
 LIBBPF_OPTS(bpf_prog_load_opts,options,.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT,
     .log_buf=log,.log_size=131072,.log_level=2);
 int fd;
 if(source_object) {
  LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log,.kernel_log_size=131072,.kernel_log_level=2);
  struct bpf_object *object=bpf_object__open_file(source_object,&open);
  if(libbpf_get_error(object))fd=-1;
  else {
   char selected[32];snprintf(selected,sizeof(selected),"scope_case_%u",mode);
   struct bpf_program *program,*chosen=NULL;
   bpf_object__for_each_program(program,object) {
    int wanted=!strcmp(bpf_program__name(program),selected);
    bpf_program__set_autoload(program,wanted);
    if(wanted) {chosen=program;bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT);}
   }
   fd=chosen && !bpf_object__load(object) ? fcntl(bpf_program__fd(chosen),F_DUPFD_CLOEXEC,0):-1;
   int saved=errno;bpf_object__close(object);errno=saved;
  }
 } else fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"native_rcu","GPL",instructions,count,&options);
 int error=errno;
 char path[512];snprintf(path,sizeof(path),"%s/rcu-%u.verifier",directory,mode);
 FILE *out=fopen(path,"w");if(!out)exit(2);fprintf(out,"fd=%d errno=%d\n%s",fd,error,log);fclose(out);free(log);return fd;
}
int main(int argc,char **argv)
{
 if(argc<3 || argc>6)return 2;int after=!strcmp(argv[2],"after"),native_release=argc>=4;
 int preempt=argc==6 && !strcmp(argv[5],"--preempt");
 if(argc==6 && !preempt)return 2;
 if(argc>=5)source_object=argv[4];
 struct btf *types=btf__load_vmlinux_btf();if(libbpf_get_error(types))return 2;
 int function=btf__find_by_name_kind(types,"find_task_by_vpid",BTF_KIND_FUNC);
 int lock=btf__find_by_name_kind(types,"bpf_rcu_read_lock",BTF_KIND_FUNC);
 int unlock=btf__find_by_name_kind(types,"bpf_rcu_read_unlock",BTF_KIND_FUNC);
 int acquire=btf__find_by_name_kind(types,"bpf_task_acquire",BTF_KIND_FUNC);
 int release=btf__find_by_name_kind(types,native_release?argv[3]:"bpf_task_release",BTF_KIND_FUNC);
 int task=btf__find_by_name_kind(types,"task_struct",BTF_KIND_STRUCT);
 if(function<=0 || lock<=0 || unlock<=0 || task<=0 || acquire<=0 || release<=0)return 2;
 const struct btf_type *t=btf__type_by_id(types,task);const struct btf_member *m=btf_members(t);unsigned offset=0;
 for(unsigned n=0;n<btf_vlen(t);n++)if(!strcmp(btf__name_by_offset(types,m[n].name_off),"pid"))offset=btf_member_bit_offset(t,n)/8;
 if(!offset || offset>32767)return 2;
 char path[512];snprintf(path,sizeof(path),"%s/contexts.csv",argv[1]);FILE *out=fopen(path,"w");if(!out)return 2;
 fputs("context,expected_admission,admitted,load_only\n",out);int valid[6]={-1,-1,-1,-1,-1,-1},failures=0;
 const char *names[]={"outside_rcu","inside_rcu","acquire_after_unlock","reference_after_unlock","nested_outer_rcu","relock_expired_pointer","release_borrow","release_twice","release_interior","leaked_reference","leaked_preempt","unmatched_preempt_enable","nested_preempt_leak","sleep_inside_preempt","cross_call_borrow","cross_call_expired_acquire","cross_call_transfer","cross_call_leak","cross_call_relock_acquire","cross_call_nested","cross_call_untrusted_probe","cross_call_relock_probe"};
 for(unsigned mode=0;mode<(preempt?22:native_release?10:6);mode++) {
  int fd=load(function,lock,unlock,acquire,release,offset,mode,argv[1]);
  int expected=native_release?(mode==1 || mode==4 || (mode==3 && after)):(!after || mode==1 || mode==3 || mode==4);
  if(mode>=14)expected=mode==14 || mode==16 || mode==19 || mode==20 || mode==21;
  int slot=mode==1?0:mode==3?1:mode==4?2:mode==14?3:mode==16?4:mode==19?5:-1;
  fprintf(out,"%s,%d,%d,%d\n",names[mode],expected,fd>=0,slot<0);
  failures+=(fd>=0)!=expected;
  if(slot>=0)valid[slot]=fd;else if(fd>=0)close(fd);
 }
 fclose(out);if(valid[0]<0 || (valid[1]<0 && (!native_release || after)) || valid[2]<0 || failures)return 1;
 // Native gettid/child lifecycle is the oracle. Only the protected graph runs;
 // NULL and reaped-task PIDs exercise the native RCU lookup.
 puts("mode,case,kind,native_pid,bpf_pid,input_changed");
 for(unsigned variant=0;variant<6;variant++) {
 if(valid[variant]<0)continue;
 for(unsigned trial=0;trial<4096;trial++) {
  unsigned kind=trial%4;int pid=(int)syscall(SYS_gettid),expected=pid;
  if(kind==1){pid=INT32_MAX;expected=0;}
  if(kind==2){pid=fork();if(pid<0)return 2;if(!pid)_exit(0);if(waitpid(pid,NULL,0)!=pid)return 2;expected=0;}
  if(kind==3){pid=0;expected=0;}
  int saved=pid;
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&pid,.ctx_size_in=sizeof(pid));
  if(bpf_prog_test_run_opts(valid[variant],&run)){perror("RCU execution");return 1;}
  printf("%u,%u,%u,%d,%u,%d\n",variant,trial,kind,expected,run.retval,pid!=saved);
  if(run.retval!=(unsigned)expected || pid!=saved)return 1;
 }
 struct bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(valid[variant],&info,&size))return 1;
 unsigned bytes=info.jited_prog_len;unsigned char *code=malloc(bytes);uint64_t address=0;
 if(!code || !bytes)return 2;
 struct bpf_prog_info dump={};dump.jited_prog_len=bytes;
 dump.jited_prog_insns=(uint64_t)(uintptr_t)code;dump.nr_jited_ksyms=1;dump.jited_ksyms=(uint64_t)(uintptr_t)&address;
 size=sizeof(dump);
 if(bpf_prog_get_info_by_fd(valid[variant],&dump,&size)){perror("RCU JIT info");return 1;}
 if(dump.jited_prog_len!=bytes || !address)return 1;
 snprintf(path,sizeof(path),"%s/rcu-%u.jit",argv[1],variant);FILE *machine=fopen(path,"wb");
 if(!machine || fwrite(code,1,bytes,machine)!=bytes || fclose(machine))return 2;
 free(code);
 fprintf(stderr,"RCU_COMPARISONS mode=%u pairs=4096 mismatches=0 jit_bytes=%u jit_address=%llu native_btf_id=%d release_btf_id=%d pid_offset=%u\n",variant,bytes,(unsigned long long)address,function,release,offset);
 }
 for(unsigned n=0;n<6;n++)if(valid[n]>=0)close(valid[n]);btf__free(types);return 0;
}
