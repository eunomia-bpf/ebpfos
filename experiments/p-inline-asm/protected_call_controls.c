/* SPDX-License-Identifier: GPL-2.0-only */
/* Load-only controls. Never execute a program or fault its native stack. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <limits.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum label {
 MAIN_RECOVERY, MAIN_JOIN, LEAF, MIDDLE, MID_RECOVERY, MID_JOIN,
 WRAPPER, BUNDLE_MAY, BUNDLE_CALL, BACKWARD, LABEL_COUNT
};
struct relocation { unsigned instruction, label; int is_call; };
struct program {
 struct bpf_insn insns[128];
 struct relocation relocations[32];
 int labels[LABEL_COUNT];
 unsigned count, relocation_count;
};
static char verifier_log[4 * 1024 * 1024];

static struct program program(void)
{
 struct program p={0};
 for (unsigned i=0;i<LABEL_COUNT;i++) p.labels[i]=-1;
 return p;
}
static void instruction(struct program *p,unsigned code,unsigned dst,
                        unsigned src,short offset,int immediate)
{
 if (p->count>=sizeof(p->insns)/sizeof(p->insns[0])) abort();
 p->insns[p->count++]=(struct bpf_insn){
  .code=code,.dst_reg=dst,.src_reg=src,.off=offset,.imm=immediate};
}
static void mark(struct program *p,unsigned label)
{
 if (label>=LABEL_COUNT || p->labels[label]>=0) abort();
 p->labels[label]=(int)p->count;
}
static void relocate(struct program *p,unsigned label,int is_call)
{
 if (p->relocation_count>=sizeof(p->relocations)/sizeof(p->relocations[0])) abort();
 p->relocations[p->relocation_count++]=(struct relocation){p->count-1,label,is_call};
}
static void branch(struct program *p,unsigned code,unsigned label)
{
 instruction(p,code,0,0,0,0); relocate(p,label,0);
}
static void call(struct program *p,unsigned label)
{
 instruction(p,BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,0); relocate(p,label,1);
}
static void finish(struct program *p)
{
 for (unsigned i=0;i<p->relocation_count;i++) {
  struct relocation *r=&p->relocations[i];
  if (r->label>=LABEL_COUNT || p->labels[r->label]<0) abort();
  int offset=p->labels[r->label]-(int)r->instruction-1;
  if (r->is_call) p->insns[r->instruction].imm=offset;
  else {
   if (offset<SHRT_MIN || offset>SHRT_MAX) abort();
   p->insns[r->instruction].off=(short)offset;
  }
 }
}
static void move(struct program *p,unsigned dst,unsigned src)
{
 instruction(p,BPF_ALU64|BPF_MOV|BPF_X,dst,src,0,0);
}
static void immediate(struct program *p,unsigned dst,int value)
{
 instruction(p,BPF_ALU64|BPF_MOV|BPF_K,dst,0,0,value);
}
static void slot(struct program *p)
{
 move(p,1,10); instruction(p,BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8);
}
static void result_exit(struct program *p)
{
 immediate(p,0,0); instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
}
static void kfunc(struct program *p,unsigned id)
{
 instruction(p,BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,(int)id);
}
static void annotation(struct program *p,unsigned id,unsigned data)
{
 uint64_t payload=((uint64_t)id<<8)|data;
 instruction(p,BPF_ALU64|BPF_MOV|BPF_K,payload&15,BPF_PSEUDO_KOP_SIDECAR,
             (payload>>4)&65535,(int)(payload>>20));
 instruction(p,BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KOP_CALL,0,(int)id);
}
static void protected_call(struct program *p,unsigned id,unsigned target,
                           unsigned recovery,unsigned data)
{
 annotation(p,id,data);
 branch(p,BPF_JMP|BPF_JCOND,recovery);
 call(p,target);
}
static void writing_leaf(struct program *p)
{
 mark(p,LEAF); instruction(p,BPF_ST|BPF_DW|BPF_MEM,1,0,0,42); result_exit(p);
}
static void joined_read(struct program *p,unsigned id,int initialize,unsigned data,
                        int entry)
{
 if (initialize) instruction(p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1);
 slot(p);
 if (entry) branch(p,BPF_JMP|BPF_JA,entry==1?BUNDLE_MAY:BUNDLE_CALL);
 annotation(p,id,data);
 mark(p,BUNDLE_MAY); branch(p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);
 mark(p,BUNDLE_CALL); call(p,LEAF);
 branch(p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(p,MAIN_RECOVERY); immediate(p,0,0);
 mark(p,MAIN_JOIN); instruction(p,BPF_LDX|BPF_DW|BPF_MEM,0,10,-8,0);
 instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
 writing_leaf(p);
}
static void joined_pointer_read(struct program *p,unsigned id,int initialize,int map_fd)
{
 /* Privileged stock loads may turn an uninitialized scalar stack word
  * into SCALAR_VALUE. Require a pointer spill before dereferencing it;
  * the fault branch must retain the absence of that pointer provenance.
  */
 /* A map-value pointer may be spilled into the caller's stack. Stack
  * pointers cannot: stock rejects those cross-frame spills independently
  * of whether either instruction path is faultable.
  */
 instruction(p,BPF_LD|BPF_DW|BPF_IMM,2,BPF_PSEUDO_MAP_VALUE,0,map_fd);
 instruction(p,0,0,0,0,0); /* LD_IMM64 second word: map-value offset zero. */
 if (initialize) instruction(p,BPF_STX|BPF_DW|BPF_MEM,10,2,-8,0);
 slot(p);
 protected_call(p,id,LEAF,MAIN_RECOVERY,3);
 branch(p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(p,MAIN_RECOVERY); immediate(p,0,0);
 mark(p,MAIN_JOIN); instruction(p,BPF_LDX|BPF_DW|BPF_MEM,0,10,-8,0);
 instruction(p,BPF_LDX|BPF_DW|BPF_MEM,0,0,0,0);
 instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
 mark(p,LEAF); instruction(p,BPF_STX|BPF_DW|BPF_MEM,1,2,0,0);
 result_exit(p);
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
       contains(line,n,"bypasses") || contains(line,n,"CFG cycle") || contains(line,n,"access beyond ") ||
       contains(line,n,"irq") || contains(line,n,"JIT"))))) {
   selected=line; length=n;
  }
  if (!end) break;
  line=end+1;
 }
 if (!length) { const char *end=strchr(selected,'\n'); length=end?(size_t)(end-selected):strlen(selected); }
 putchar('"');
 for (size_t i=0;i<length;i++) {
  if (selected[i]=='"') putchar('"');
  if (selected[i]!='\r') putchar(selected[i]);
 }
 putchar('"');
}
static unsigned load_control(FILE *logs,const char *name,struct program *p,int expected)
{
 struct bpf_prog_load_opts options={
  .sz=sizeof(options),.prog_flags=BPF_F_SLEEPABLE,
  .log_level=2,.log_size=sizeof(verifier_log),.log_buf=verifier_log};
 finish(p);
 memset(verifier_log,0,sizeof(verifier_log)); errno=0;
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"call_control","GPL",p->insns,p->count,&options);
 int error=fd<0?errno:0,admitted=fd>=0;
 fprintf(logs,"CONTROL_BEGIN %s admitted=%d errno=%d expected=%d instructions=%u executed=0\n",
         name,admitted,error,expected,p->count);
 fputs(verifier_log,logs); fprintf(logs,"\nCONTROL_END %s\n",name); fflush(logs);
 printf("CONTROL,%s,%s,%d,",name,admitted?"accepted":"rejected",error);
 fragment(verifier_log,admitted); putchar('\n'); fflush(stdout);
 if (fd>=0) close(fd);
 return admitted!=expected;
}
int main(void)
{
 struct btf *btf=btf__parse("/sys/kernel/btf/vmlinux",NULL);
 long error=libbpf_get_error(btf);
 if (!btf || error) { fprintf(stderr,"vmlinux BTF unavailable: %ld\n",error); return 2; }
 int id=btf__find_by_name_kind(btf,"bpf_ebpfos_kop_fault_call",BTF_KIND_FUNC);
 int save_id=btf__find_by_name_kind(btf,"bpf_local_irq_save",BTF_KIND_FUNC);
 int restore_id=btf__find_by_name_kind(btf,"bpf_local_irq_restore",BTF_KIND_FUNC);
 btf__free(btf);
 if (id<=0) { fprintf(stderr,"direct-CALL descriptor BTF ID missing: %d\n",id); return 2; }
 FILE *logs=fopen("/verifier.log","w"); if (!logs) { perror("/verifier.log"); return 2; }
 int pointer_map_fd=bpf_map_create(BPF_MAP_TYPE_ARRAY,"call_pointer",sizeof(uint32_t),
                                  sizeof(uint64_t),1,NULL);
 if (pointer_map_fd<0) { perror("pointer control map"); fclose(logs); return 2; }
 fprintf(logs,"CALL_BTF_IDS descriptor=%d irq_save=%d irq_restore=%d\n",id,save_id,restore_id);
 unsigned failures=0,cases=0;
 struct program p=program();
#define LOAD(name,expected) do { cases++; failures+=load_control(logs,name,&p,expected); } while (0)

 joined_pointer_read(&p,id,1,pointer_map_fd); LOAD("initialized_joined_read",1);
 p=program();
 instruction(&p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1); slot(&p);
 protected_call(&p,id,MIDDLE,MAIN_RECOVERY,3);
 branch(&p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(&p,MAIN_RECOVERY); immediate(&p,0,0);
 mark(&p,MAIN_JOIN); instruction(&p,BPF_LDX|BPF_DW|BPF_MEM,0,10,-8,0);
 instruction(&p,BPF_JMP|BPF_EXIT,0,0,0,0);
 mark(&p,MIDDLE); protected_call(&p,id,LEAF,MID_RECOVERY,3);
 branch(&p,BPF_JMP|BPF_JA,MID_JOIN);
 mark(&p,MID_RECOVERY); immediate(&p,0,0);
 mark(&p,MID_JOIN); result_exit(&p); writing_leaf(&p);
 LOAD("nested_annotations",1);
 p=program(); immediate(&p,1,0); call(&p,WRAPPER);
 instruction(&p,BPF_JMP|BPF_EXIT,0,0,0,0);
 mark(&p,WRAPPER); joined_read(&p,id,1,3,0);
 LOAD("nonmain_annotation",1);
 p=program(); joined_pointer_read(&p,id,0,pointer_map_fd); LOAD("fault_skips_stack_initialization",0);
 p=program(); joined_read(&p,id,1,3,1); LOAD("entry_bypasses_annotation_to_may",0);
 p=program(); joined_read(&p,id,1,3,2); LOAD("entry_bypasses_annotation_to_call",0);
 p=program(); slot(&p); protected_call(&p,id,LEAF,LEAF,3); result_exit(&p); writing_leaf(&p);
 LOAD("cross_function_recovery",0);
 p=program(); mark(&p,BACKWARD); slot(&p);
 protected_call(&p,id,LEAF,BACKWARD,3); result_exit(&p); writing_leaf(&p);
 LOAD("backward_recovery",0);
 p=program(); joined_read(&p,id,1,1,0); LOAD("wrong_exception_data",0);
 p=program(); slot(&p); annotation(&p,id,3); call(&p,LEAF); result_exit(&p); writing_leaf(&p);
 LOAD("missing_branch",0);
 p=program(); immediate(&p,1,7); annotation(&p,id,3);
 branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY); immediate(&p,0,0);
 mark(&p,MAIN_RECOVERY); result_exit(&p);
 LOAD("missing_real_call",0);
 p=program(); immediate(&p,1,7); kfunc(&p,id); result_exit(&p);
 LOAD("ordinary_descriptor_kfunc",0);
 p=program(); immediate(&p,1,7); protected_call(&p,id,LEAF,MAIN_RECOVERY,3);
 branch(&p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(&p,MAIN_RECOVERY); immediate(&p,0,0);
 mark(&p,MAIN_JOIN); result_exit(&p); writing_leaf(&p);
 LOAD("real_callee_bad_argument",0);

 /* A forward MAY can lie on a cycle via an ordinary backward JA.
  * The ordinary instruction keeps its stock runtime counter; the
  * CALL annotation emits no counter and must reject the same CFG cycle.
  * Both remain strictly load-only controls.
  */
 for (int annotated=0;annotated<2;annotated++) {
  p=program(); instruction(&p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1); slot(&p);
  mark(&p,BACKWARD);
  if (annotated) annotation(&p,id,3);
  branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY); call(&p,LEAF);
  /* A real BPF CALL clobbers R1: rebuild its argument before each repeat. */
  slot(&p); branch(&p,BPF_JMP|BPF_JA,BACKWARD);
  mark(&p,MAIN_RECOVERY); result_exit(&p); writing_leaf(&p);
  if (annotated) LOAD("annotated_forward_may_cycle",0);
  else LOAD("ordinary_forward_may_cycle",1);
 }

 if (save_id>0 && restore_id>0) {
  for (int recover=1;recover>=0;recover--) {
   p=program(); slot(&p); move(&p,6,1); kfunc(&p,save_id); move(&p,1,6);
   protected_call(&p,id,LEAF,MAIN_RECOVERY,3);
   branch(&p,BPF_JMP|BPF_JA,MAIN_JOIN);
   mark(&p,MAIN_RECOVERY);
   if (recover) { move(&p,1,6); kfunc(&p,restore_id); }
   mark(&p,MAIN_JOIN); result_exit(&p);
   mark(&p,LEAF); kfunc(&p,restore_id); result_exit(&p);
   if (recover) LOAD("irq_cleanup_on_both_paths",1);
   else LOAD("fault_skips_callee_irq_cleanup",0);
  }
 } else {
  fprintf(logs,"CONTROL_SKIPPED IRQ cleanup controls: stock kfunc BTF IDs unavailable\n");
  printf("CONTROL_SKIPPED IRQ cleanup controls: stock kfunc BTF IDs unavailable\n");
 }
 fprintf(logs,"CONTROL_SUMMARY cases=%u failures=%u executed=0\n",cases,failures);
 fclose(logs); printf("CONTROL_SUMMARY cases=%u failures=%u executed=0\n",cases,failures);
 close(pointer_map_fd);
 return failures?1:0;
}
