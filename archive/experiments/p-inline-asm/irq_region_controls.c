/* SPDX-License-Identifier: GPL-2.0-only */
/* Load-only checks: never execute an admitted or rejected control. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static char verifier_log[4*1024*1024];
struct program { struct bpf_insn insns[32]; unsigned count; };

static void instruction(struct program *p,unsigned code,unsigned dst,
                        unsigned src,short offset,int immediate)
{
 p->insns[p->count++]=(struct bpf_insn){
  .code=code,.dst_reg=dst,.src_reg=src,.off=offset,.imm=immediate};
}
static void kop(struct program *p,unsigned id)
{
 /* The payload is this descriptor's runtime BTF ID, packed in the L1
  * sidecar layout; this is not a write to the apparent dst register. */
 instruction(p,BPF_ALU64|BPF_MOV|BPF_K,id&15,BPF_PSEUDO_KOP_SIDECAR,
             (id>>4)&65535,id>>20);
 instruction(p,BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KOP_CALL,0,id);
}
static void move(struct program *p,unsigned dst,unsigned src)
{
 instruction(p,BPF_ALU64|BPF_MOV|BPF_X,dst,src,0,0);
}
static void slot(struct program *p,short offset)
{
 move(p,1,10);instruction(p,BPF_ALU64|BPF_ADD|BPF_K,1,0,0,offset);
}
static void one_region(struct program *p,unsigned save_id,unsigned restore_id)
{
 slot(p,-8);kop(p,save_id);slot(p,-8);kop(p,restore_id);
}
static int contains(const char *line,size_t length,const char *needle)
{
 const char *found=strstr(line,needle);
 return found && (size_t)(found-line)+strlen(needle)<=length;
}
static void fragment(const char *log,int admitted)
{
 const char *selected=log,*line=log;
 size_t length=0;
 while (*line) {
  const char *end=strchr(line,'\n');
  size_t n=end?(size_t)(end-line):strlen(line);
  if (n && ((admitted && contains(line,n,"processed ")) ||
      (!admitted && (contains(line,n,"Unreleased reference") ||
       contains(line,n,"KOperation btf_id") || contains(line,n,"!read_ok") ||
       contains(line,n,"invalid ") || contains(line,n,"cannot ") ||
       contains(line,n,"expected") || contains(line,n,"must ") ||
       contains(line,n,"access beyond "))))) {
   selected=line; length=n;
  }
  if (!end) break;
  line=end+1;
 }
 if (!length) { const char *end=strchr(selected,'\n'); length=end?(size_t)(end-selected):strlen(selected); }
 putchar('"');
 for (size_t i=0;i<length;++i) {
  if (selected[i]=='"') putchar('"');
  if (selected[i]!='\r') putchar(selected[i]);
 }
 putchar('"');
}
static int load_control(FILE *logs,const char *name,struct program *p,int expected)
{
 struct bpf_prog_load_opts options={
  .sz=sizeof(options),.prog_flags=BPF_F_SLEEPABLE,
  .log_level=2,.log_size=sizeof(verifier_log),.log_buf=verifier_log};
 instruction(p,BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
 instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
 memset(verifier_log,0,sizeof(verifier_log));
 errno=0;
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"irq_control","GPL",
                      p->insns,p->count,&options);
 int error=fd<0?errno:0,admitted=fd>=0;
 fprintf(logs,"CONTROL_BEGIN %s admitted=%d errno=%d expected=%d executed=0\n",
         name,admitted,error,expected);
 fputs(verifier_log,logs);
 fprintf(logs,"\nCONTROL_END %s\n",name);
 fflush(logs);
 printf("CONTROL,%s,%s,%d,",name,admitted?"accepted":"rejected",error);
 fragment(verifier_log,admitted); putchar('\n'); fflush(stdout);
 if (fd>=0) close(fd);
 return admitted!=expected;
}
int main(void)
{
 struct btf *btf=btf__parse("/sys/kernel/btf/vmlinux",NULL);
 long error=libbpf_get_error(btf);
 if(!btf||error)return 2;
 int save_id=btf__find_by_name_kind(btf,"bpf_ebpfos_kop_cli_save",BTF_KIND_FUNC);
 int restore_id=btf__find_by_name_kind(btf,"bpf_ebpfos_kop_irq_restore_if",BTF_KIND_FUNC);
 btf__free(btf);
 if(save_id<=0||restore_id<=0)return 2;
 FILE *logs=fopen("/verifier.log","w");if(!logs)return 2;
 fprintf(logs,"IRQ_BTF_IDS save=%d restore=%d\n",save_id,restore_id);
 unsigned failures=0;struct program p={0};
 one_region(&p,save_id,restore_id);failures+=load_control(logs,"balanced",&p,1);
 p=(struct program){0};
 slot(&p,-8);kop(&p,save_id);slot(&p,-16);kop(&p,save_id);
 slot(&p,-16);kop(&p,restore_id);slot(&p,-8);kop(&p,restore_id);
 failures+=load_control(logs,"nested",&p,1);
 p=(struct program){0};slot(&p,-8);kop(&p,save_id);
 failures+=load_control(logs,"leaked",&p,0);
 p=(struct program){0};slot(&p,-8);kop(&p,restore_id);
 failures+=load_control(logs,"uninitialized_restore",&p,0);
 p=(struct program){0};
 slot(&p,-8);kop(&p,save_id);slot(&p,-16);kop(&p,save_id);
 slot(&p,-8);kop(&p,restore_id);slot(&p,-16);kop(&p,restore_id);
 failures+=load_control(logs,"out_of_order",&p,0);
 p=(struct program){0};slot(&p,-8);kop(&p,save_id);
 instruction(&p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0);
 slot(&p,-8);kop(&p,restore_id);
 failures+=load_control(logs,"token_overwrite",&p,0);
 p=(struct program){0};slot(&p,-8);
 instruction(&p,BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,save_id);
 failures+=load_control(logs,"ordinary_descriptor",&p,0);
 fprintf(logs,"CONTROL_SUMMARY cases=7 failures=%u executed=0\n",failures);
 fclose(logs);printf("CONTROL_SUMMARY cases=7 failures=%u executed=0\n",failures);
 return failures?1:0;
}
