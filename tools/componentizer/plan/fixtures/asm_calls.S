/* SPDX-License-Identifier: GPL-2.0-only */
/* Compiler fixtures; not replacements for Linux functions. */
.text
.globl saved_call
.type saved_call,@function
saved_call:
 pushq %rbp
 movq %rsp,%rbp
 pushq %rdi
 pushq %rax
 call call_effect
 popq %rax
 popq %rdi
 popq %rbp
 movq %rdi,%rax
 retq
.size saved_call,.-saved_call

.globl call_result
.type call_result,@function
call_result:
 subq $8,%rsp
 call call_effect
 addq $8,%rsp
 retq
.size call_result,.-call_result

.globl call_flags
.type call_flags,@function
call_flags:
 pushq %rdi
 call call_effect
 popq %rdi
 je 1f
 movq $1,%rax
 retq
1: xorl %eax,%eax
 retq
.size call_flags,.-call_flags

.globl call_vector
.type call_vector,@function
call_vector:
 pushq %rdi
 pxor %xmm0,%xmm0
 call call_effect
 popq %rdi
 movdqu %xmm0,(%rdi)
 xorl %eax,%eax
 retq
.size call_vector,.-call_vector

.globl call_direction
.type call_direction,@function
call_direction:
 pushq %rdi
 std
 call call_effect
 cld
 popq %rax
 retq
.size call_direction,.-call_direction

.globl call_offset
.type call_offset,@function
call_offset:
 call call_effect+1
 retq
.size call_offset,.-call_offset

.globl call_indirect
.type call_indirect,@function
call_indirect:
 call *%rdi
 retq
.size call_indirect,.-call_indirect

.globl saved_stack_call
.type saved_stack_call,@function
saved_stack_call:
 pushq %rbp
 movq %rsp,%rbp
 pushq %rdi
 pushq %rax
 call call_effect
 popq %rax
 popq %rdi
 popq %rbp
 retq
.size saved_stack_call,.-saved_stack_call

/* Standard register arguments and scalar C results, including a narrow
 * return whose high half is explicitly defined by the source instruction. */
.globl scalar_call64
.type scalar_call64,@function
scalar_call64:
 pushq %rbp
 call call_scalar64
 popq %rbp
 retq
.size scalar_call64,.-scalar_call64

.globl scalar_call32
.type scalar_call32,@function
scalar_call32:
 pushq %rbp
 call call_scalar32
 popq %rbp
 retq
.size scalar_call32,.-scalar_call32

.globl scalar_call32_extend
.type scalar_call32_extend,@function
scalar_call32_extend:
 pushq %rbp
 call call_scalar32
 popq %rbp
 movl %eax,%eax
 retq
.size scalar_call32_extend,.-scalar_call32_extend

.globl scalar_call_pointer
.type scalar_call_pointer,@function
scalar_call_pointer:
 pushq %rbp
 call call_scalar_pointer
 popq %rbp
 retq
.size scalar_call_pointer,.-scalar_call_pointer
.section .note.GNU-stack,"",@progbits
