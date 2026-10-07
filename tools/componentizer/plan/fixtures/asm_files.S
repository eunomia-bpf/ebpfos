/* SPDX-License-Identifier: GPL-2.0-only */
/* Compiler diagnostics: these are fixtures, not Linux replacements. */
.text
.globl arith_branch
.type arith_branch,@function
arith_branch:
 movq %rdi,%rax
 subq %rsi,%rax
 jb 1f
 jo 2f
 jp 3f
 jz 4f
 retq
1: movq $-1,%rax
 retq
2: movq $-2,%rax
 retq
3: movq $-3,%rax
 retq
4: movq $-4,%rax
 retq
.size arith_branch,.-arith_branch

.globl sum_loop
.type sum_loop,@function
sum_loop:
 movq %rdi,%rcx
 xorl %eax,%eax
 testq %rcx,%rcx
 jz 2f
1: addq %rcx,%rax
 decq %rcx
 jnz 1b
2: retq
.size sum_loop,.-sum_loop

.globl read_write
.type read_write,@function
read_write:
 movq (%rdi),%rax
 addq %rsi,%rax
 movq %rax,(%rdi)
 retq
.size read_write,.-read_write

.globl fixed
.type fixed,@function
fixed:
 pushq %rdx
 movq %rdi,%rax
 imulq $7,%rax,%rax
 popq %rdx
 retq
.size fixed,.-fixed

.globl external_branch
.type external_branch,@function
external_branch:
 jmp external_symbol
.size external_branch,.-external_branch

.globl unbound
.type unbound,@function
unbound:
 movq %r10,%rax
 retq
.size unbound,.-unbound

.globl narrow_input
.type narrow_input,@function
narrow_input:
 movq %rdi,%rax
 retq
.size narrow_input,.-narrow_input

.globl undefined_flags
.type undefined_flags,@function
undefined_flags:
 imulq %rdi,%rdi
 jz 1f
 movq $1,%rax
 retq
1: xorl %eax,%eax
 retq
.size undefined_flags,.-undefined_flags

.globl inconsistent_stack
.type inconsistent_stack,@function
inconsistent_stack:
 testq %rdi,%rdi
 jz 1f
 pushq %rdi
1: popq %rax
 retq
.size inconsistent_stack,.-inconsistent_stack

.globl instruction_middle
.type instruction_middle,@function
instruction_middle:
 .byte 0xeb,1
 movq %rdi,%rax
 retq
.size instruction_middle,.-instruction_middle

.section .note.GNU-stack,"",@progbits
