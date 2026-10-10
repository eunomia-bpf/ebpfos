/* SPDX-License-Identifier: GPL-2.0-only */
/* RIP-relative vector loads and LEA followed by indexed scalar loads. */
.text
.globl cfg32
.type cfg32,@function
cfg32:
 subq $16,%rsp
 movdqu table32(%rip),%xmm0
 andl $3,%edi
 cmpl $2,%edi
 jb .Llow_pair
 pshufd $0x4e,%xmm0,%xmm0
.Llow_pair:
 testl $1,%edi
 jz .Lselected
 pshufd $0xb1,%xmm0,%xmm0
.Lselected:
 movdqu %xmm0,(%rsp)
 movl (%rsp),%eax
 addq $16,%rsp
 xorl %esi,%eax
 retq
.size cfg32,.-cfg32
.globl cfg64
.type cfg64,@function
cfg64:
 leaq table64+8(%rip),%r8
 andq $3,%rdi
 movq -8(%r8,%rdi,8),%rax
 xorq table64+24(%rip),%rax
 xorq %rsi,%rax
 retq
.size cfg64,.-cfg64
.section .rodata,"a",@progbits
.balign 16
table32:
.long 0x80000000,0x13579bdf,0xfedcba98,0x12345678
table64:
.quad 0,0xffffffffffffffff,0x0123456789abcdef,0xfedcba9876543210
.section .note.GNU-stack,"",@progbits
