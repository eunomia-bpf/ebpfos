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

// Linux's binary layouts; these are fixture records, not template matching.
.text
.globl alt_choice
.type alt_choice,@function
alt_choice:
.Lchoice:
 movl $1,%eax
 nop
 nop
 ret
.size alt_choice,.-alt_choice
.section .altinstr_replacement,"ax"
.Lchoice_two:
 movl $2,%eax
.Lchoice_three:
 movl $3,%eax
.section .altinstructions,"a"
.long .Lchoice-.
.long .Lchoice_two-.
.long 7
.byte 5,5
.long .Lchoice-.
.long .Lchoice_three-.
.long (1<<16)|8
.byte 7,5

.text
.globl alt_branch
.type alt_branch,@function
alt_branch:
 movq %rdi,%rax
.Lbranch_site:
 addq $1,%rax
 nop
.Lbranch_tail:
 addq $3,%rax
 ret
.size alt_branch,.-alt_branch
.section .altinstr_replacement,"ax"
.Lbranch_replace:
 jmp .Lbranch_tail
.section .altinstructions,"a"
.long .Lbranch_site-.
.long .Lbranch_replace-.
.long 7
.byte 5,5

.text
.globl fault_record
.type fault_record,@function
fault_record:
.Lfault_load:
 movq (%rdi),%rax
 ret
.Lfault_fixup:
 movq $-1,%rax
 ret
.size fault_record,.-fault_record
.section __ex_table,"a"
.long .Lfault_load-.
.long .Lfault_fixup-.
.long 14

.text
.globl rep_copy
.type rep_copy,@function
rep_copy:
 movq %rdi,%rax
 movq %rdx,%rcx
 rep movsb
 ret
.size rep_copy,.-rep_copy
.globl rep_set
.type rep_set,@function
rep_set:
 movq %rdi,%r9
 movb %sil,%al
 movq %rdx,%rcx
 rep stosb
 movq %r9,%rax
 ret
.size rep_set,.-rep_set
.globl rep_reverse
.type rep_reverse,@function
rep_reverse:
 movq %rdi,%rax
 movq %rdx,%rcx
 std
 rep movsq
 cld
 ret
.size rep_reverse,.-rep_reverse
.globl broken_direction
.type broken_direction,@function
broken_direction:
 std
 ret
.size broken_direction,.-broken_direction

.text
.globl tail_forward
.type tail_forward,@function
tail_forward:
 addq $3,%rdi
 jmp tail_leaf
.size tail_forward,.-tail_forward
.globl tail_leaf
.type tail_leaf,@function
tail_leaf:
 movq %rdi,%rax
 addq %rsi,%rax
 ret
.size tail_leaf,.-tail_leaf
