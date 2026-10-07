/* SPDX-License-Identifier: GPL-2.0-only */
/* Compiler diagnostics: these are fixtures, not Linux replacements. */
.text
.globl store_immediates
.type store_immediates,@function
store_immediates:
 cmpq %rsi,%rdx
 movb $-128,(%rdi)
 movw $0xff00,1(%rdi)
 movl $0xdeadbeef,3(%rdi)
 movq $-2147483648,7(%rdi)
 movl $0,%eax
 jae 1f
 movl $1,%eax
1: jne 2f
 orl $2,%eax
2: retq
.size store_immediates,.-store_immediates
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

.section .rodata.fixture,"a"
.p2align 3
.Lconstant_words:
.quad 0x0102030405060708,0xfedcba9876543210,0x1122334455667788,0xaabbccddeeff0011
.text
.globl constant_word
.type constant_word,@function
constant_word:
 lea .Lconstant_words(%rip),%rax
 and $3,%edi
 movq (%rax,%rdi,8),%rax
 ret
.size constant_word,.-constant_word
.globl constant_address_a
.type constant_address_a,@function
constant_address_a:
 lea .Lconstant_words(%rip),%rax
 ret
.size constant_address_a,.-constant_address_a
.globl constant_address_b
.type constant_address_b,@function
constant_address_b:
 lea .Lconstant_words(%rip),%rax
 ret
.size constant_address_b,.-constant_address_b

.data
.Lmutable_word: .quad 7
.text
.globl mutable_address
.type mutable_address,@function
mutable_address:
 lea .Lmutable_word(%rip),%rax
 ret
.size mutable_address,.-mutable_address
.globl code_address
.hidden code_address
.type code_address,@function
code_address:
 lea code_address(%rip),%rax
 ret
.size code_address,.-code_address
.section .rodata.relocated,"a"
.Lrelocated_word: .quad external_symbol
.text
.globl relocated_constant
.type relocated_constant,@function
relocated_constant:
 lea .Lrelocated_word(%rip),%rax
 ret
.size relocated_constant,.-relocated_constant

.globl vector_compute
.type vector_compute,@function
vector_compute:
 movdqu (%rdi),%xmm0
 movdqu (%rsi),%xmm1
 movdqa %xmm0,%xmm2
 cmpl $7,%ecx
 paddd %xmm1,%xmm0
 pshufb %xmm1,%xmm0
 paddq %xmm1,%xmm2
 pshufd $0x93,%xmm2,%xmm3
 movdqa %xmm3,%xmm4
 psrld $12,%xmm3
 pslld $20,%xmm4
 por %xmm4,%xmm3
 pxor %xmm3,%xmm0
 movd %ecx,%xmm5
 punpckldq %xmm5,%xmm2
 punpcklqdq %xmm2,%xmm0
 movdqu %xmm0,(%rdx)
 movdqu %xmm3,16(%rdx)
 psrld $32,%xmm3
 pslld $255,%xmm4
 por %xmm4,%xmm3
 movdqu %xmm3,32(%rdx)
 movq %xmm5,48(%rdx)
 je .Lvector_equal
 mov $0,%eax
 ret
.Lvector_equal:
 mov $1,%eax
 ret
.size vector_compute,.-vector_compute
.globl vector_unbound
.type vector_unbound,@function
vector_unbound:
 movdqu %xmm1,(%rdi)
 ret
.size vector_unbound,.-vector_unbound
.globl defined_across_join
.type defined_across_join,@function
defined_across_join:
 movzbl %dil,%edi
 jmp .Ldefined_join
.Ldefined_join:
 movq %rdi,%rax
 ret
.size defined_across_join,.-defined_across_join
.globl partial_across_join
.type partial_across_join,@function
partial_across_join:
 testb %dil,%dil
 je .Lpartial_join
 movzbl %dil,%edi
.Lpartial_join:
 movq %rdi,%rax
 ret
.size partial_across_join,.-partial_across_join
.globl vector_unaligned_fact
.type vector_unaligned_fact,@function
vector_unaligned_fact:
 movdqa (%rdi),%xmm0
 movdqu %xmm0,(%rsi)
 ret
.size vector_unaligned_fact,.-vector_unaligned_fact

.globl avx_aliases
.type avx_aliases,@function
avx_aliases:
 cmpl $7,%ecx
 vmovdqu (%rdi),%ymm0
 movd %ecx,%xmm0
 vmovdqu %ymm0,(%rdx)
 vmovd %ecx,%xmm0
 vmovdqu %ymm0,32(%rdx)
 vmovdqu (%rsi),%ymm1
 vextracti128 $1,%ymm1,%xmm0
 vmovdqu %ymm0,96(%rdx)
 vzeroupper
 vmovdqu %ymm1,64(%rdx)
 je .Lavx_equal
 mov $0,%eax
 ret
.Lavx_equal:
 mov $1,%eax
 ret
.size avx_aliases,.-avx_aliases

.globl evex_permute
.type evex_permute,@function
evex_permute:
 vmovdqu (%rdi),%ymm6
 vmovdqu (%rsi),%ymm7
 vmovdqu (%rdx),%ymm8
 vpermi2d %ymm7,%ymm6,%ymm8
 vmovdqu %ymm8,(%rcx)
 ret
.size evex_permute,.-evex_permute

.macro truth_case name,imm
.globl \name
.type \name,@function
\name:
 vmovdqu (%rdi),%ymm0
 vmovdqu (%rsi),%xmm1
 vmovdqu (%rdx),%xmm2
 vpternlogd $\imm,%xmm2,%xmm1,%xmm0
 vmovdqu %ymm0,(%rcx)
 ret
.size \name,.-\name
.endm
truth_case ternary_zero,0
truth_case ternary_one,255
truth_case ternary_xor,150
truth_case ternary_select,202

.globl evex_rotate_extend
.type evex_rotate_extend,@function
evex_rotate_extend:
 vpmovzxbd (%rdi),%ymm0
 vprord $0,%xmm0,%xmm1
 vmovdqu %ymm1,(%rsi)
 vprord $255,%xmm0,%xmm1
 vmovdqu %ymm1,32(%rsi)
 vmovdqu %ymm0,64(%rsi)
 ret
.size evex_rotate_extend,.-evex_rotate_extend
.globl rep_word_copy
.type rep_word_copy,@function
rep_word_copy:
 movq %rdi,%r9
 movq %rdx,%rcx
 rep movsw
 movq %r9,%rax
 ret
.size rep_word_copy,.-rep_word_copy
.globl locked_add
.type locked_add,@function
locked_add:
 lock addq $1,(%rdi)
 ret
.size locked_add,.-locked_add
.globl address_override
.type address_override,@function
address_override:
 addr32 rep movsb
 ret
.size address_override,.-address_override
.globl dead_partial_loop
.type dead_partial_loop,@function
dead_partial_loop:
 mov $4,%cl
.Ldead_partial_loop:
 dec %cl
 jne .Ldead_partial_loop
 mov %edi,%eax
 ret
.size dead_partial_loop,.-dead_partial_loop
