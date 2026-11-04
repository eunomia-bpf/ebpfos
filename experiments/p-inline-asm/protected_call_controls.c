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
static uint32_t last_jited_bytes[2];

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
static void protected_call(struct program *p,unsigned target,
                           unsigned recovery,unsigned data)
{
 branch(p,BPF_JMP|BPF_JCOND,recovery);
 p->insns[p->count-1].imm=data;
 call(p,target);
}
static void writing_leaf(struct program *p)
{
 mark(p,LEAF); instruction(p,BPF_ST|BPF_DW|BPF_MEM,1,0,0,42); result_exit(p);
}
static void joined_read(struct program *p,int initialize,unsigned data,
                        int entry)
{
 if (initialize) instruction(p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1);
 slot(p);
 if (entry) branch(p,BPF_JMP|BPF_JA,entry==1?BUNDLE_MAY:BUNDLE_CALL);
 mark(p,BUNDLE_MAY); branch(p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);
 p->insns[p->count-1].imm=data;
 mark(p,BUNDLE_CALL); call(p,LEAF);
 branch(p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(p,MAIN_RECOVERY); immediate(p,0,0);
 mark(p,MAIN_JOIN); instruction(p,BPF_LDX|BPF_DW|BPF_MEM,0,10,-8,0);
 instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
 writing_leaf(p);
}
static void joined_pointer_read(struct program *p,int initialize,int map_fd,int store)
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
 if (store) {
  branch(p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);p->insns[p->count-1].imm=3;
  instruction(p,BPF_STX|BPF_DW|BPF_MEM,1,2,0,0);
 } else protected_call(p,LEAF,MAIN_RECOVERY,3);
 branch(p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(p,MAIN_RECOVERY); immediate(p,0,0);
 mark(p,MAIN_JOIN); instruction(p,BPF_LDX|BPF_DW|BPF_MEM,0,10,-8,0);
 instruction(p,BPF_LDX|BPF_DW|BPF_MEM,0,0,0,0);
 instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
 if (!store) {
  mark(p,LEAF); instruction(p,BPF_STX|BPF_DW|BPF_MEM,1,2,0,0);
  result_exit(p);
 }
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
static unsigned load_control(FILE *logs,const char *name,struct program *p,int expected,int component)
{
 /* Component map ownership outlives close(fd) through RCU. Give each load
  * its own map so sequential program types test verifier state, not reuse.
  */
 struct program input=*p; p=&input;
 int map_fd=-1;
 for (unsigned i=0;i<p->count;i++) {
  if (p->insns[i].code!=(BPF_LD|BPF_DW|BPF_IMM) ||
      p->insns[i].src_reg!=BPF_PSEUDO_MAP_VALUE) continue;
  if (map_fd<0) map_fd=bpf_map_create(BPF_MAP_TYPE_ARRAY,"call_pointer",
                                    sizeof(uint32_t),sizeof(uint64_t),1,NULL);
  if (map_fd<0) { perror("load control map"); return 1; }
  p->insns[i].imm=map_fd;
 }
 struct bpf_prog_load_opts options={
  .sz=sizeof(options),.prog_flags=component?BPF_F_EBPFOS_COMPONENT:BPF_F_SLEEPABLE,
  .log_level=2,.log_size=sizeof(verifier_log),.log_buf=verifier_log};
 finish(p);
 memset(verifier_log,0,sizeof(verifier_log)); errno=0;
 int fd=bpf_prog_load(component?BPF_PROG_TYPE_RAW_TRACEPOINT:BPF_PROG_TYPE_SYSCALL,"call_control","GPL",p->insns,p->count,&options);
 int error=fd<0?errno:0,admitted=fd>=0;
 struct bpf_prog_info info={0}; uint32_t info_size=sizeof(info);
 int info_error=admitted?bpf_prog_get_info_by_fd(fd,&info,&info_size):0;
 last_jited_bytes[component]=info.jited_prog_len;
 fprintf(logs,"CONTROL_BEGIN %s admitted=%d errno=%d expected=%d instructions=%u executed=0\n",
         name,admitted,error,expected,p->count);
 fprintf(logs,"CONTROL_TYPE component=%d jited_bytes=%u info_error=%d\n",component,info.jited_prog_len,info_error);
 fputs(verifier_log,logs); fprintf(logs,"\nCONTROL_END %s\n",name); fflush(logs);
 printf("CONTROL,%s%s,%s,%d,",component?"component_":"",name,admitted?"accepted":"rejected",error);
 fragment(verifier_log,admitted); putchar('\n'); fflush(stdout);
 if (fd>=0) close(fd);
 if (map_fd>=0) close(map_fd);
 return admitted!=expected || (admitted && (info_error || !info.jited_prog_len));
}
static void rep_operation(struct program *p,unsigned id,unsigned data)
{
 uint64_t payload=((uint64_t)id<<8)|data;
 instruction(p,BPF_ALU64|BPF_MOV|BPF_K,payload&15,3,
             (short)(payload>>4),(uint32_t)(payload>>20));
 instruction(p,BPF_JMP|BPF_CALL,0,4,0,(int)id);
}
static void rep_arguments(struct program *p,unsigned width,int mode)
{
 if (mode==3) { immediate(p,1,0);immediate(p,2,0);immediate(p,4,0);return; }
 instruction(p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0);
 instruction(p,BPF_ST|BPF_DW|BPF_MEM,10,0,-16,42);
 move(p,1,10);instruction(p,BPF_ALU64|BPF_ADD|BPF_K,1,0,0,mode==1?-7:-8);
 move(p,2,10);instruction(p,BPF_ALU64|BPF_ADD|BPF_K,2,0,0,mode==2?-7:-16);
 immediate(p,4,width==8?1:8);
 if (mode==4) {
  instruction(p,BPF_LD|BPF_DW|BPF_IMM,4,0,0,0);
  instruction(p,0,0,0,0,0x20000000); /* count=2^61, not a zero-byte span */
 }
}
static void rep_control(struct program *p,unsigned id,unsigned width,
                        unsigned data,int mode,int annotation)
{
 if (mode==6) { branch(p,BPF_JMP|BPF_JA,BUNDLE_MAY); }
 rep_arguments(p,width,mode);
 if (mode==7) {move(p,6,10);instruction(p,BPF_ALU64|BPF_ADD|BPF_K,6,0,0,-16);}
 rep_operation(p,id,data);
 if (annotation) {
  mark(p,BUNDLE_MAY);branch(p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);
  p->insns[p->count-1].dst_reg=1;
  p->insns[p->count-1].imm=mode==5?1:data;
 }
 if (mode==7) {
  result_exit(p);mark(p,MAIN_RECOVERY);
  instruction(p,BPF_ALU64|BPF_ADD|BPF_X,6,4,0,0);
  instruction(p,BPF_LDX|BPF_B|BPF_MEM,0,6,0,0);
 } else {if(annotation)mark(p,MAIN_RECOVERY);move(p,0,4);}
 instruction(p,BPF_JMP|BPF_EXIT,0,0,0,0);
}
int main(void)
{
 struct btf *btf=btf__parse("/sys/kernel/btf/vmlinux",NULL);
 long error=libbpf_get_error(btf);
 if (!btf || error) { fprintf(stderr,"vmlinux BTF unavailable: %ld\n",error); return 2; }
 int save_id=btf__find_by_name_kind(btf,"bpf_local_irq_save",BTF_KIND_FUNC);
 int restore_id=btf__find_by_name_kind(btf,"bpf_local_irq_restore",BTF_KIND_FUNC);
 int rep_ids[2]={btf__find_by_name_kind(btf,"bpf_ebpfos_kop_fault_rep_movsb",BTF_KIND_FUNC),
                 btf__find_by_name_kind(btf,"bpf_ebpfos_kop_fault_rep_movsq",BTF_KIND_FUNC)};
 btf__free(btf);
 FILE *logs=fopen("/verifier.log","w"); if (!logs) { perror("/verifier.log"); return 2; }
 int pointer_map_fd=bpf_map_create(BPF_MAP_TYPE_ARRAY,"call_pointer",sizeof(uint32_t),
                                  sizeof(uint64_t),1,NULL);
 if (pointer_map_fd<0) { perror("pointer control map"); fclose(logs); return 2; }
 fprintf(logs,"CALL_BTF_IDS irq_save=%d irq_restore=%d\n",save_id,restore_id);
 unsigned failures=0,cases=0;
 struct program p=program();
#define LOAD(name,expected) do { for (int component=0;component<2;component++) { \
 cases++; failures+=load_control(logs,name,&p,expected,component); } } while (0)
#define LOAD_SYSCALL(name,expected) do { cases++; \
 failures+=load_control(logs,name,&p,expected,0); } while (0)

 joined_pointer_read(&p,1,pointer_map_fd,0); LOAD("initialized_joined_read",1);
 p=program();
 instruction(&p,BPF_ST|BPF_DW|BPF_MEM,10,0,-8,1); slot(&p);
 protected_call(&p,MIDDLE,MAIN_RECOVERY,3);
 branch(&p,BPF_JMP|BPF_JA,MAIN_JOIN);
 mark(&p,MAIN_RECOVERY); immediate(&p,0,0);
 mark(&p,MAIN_JOIN); instruction(&p,BPF_LDX|BPF_DW|BPF_MEM,0,10,-8,0);
 instruction(&p,BPF_JMP|BPF_EXIT,0,0,0,0);
 mark(&p,MIDDLE); protected_call(&p,LEAF,MID_RECOVERY,3);
 branch(&p,BPF_JMP|BPF_JA,MID_JOIN);
 mark(&p,MID_RECOVERY); immediate(&p,0,0);
 mark(&p,MID_JOIN); result_exit(&p); writing_leaf(&p);
 LOAD("nested_annotations",1);
 p=program(); immediate(&p,1,0); call(&p,WRAPPER);
 instruction(&p,BPF_JMP|BPF_EXIT,0,0,0,0);
 mark(&p,WRAPPER); joined_read(&p,1,3,0);
 LOAD("nonmain_annotation",1);
 p=program(); joined_pointer_read(&p,0,pointer_map_fd,0); LOAD("fault_skips_stack_initialization",0);
 p=program(); joined_read(&p,1,3,1); LOAD("entry_to_exception_branch",1);
 p=program(); joined_read(&p,1,3,2); LOAD("entry_bypasses_annotation_to_call",0);
 p=program(); slot(&p); protected_call(&p,LEAF,LEAF,3); result_exit(&p); writing_leaf(&p);
 LOAD("cross_function_recovery",0);
 p=program(); mark(&p,BACKWARD); slot(&p);
 protected_call(&p,LEAF,BACKWARD,3); result_exit(&p); writing_leaf(&p);
 LOAD("backward_recovery",0);
 p=program(); joined_read(&p,1,1,0); LOAD("wrong_exception_data",0);
 p=program(); slot(&p); call(&p,LEAF); result_exit(&p); writing_leaf(&p);
 LOAD("ordinary_call_without_annotation",1);
 p=program(); immediate(&p,1,7);
 branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY); p.insns[p.count-1].imm=3; immediate(&p,0,0);
 mark(&p,MAIN_RECOVERY); result_exit(&p);
 LOAD("missing_real_call",0);
 p=program(); joined_read(&p,1,3,0);
 for (unsigned i=0;i<p.count;i++)
  if (p.insns[i].code==(BPF_JMP|BPF_JCOND)) p.insns[i].dst_reg=1;
 LOAD("reserved_exception_branch_register",0);
 p=program(); immediate(&p,1,7); protected_call(&p,LEAF,MAIN_RECOVERY,3);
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
  branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);
  p.insns[p.count-1].imm=annotated?3:0; call(&p,LEAF);
  /* A real BPF CALL clobbers R1: rebuild its argument before each repeat. */
  slot(&p); branch(&p,BPF_JMP|BPF_JA,BACKWARD);
  mark(&p,MAIN_RECOVERY); result_exit(&p); writing_leaf(&p);
  if (annotated) LOAD("annotated_forward_may_cycle",0);
  else LOAD("ordinary_forward_may_cycle",1);
 }

 /* The same fault edge now describes ordinary stores at every scalar width. */
 for (unsigned bytes=1;bytes<=8;bytes*=2) {
  unsigned opcode=BPF_STX|BPF_MEM|(bytes==1?BPF_B:bytes==2?BPF_H:bytes==4?BPF_W:BPF_DW);
  p=program();slot(&p);immediate(&p,2,42);instruction(&p,opcode,1,2,0,0);result_exit(&p);
  char name[64];snprintf(name,sizeof(name),"plain_store_%u",bytes*8);LOAD(name,1);
  uint32_t baseline[2]={last_jited_bytes[0],last_jited_bytes[1]};
  for (unsigned data=1;data<=3;data+=2) {
   p=program();slot(&p);immediate(&p,2,42);
   branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);p.insns[p.count-1].imm=data;
   instruction(&p,opcode,1,2,0,0);mark(&p,MAIN_RECOVERY);result_exit(&p);
   snprintf(name,sizeof(name),"store_%u_type_%u",bytes*8,data);LOAD(name,1);
   for (int component=0;component<2;component++) {
    int same=baseline[component] && baseline[component]==last_jited_bytes[component];
    failures+=!same;
    printf("JIT_PARITY,%u,%u,%d,%u,%u,%d\n",bytes*8,data,component,
           baseline[component],last_jited_bytes[component],same);
   }
  }
 }
 p=program();joined_pointer_read(&p,1,pointer_map_fd,1);LOAD("initialized_store_join",1);
 p=program();joined_pointer_read(&p,0,pointer_map_fd,1);LOAD("fault_skips_pointer_store",0);
 for (int bounded=0;bounded<2;bounded++) {
  p=program();slot(&p);immediate(&p,2,42);immediate(&p,6,3);mark(&p,BACKWARD);
  branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);p.insns[p.count-1].imm=3;
  instruction(&p,BPF_STX|BPF_DW|BPF_MEM,1,2,0,0);
  if (bounded) {
   instruction(&p,BPF_ALU64|BPF_SUB|BPF_K,6,0,0,1);
   instruction(&p,BPF_JMP|BPF_JNE|BPF_K,6,0,0,0);relocate(&p,BACKWARD,0);
  } else branch(&p,BPF_JMP|BPF_JA,BACKWARD);
  mark(&p,MAIN_RECOVERY);result_exit(&p);
  if (bounded)LOAD("bounded_store_loop",1);else LOAD("unbounded_store_loop",0);
 }

 if (rep_ids[0]>0 && rep_ids[1]>0) {
  for (unsigned word=0;word<2;word++) {
   unsigned width=word?8:1;char name[80];
   p=program();rep_control(&p,rep_ids[word],width,3,0,0);
   snprintf(name,sizeof(name),"rep_%u_without_annotation",width);LOAD(name,1);
   uint32_t baseline[2]={last_jited_bytes[0],last_jited_bytes[1]};
   for (unsigned variant=0;variant<2;variant++) {
    unsigned data=variant?14:3;
    p=program();rep_control(&p,rep_ids[word],width,data,0,1);
    snprintf(name,sizeof(name),"rep_%u_type_%u",width,data);LOAD(name,1);
    for (unsigned component=0;component<2;component++) {
     int same=baseline[component]&&baseline[component]==last_jited_bytes[component];
     failures+=!same;
     printf("REP_JIT_PARITY,%u,%u,%u,%u,%u,%d\n",width,data,component,
            baseline[component],last_jited_bytes[component],same);
    }
   }
   const char *modes[]={"","short_destination","short_source","null_zero",
                       "overflow_count","wrong_handler","bypass_effect","post_count_unknown"};
   for (int mode=1;mode<=7;mode++) {
    p=program();rep_control(&p,rep_ids[word],width,3,mode,1);
    snprintf(name,sizeof(name),"rep_%u_%s",width,modes[mode]);LOAD(name,mode==3);
   }
   for (int bounded=0;bounded<2;bounded++) {
    p=program();immediate(&p,6,3);mark(&p,BACKWARD);
    rep_arguments(&p,width,0);rep_operation(&p,rep_ids[word],3);
    branch(&p,BPF_JMP|BPF_JCOND,MAIN_RECOVERY);p.insns[p.count-1].dst_reg=1;
    p.insns[p.count-1].imm=3;
    if (bounded) {
     instruction(&p,BPF_ALU64|BPF_SUB|BPF_K,6,0,0,1);
     instruction(&p,BPF_JMP|BPF_JNE|BPF_K,6,0,0,0);relocate(&p,BACKWARD,0);
    } else branch(&p,BPF_JMP|BPF_JA,BACKWARD);
    mark(&p,MAIN_RECOVERY);result_exit(&p);
    snprintf(name,sizeof(name),"rep_%u_%s_loop",width,bounded?"bounded":"unbounded");LOAD(name,bounded);
   }
  }
 } else printf("CONTROL_SKIPPED REP descriptors unavailable\n");

 if (save_id>0 && restore_id>0) {
  for (int recover=1;recover>=0;recover--) {
   p=program(); slot(&p); move(&p,6,1); kfunc(&p,save_id); move(&p,1,6);
   protected_call(&p,LEAF,MAIN_RECOVERY,3);
   branch(&p,BPF_JMP|BPF_JA,MAIN_JOIN);
   mark(&p,MAIN_RECOVERY);
   if (recover) { move(&p,1,6); kfunc(&p,restore_id); }
   mark(&p,MAIN_JOIN); result_exit(&p);
   mark(&p,LEAF); kfunc(&p,restore_id); result_exit(&p);
   if (recover) LOAD_SYSCALL("irq_cleanup_on_both_paths",1);
   else LOAD_SYSCALL("fault_skips_callee_irq_cleanup",0);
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
