/* SPDX-License-Identifier: GPL-2.0-only */
/* Userspace physical encoding diagnostic for REP MOVSQ. No faults or BPF claims.
 * Link into the native family oracle with -I pointing at the generated data.
 * All copied operands belong to the bounded arrays below. No runtime code
 * generation occurs. The candidate body is the single native REP opcode.
 */

#ifdef __KERNEL__
/* Include in fault_rep.c only in a disposable diagnostic image. Deliberately
 * faulting JIT inputs bypass the verifier, as in lib/test_bpf.c INTERNAL tests:
 * this checks instruction/fixup equivalence, never verified admission.
 */
#include <linux/bpf_verifier.h>
#include <linux/vmalloc.h>
#include <linux/extable.h>

struct rep_fault_observation {
 unsigned long destination, source, count, remaining, dest_end, source_end, fault;
};

#define REP_FAULT_NATIVE(name, instruction, type) \
static noinline void name(struct rep_fault_observation *o) \
{ \
 void *d=(void *)o->destination; \
 const void *s=(const void *)o->source; \
 unsigned long n=o->count; \
 asm volatile goto("1: " instruction "\n" \
   _ASM_EXTABLE_TYPE(1b, %l[recovery], type) \
   : "+D"(d), "+S"(s), "+c"(n) : : "memory" : recovery); \
 o->fault=0; goto done; \
recovery: \
 o->fault=1; \
done: \
 o->remaining=n; o->dest_end=(unsigned long)d; o->source_end=(unsigned long)s; \
}
REP_FAULT_NATIVE(rep_fault_native_b3, "rep movsb", EX_TYPE_UACCESS)
REP_FAULT_NATIVE(rep_fault_native_b14, "rep movsb", EX_TYPE_DEFAULT_MCE_SAFE)
REP_FAULT_NATIVE(rep_fault_native_q3, "rep movsq", EX_TYPE_UACCESS)
REP_FAULT_NATIVE(rep_fault_native_q14, "rep movsq", EX_TYPE_DEFAULT_MCE_SAFE)
#undef REP_FAULT_NATIVE

static struct bpf_prog *rep_fault_jit(unsigned word, unsigned data)
{
 u32 id=rep_ids.pairs[word].id;
 u64 payload=((u64)id<<8)|data;
 struct bpf_insn code[]={
  BPF_MOV64_REG(6,1),
  BPF_LDX_MEM(BPF_DW,1,6,0),
  BPF_LDX_MEM(BPF_DW,2,6,8),
  BPF_LDX_MEM(BPF_DW,4,6,16),
  BPF_RAW_INSN(BPF_ALU64|BPF_MOV|BPF_K,payload&15,3,
               (s16)(payload>>4),(u32)(payload>>20)),
  BPF_RAW_INSN(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KOP_CALL,0,id),
  BPF_RAW_INSN(BPF_JMP|BPF_JCOND,1,BPF_MAY_GOTO,2,data),
  BPF_MOV64_IMM(0,0), BPF_JMP_A(1), BPF_MOV64_IMM(0,1),
  BPF_STX_MEM(BPF_DW,6,4,24), BPF_STX_MEM(BPF_DW,6,1,32),
  BPF_STX_MEM(BPF_DW,6,2,40), BPF_STX_MEM(BPF_DW,6,0,48),
  BPF_EXIT_INSN()
 };
 struct bpf_prog *p=bpf_prog_alloc(bpf_prog_size(ARRAY_SIZE(code)),0);
 struct bpf_kfunc_desc_tab *tab;
 int error;
 if (!p) return ERR_PTR(-ENOMEM);
 tab=kzalloc(struct_size(tab,descs,1),GFP_KERNEL);
 if (!tab) {bpf_prog_free(p);return ERR_PTR(-ENOMEM);}
 tab->nr_descs=1;
 tab->descs[0].func_id=id;tab->descs[0].imm=id;
 tab->descs[0].kop=word?&repq_kop:&rep_kop;
 p->aux->kfunc_tab=tab;p->aux->num_exentries=1;
 p->len=ARRAY_SIZE(code);p->type=BPF_PROG_TYPE_SYSCALL;
 p->jit_requested=1;p->gpl_compatible=1;
 memcpy(p->insnsi,code,sizeof(code));
 p=bpf_prog_select_runtime(p,&error);
 if (error || !p->jited) return ERR_PTR(error?:-EINVAL);
 bpf_prog_kallsyms_add(p);
 /* Ensure fault dispatch can discover the actual generated entry. */
 if (!p->aux->extable ||
     search_bpf_extables((unsigned long)&p->aux->extable[0].insn+
                        p->aux->extable[0].insn)!=p->aux->extable)
  return ERR_PTR(-ENOENT);
 return p;
}

