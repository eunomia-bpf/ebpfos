/* SPDX-License-Identifier: GPL-2.0-only */
/* Physical encoding diagnostic for REP MOVSQ. No faults or BPF claims.
 * Link into the native family oracle with -I pointing at the generated data.
 * All copied operands belong to the bounded arrays below. No runtime code
 * generation occurs, and POPFQ in the candidate restores only its own PUSHFQ.
 */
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

#define REP_WRAPPER(name, setup, target) \
 ".globl " name "\n.type " name ",@function\n" name ":\n" \
 "pushq %r12\nmovq %rdi,%r12\nmovq %rsi,%rdi\n" setup "cld\n" \
 "testl %r9d,%r9d\njnz .L" name "_cf1\n" \
 REP_FLAG_SEED(name, "_cf0", "clc") \
 ".L" name "_cf1:\n" \
 REP_FLAG_SEED(name, "_cf1", "stc") \
 ".L" name "_capture:\n" \
 "pushfq\npopq 0(%r12)\ncall " target "\n" \
 "pushfq\npopq 8(%r12)\nmovq %rax,16(%r12)\n" \
 "movq %rdi,24(%r12)\nmovq %rsi,32(%r12)\n" \
 "popq %r12\nret\n.size " name ",.-" name "\n"

__asm__(
 ".text\n"
 ".type rep_original_encoding,@function\nrep_original_encoding:\n"
 "rep movsq\nmovq %rcx,%rax\nret\n"
 ".size rep_original_encoding,.-rep_original_encoding\n"
 REP_WRAPPER("rep_run_original", "movq %rdx,%rsi\n", "rep_original_encoding")
 REP_WRAPPER("rep_run_candidate", "movq %rcx,%rsi\n", "rep_candidate_encoding")
 REP_WRAPPER("rep_run_baseline", "movq %rcx,%rsi\n", "rep_baseline_encoding")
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
  rep_run_candidate(&b,candidate+GUARD,source+GUARD,n,flagset,carry);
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
