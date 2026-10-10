/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl caller_leaf1
.type caller_leaf1,@function
caller_leaf1:
 addq $17,%rax
 retq
.size caller_leaf1,.-caller_leaf1
.globl caller_leaf2
.type caller_leaf2,@function
caller_leaf2:
 rorq $17,%rax
 xorq $-23,%rax
 retq
.size caller_leaf2,.-caller_leaf2
.section .note.GNU-stack,"",@progbits
