/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl indexed_frame_state
.type indexed_frame_state,@function
indexed_frame_state:
 pushq %rbp
 movq %rsp,%rbp
 subq $64,%rsp
 andq $-16,%rsp
 movq $0,%r8
 cmpq %rsi,%rdi
 jge .Lcmp64
 movq $8,%r8
.Lcmp64:
 movq $0,%r9
 cmpl %esi,%edi
 jge .Lcmp32
 movq $16,%r9
.Lcmp32:
 movq %rdi,0(%rsp)
 movq %rdi,8(%rsp)
 movq %rdi,16(%rsp)
 movq %rdi,24(%rsp)
 movq %rdi,32(%rsp)
 movq %rdi,40(%rsp)
 movq %rdi,48(%rsp)
 movq %rdi,56(%rsp)
 /* The narrow subtraction is safe only on this original branch edge. */
 movl %esi,%r10d
 andl $63,%r10d
 movl $63,%eax
 subl %r10d,%eax
 cmpl $60,%r10d
 jl .Lskip_guarded_frame
 movq %rdi,(%rsp,%rax,8)
.Lskip_guarded_frame:
 movq %rdi,%xmm0
 pslldq $8,%xmm0
 movdqa %xmm0,16(%rsp)
 andq $7,%rsi
 shlq $3,%rsi
 testq %rdi,%rdi
 stc
 movl %edi,%eax
 bswapl %eax
 movl %eax,4(%rsp,%rsi)
 movq %rdi,%rax
 bswapq %rax
 movb %al,1(%rsp,%rsi)
 movq 0(%rsp),%rcx
 movq %rcx,0(%rdx)
 movq 8(%rsp),%rcx
 movq %rcx,8(%rdx)
 movq 16(%rsp),%rcx
 movq %rcx,16(%rdx)
 movq 24(%rsp),%rcx
 movq %rcx,24(%rdx)
 movq 32(%rsp),%rcx
 movq %rcx,32(%rdx)
 movq 40(%rsp),%rcx
 movq %rcx,40(%rdx)
 movq 48(%rsp),%rcx
 movq %rcx,48(%rdx)
 movq 56(%rsp),%rcx
 movq %rcx,56(%rdx)
 movq (%rsp,%rsi),%rax
 jnc .Lbad
 jz .Lzero
 movq $1,64(%rdx)
 jmp .Ldone
.Lzero:
 movq $5,64(%rdx)
 jmp .Ldone
.Lbad:
 movq $0,64(%rdx)
.Ldone:
 movq 64(%rdx),%rcx
 orq %r8,%rcx
 orq %r9,%rcx
 movq %rcx,64(%rdx)
 movq %rbp,%rsp
 popq %rbp
 retq
.size indexed_frame_state,.-indexed_frame_state
.section .note.GNU-stack,"",@progbits
