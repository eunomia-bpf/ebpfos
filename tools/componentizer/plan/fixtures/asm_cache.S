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
 movzbl 3(%rdi),%eax
 adcq %rsi,%rax
 movq (%rsp),%rbx
 movq 8(%rsp),%r12
 addq $16,%rsp
 retq
.size cache_state,.-cache_state
.section .note.GNU-stack,"",@progbits
