/* SPDX-License-Identifier: GPL-2.0-only */
/* Actual assembly leaves, with count returned in RCX and unused pointer
 * outputs in RDI/RSI. They do not dereference either pointer input.
 */
.text
.globl protected_call_leaf0
.type protected_call_leaf0,@function
protected_call_leaf0:
 addq $7,%rcx
 leaq 1(%rdi),%rdi
 leaq 2(%rsi),%rsi
 movq %rcx,%rax
 retq
.size protected_call_leaf0,.-protected_call_leaf0

.globl protected_call_leaf1
.type protected_call_leaf1,@function
protected_call_leaf1:
 xorq $0x12345,%rcx
 leaq 2(%rdi),%rdi
 leaq 3(%rsi),%rsi
 movq %rcx,%rax
 retq
.size protected_call_leaf1,.-protected_call_leaf1
.section .note.GNU-stack,"",@progbits
