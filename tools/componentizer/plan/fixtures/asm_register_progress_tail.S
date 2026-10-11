/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl progress_transfer
.type progress_transfer,@function
progress_transfer:
 cmpq $8,%rcx
 jb .Ltail
.Lwide:
 cmpq $8,%rdx
 jb .Ldone
 movb %al,0(%rdi)
 movb %al,1(%rdi)
 movb %al,2(%rdi)
 movb %al,3(%rdi)
 movb %al,4(%rdi)
 movb %al,5(%rdi)
 movb %al,6(%rdi)
 movb %al,7(%rdi)
 addq $8,%rdi
 subq $8,%rcx
 subq $8,%rdx
 cmpq $8,%rcx
 jae .Lwide
.Ltail:
 testl %ecx,%ecx
 jz .Ldone
.Lstep:
 testq %rdx,%rdx
 jz .Ldone
 movb %al,(%rdi)
 addq $1,%rdi
 subl $1,%ecx
 subq $1,%rdx
 testl %ecx,%ecx
 jnz .Lstep
.Ldone:
 retq
.size progress_transfer,.-progress_transfer
.section .note.GNU-stack,"",@progbits
