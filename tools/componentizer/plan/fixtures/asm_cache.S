/* SPDX-License-Identifier: GPL-2.0-only */
/* One cache-opcode family fixture; not a replacement for Linux code. */
.text
.globl cache_state
.type cache_state,@function
cache_state:
 subq $16,%rsp
 movq %rbx,(%rsp)
 movq %r12,8(%rsp)
 xorl %ebx,%ebx
 xorl %r12d,%r12d
 testq %rsi,%rsi
 stc
 movl $5,%ecx
.Lcache_repeat:
 clflush (%rdi)
 clflushopt 1(%rdi)
 clwb 2(%rdi)
 prefetcht0 3(%rdi)
 prefetchw 4(%rdi)
 decl %ecx
 jnz .Lcache_repeat
 /* Snapshot a complete unaligned register block before overlapping writes.
  * The hint between reads and writes exercises word liveness at an effect. */
 movq 0(%rdi),%rax
 movq 8(%rdi),%rcx
 movq 16(%rdi),%rdx
 movq 24(%rdi),%r8
 movq 32(%rdi),%r9
 movq 40(%rdi),%r10
 movq 48(%rdi),%r11
 movq 56(%rdi),%r12
 prefetcht0 3(%rdi)
 prefetchw 4(%rdi)
 movq %rax,16(%rdi)
 movq %rcx,24(%rdi)
 movq %rdx,32(%rdi)
 movq %r8,40(%rdi)
 movq %r9,48(%rdi)
 movq %r10,56(%rdi)
 movq %r11,64(%rdi)
 movq %r12,72(%rdi)
 movzbl 3(%rdi),%eax
 adcq %rsi,%rax
 movq (%rsp),%rbx
 movq 8(%rsp),%r12
 addq $16,%rsp
 retq
.size cache_state,.-cache_state
.section .note.GNU-stack,"",@progbits
