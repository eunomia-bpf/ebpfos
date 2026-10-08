/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl sha256_state
.type sha256_state,@function
sha256_state:
 vmovdqu (%rdi),%ymm1
 movdqu (%rsi),%xmm2
 movdqu (%rdx),%xmm0
 testl %r8d,%r8d
 jnz .Lalias
 cmpl $17,%r9d
 sha256msg1 %xmm2,%xmm1
 sha256msg2 %xmm2,%xmm1
 sha256rnds2 %xmm2,%xmm1
 jmp .Lstore
.Lalias:
 cmpl $17,%r9d
 sha256msg1 %xmm1,%xmm1
 sha256msg2 %xmm1,%xmm1
 sha256rnds2 %xmm1,%xmm1
.Lstore:
 /* Both explicit operands can alias the implicit XMM0 message. The second
  * round writes XMM0; copy its low result without changing YMM1's upper half. */
 sha256rnds2 %xmm0,%xmm1
 sha256rnds2 %xmm1,%xmm0
 movdqa %xmm0,%xmm1
 vmovdqu %ymm1,(%rcx)
 movl $1,%eax
 jb .Ldone
 movl $2,%eax
 je .Ldone
 movl $0,%eax
.Ldone:
 retq
.size sha256_state,.-sha256_state
.section .note.GNU-stack,"",@progbits