static int __init rep_fault_check(void)
{
 unsigned char *source=vmalloc(PAGE_SIZE);
 unsigned char *native=vmalloc(PAGE_SIZE),*candidate=vmalloc(PAGE_SIZE);
 unsigned cases=0,faults=0,errors=0;
 unsigned word,variant,side,progress,alignment,count,i;
 if (!source || !native || !candidate ||
     vmalloc_to_page(source+PAGE_SIZE) ||
     vmalloc_to_page(native+PAGE_SIZE) ||
     vmalloc_to_page(candidate+PAGE_SIZE)) {
  pr_err("REP_FAULT_SETUP failed kernel vmalloc guards\n");
  goto out;
 }
 for(i=0;i<PAGE_SIZE;i++)source[i]=(unsigned char)(i*29+17);
 for(word=0;word<2;word++)for(variant=0;variant<2;variant++) {
  unsigned width=word?8:1,data=variant?14:3;
  struct bpf_prog *p=rep_fault_jit(word,data);
  if(IS_ERR(p)) {pr_err("REP_FAULT_JIT error=%ld\n",PTR_ERR(p));goto out;}
  for(side=0;side<2;side++)for(progress=0;progress<5;progress++)
   for(alignment=0;alignment<width;alignment++)for(count=0;count<9;count++) {
    unsigned long available=progress*width+alignment;
    unsigned long so=side?PAGE_SIZE-available:64+alignment;
    unsigned long d=side?64+alignment:PAGE_SIZE-available;
    struct rep_fault_observation a={
     .destination=(unsigned long)native+d,
     .source=(unsigned long)source+so,.count=count
    },b=a;
    b.destination=(unsigned long)candidate+d;
    memset(native,0xa5,PAGE_SIZE);memset(candidate,0xa5,PAGE_SIZE);
    if(word) {
     if(variant)rep_fault_native_q14(&a);else rep_fault_native_q3(&a);
    } else {
     if(variant)rep_fault_native_b14(&a);else rep_fault_native_b3(&a);
    }
    migrate_disable();bpf_prog_run(p,&b);migrate_enable();
    cases++;faults+=a.fault;
    if(a.fault!=b.fault || a.remaining!=b.remaining ||
       a.dest_end-a.destination!=b.dest_end-b.destination ||
       a.source_end-a.source!=b.source_end-b.source ||
       memcmp(native,candidate,PAGE_SIZE)) {
     errors++;
     pr_err("REP_FAULT_DIFF width=%u type=%u side=%u progress=%u align=%u count=%u native=%lu/%lu jit=%lu/%lu\n",
       width,data,side,progress,alignment,count,
       a.fault,a.remaining,b.fault,b.remaining);
    }
   }
  bpf_prog_kallsyms_del(p);synchronize_rcu();
  kfree(p->aux->kfunc_tab);p->aux->kfunc_tab=NULL;bpf_prog_free(p);
 }
 pr_info("REP_FAULT_DONE cases=%u faults=%u errors=%u verifier_bypassed=1\n",
         cases,faults,errors);
out:
 vfree(source);vfree(native);vfree(candidate);
 return 0;
}
late_initcall_sync(rep_fault_check);
#else

#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "koperation_fault_rep.generated.h"

struct rep_encoding_observation {
 uint64_t before, after, remaining, dest_end, source_end;
};

/* The descriptor bytes come directly from the generated header. The trailing
 * RET belongs only to this static diagnostic's ordinary CALL convention.
 */
struct rep_encoding_body {
 unsigned char bytes[sizeof((unsigned char[])EBPFOS_FAULT_REP_MOVSQ_NATIVE)];
 unsigned char ret;
};
const struct rep_encoding_body rep_candidate_encoding
 __attribute__((section(".text.rep_encoding"), aligned(1), used)) = {
 EBPFOS_FAULT_REP_MOVSQ_NATIVE, 0xc3
};
/* Previous generated MOVSQ encoding, retained as the negative control. */
const unsigned char rep_baseline_encoding[]
 __attribute__((section(".text.rep_encoding"), aligned(1), used)) = {
 0x48,0x89,0xf1,0x48,0xc1,0xe9,0x03,0x48,0x89,0xd6,
 0xf3,0x48,0xa5,0x48,0x89,0xc8,0xc3
};
_Static_assert(sizeof(struct rep_encoding_body) ==
 sizeof((unsigned char[])EBPFOS_FAULT_REP_MOVSQ_NATIVE) + 1,
 "encoding body must have no padding");

/* Dispatch tests precede the last CMP. CLC/STC establish either carry value
 * without changing the other arithmetic flags produced by that CMP.
 */
#define REP_FLAG_SEED(name, suffix, carry) \
 "testl %r8d,%r8d\n" \
 "jz .L" name suffix "_zero\n" \
 "cmpl $1,%r8d\n" \
 "je .L" name suffix "_negative\n" \
 "cmpl $2,%r8d\n" \
 "je .L" name suffix "_overflow\n" \
 "movl $2,%eax\ncmpl $1,%eax\n" carry "\n" \
 "jmp .L" name "_capture\n" \
 ".L" name suffix "_zero:\n" \
 "movl $0,%eax\ncmpl $0,%eax\n" carry "\n" \
 "jmp .L" name "_capture\n" \
 ".L" name suffix "_negative:\n" \
 "movl $0,%eax\ncmpl $1,%eax\n" carry "\n" \
 "jmp .L" name "_capture\n" \
 ".L" name suffix "_overflow:\n" \
 "movl $0x80000000,%eax\ncmpl $1,%eax\n" carry "\n" \
 "jmp .L" name "_capture\n"

