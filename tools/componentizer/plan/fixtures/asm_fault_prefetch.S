/* SPDX-License-Identifier: GPL-2.0-only */
.text
.macro HINT name,protected
.globl \name
.type \name,@function
\name:
 movq %rsi,%rax
 xorl %r8d,%r8d
 movq $17,%r9
 cmpq %rdx,%rsi
1: prefetcht0 (%rdi)
2: cmoveq %r8,%rax
 cmovoq %r9,%rax
 adcq %rdx,%rax
 retq
.size \name,.-\name
.if \protected
.pushsection __ex_table,"a",@progbits
.balign 4
.long 1b-.
.long 2b-.
.long 1
.popsection
.endif
.endm
HINT protected_hint,1
HINT plain_hint,0
.section .note.GNU-stack,"",@progbits
