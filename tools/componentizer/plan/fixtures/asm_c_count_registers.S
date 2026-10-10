/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl c_count_leaf1
.type c_count_leaf1,@function
c_count_leaf1:
 movq %rdx,%rax
 addq %rdi,%rax
 xorq %rsi,%rax
 retq
.size c_count_leaf1,.-c_count_leaf1
.globl c_count_leaf2
.type c_count_leaf2,@function
c_count_leaf2:
 movq %rdx,%rax
 rorq $17,%rax
 addq %rdi,%rax
 xorq %rsi,%rax
 retq
.size c_count_leaf2,.-c_count_leaf2
.section .note.GNU-stack,"",@progbits
