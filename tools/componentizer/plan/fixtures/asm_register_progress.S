/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl progress_transfer
.type progress_transfer,@function
progress_transfer:
 testq %rcx,%rcx
 jz .Ldone
.Lstep:
 testq %rdx,%rdx
 jz .Ldone
 movb %al,(%rdi)
 addq $1,%rdi
 subq $1,%rcx
 subq $1,%rdx
 testq %rcx,%rcx
 jnz .Lstep
.Ldone:
 retq
.size progress_transfer,.-progress_transfer
.section .note.GNU-stack,"",@progbits
