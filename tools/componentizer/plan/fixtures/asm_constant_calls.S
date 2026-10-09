/* SPDX-License-Identifier: GPL-2.0-only */
/* CALL family: the caller's constant selects the original ELF symbol. */
.text
.globl selected_leaf_1
.type selected_leaf_1,@function
selected_leaf_1:
 leaq 17(%rdi,%rdi,2),%rax
 retq
.size selected_leaf_1,.-selected_leaf_1
.globl selected_leaf_2
.type selected_leaf_2,@function
selected_leaf_2:
 leaq -23(%rdi,%rdi,4),%rax
 retq
.size selected_leaf_2,.-selected_leaf_2
.section .note.GNU-stack,"",@progbits
