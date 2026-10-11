/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl alignment_transfer
.type alignment_transfer,@function
alignment_transfer:
 cmpq $16,%rcx
 jb .Ldone
 movq %rcx,%r9
 movq %rdi,%r10
 movq %rsi,%r11
 movq (%rsi),%rax
 movq %rax,(%rdi)
 /* RDX is the caller's scalar byte offset in its aligned buffer. */
 leaq 8(%rdx),%rax
 andq $-8,%rax
 subq %rdx,%rax
 addq %rax,%rdi
 addq %rax,%rsi
 subq %rax,%rcx
 movq %rcx,%r8
 andq $7,%r8
 shrq $3,%rcx
 /* A finite source sequence checks word steps and every early exit. This
    test is not a lowering or bound for Linux's REP operation. */
 .rept 12
 testq %rcx,%rcx
 jz .Lremaining
 movsq
 subq $1,%rcx
 .endr
.Lremaining:
 shlq $3,%rcx
 addq %r8,%rcx
 /* Return the completed byte displacement through both input bases. */
 subq %rcx,%r9
 leaq (%r10,%r9),%rdi
 leaq (%r11,%r9),%rsi
.Ldone:
 retq
.size alignment_transfer,.-alignment_transfer
.section .note.GNU-stack,"",@progbits