#define REP_WRAPPER(name, setup, target, result) \
 ".globl " name "\n.type " name ",@function\n" name ":\n" \
 "pushq %r12\nmovq %rdi,%r12\nmovq %rsi,%rdi\n" setup "cld\n" \
 "testl %r9d,%r9d\njnz .L" name "_cf1\n" \
 REP_FLAG_SEED(name, "_cf0", "clc") \
 ".L" name "_cf1:\n" \
 REP_FLAG_SEED(name, "_cf1", "stc") \
 ".L" name "_capture:\n" \
 "pushfq\npopq 0(%r12)\ncall " target "\n" \
 "pushfq\npopq 8(%r12)\nmovq %" result ",16(%r12)\n" \
 "movq %rdi,24(%r12)\nmovq %rsi,32(%r12)\n" \
 "popq %r12\nret\n.size " name ",.-" name "\n"

__asm__(
 ".text\n"
 ".type rep_original_encoding,@function\nrep_original_encoding:\n"
 "rep movsq\nret\n"
 ".size rep_original_encoding,.-rep_original_encoding\n"
 REP_WRAPPER("rep_run_original", "movq %rdx,%rsi\n", "rep_original_encoding", "rcx")
 REP_WRAPPER("rep_run_candidate", "movq %rdx,%rsi\n", "rep_candidate_encoding", "rcx")
 REP_WRAPPER("rep_run_baseline", "movq %rcx,%rsi\n", "rep_baseline_encoding", "rax")
);

typedef void rep_encoding_runner(struct rep_encoding_observation *,
 unsigned char *, const unsigned char *, uint64_t, unsigned, unsigned);
extern rep_encoding_runner rep_run_original, rep_run_candidate, rep_run_baseline;

int rep_word_encoding_check(void)
{
 enum { CASES=1024, GUARD=16, SIZE=64 };
 const uint64_t arithmetic_mask=0x8d5; /* CF, PF, AF, ZF, SF, OF. */
 const uint64_t seeded_flags[4]={0x44,0x94,0x814,0};
 unsigned candidate_flags=0, baseline_flags=0, data_errors=0, seed_errors=0;
 unsigned char source[SIZE], saved_source[SIZE];
 unsigned char original[SIZE], candidate[SIZE], baseline[SIZE];
 for (unsigned id=0;id<CASES;id++) {
  unsigned n=(id&3)*8, carry=(id>>2)&1, flagset=(id>>3)&3;
  struct rep_encoding_observation a,b,c;
  for(unsigned i=0;i<SIZE;i++) source[i]=(unsigned char)(i*29+id*17);
  memcpy(saved_source,source,SIZE);
  memset(original,0xa5,SIZE);memset(candidate,0xa5,SIZE);memset(baseline,0xa5,SIZE);
  rep_run_original(&a,original+GUARD,source+GUARD,n/8,flagset,carry);
  rep_run_candidate(&b,candidate+GUARD,source+GUARD,n/8,flagset,carry);
  rep_run_baseline(&c,baseline+GUARD,source+GUARD,n,flagset,carry);
  seed_errors += (((a.before^b.before)|(a.before^c.before))&arithmetic_mask) ||
   (a.before&arithmetic_mask)!=(seeded_flags[flagset]|carry);
  candidate_flags += ((a.before^a.after)|(a.after^b.after)|(b.before^b.after))&arithmetic_mask ? 1 : 0;
  baseline_flags += ((a.after^c.after)|(c.before^c.after))&arithmetic_mask ? 1 : 0;
  unsigned failed = a.remaining || b.remaining || c.remaining ||
   a.dest_end!=(uintptr_t)(original+GUARD+n) ||
   b.dest_end!=(uintptr_t)(candidate+GUARD+n) ||
   c.dest_end!=(uintptr_t)(baseline+GUARD+n) ||
   a.source_end!=(uintptr_t)(source+GUARD+n) ||
   b.source_end!=(uintptr_t)(source+GUARD+n) ||
   c.source_end!=(uintptr_t)(source+GUARD+n) ||
   memcmp(original,candidate,SIZE) || memcmp(original,baseline,SIZE) ||
   memcmp(source,saved_source,SIZE);
  for(unsigned i=0;i<SIZE;i++) {
   unsigned char expected=i>=GUARD && i<GUARD+n ? source[i] : 0xa5;
   failed |= original[i]!=expected || candidate[i]!=expected || baseline[i]!=expected;
  }
  data_errors += failed != 0;
 }
 printf("ENCODING cases=%u candidate_flags=%u baseline_flags=%u data_errors=%u seed_errors=%u\n",
  CASES,candidate_flags,baseline_flags,data_errors,seed_errors);
 return candidate_flags || !baseline_flags || data_errors || seed_errors;
}

#endif /* __KERNEL__ */
