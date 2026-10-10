/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl phase_frame_state
.type phase_frame_state,@function
phase_frame_state:
 pushq %rbp
 movq %rsp,%rbp
 subq $128,%rsp
 .irp offset,0,8,16,24,32,40,48,56,64,72,80,88,96,104,112,120
 movq %rsi,\offset(%rsp)
 .endr
 xorl %edx,%edx
 cmpq $64,%rdi
 jl .Lphase
.Lblocks:
 subq $64,%rdi
 cmpq $64,%rdi
 jge .Lblocks
.Lphase:
 cmpl $1,%edx
 jg .Ldone
 je .Lcount
 cmpq $56,%rdi
 jge .Lpad
 testq %rdi,%rdi
 jz .Ldone
 movq $64,%rax
 subq %rdi,%rax
 movq %rsi,56(%rsp,%rax)
 movq $0,%rdi
 movl $1,%edx
 jmp .Lphase
.Lpad:
 addq $64,%rdi
 movl $2,%edx
 jmp .Lphase
.Lcount:
 addq $64,%rdi
 movl $2,%edx
 jmp .Lphase
.Ldone:
 xorq %rax,%rax
 .irp offset,0,8,16,24,32,40,48,56,64,72,80,88,96,104,112,120
 xorq \offset(%rsp),%rax
 .endr
 movq %rbp,%rsp
 popq %rbp
 retq
.size phase_frame_state,.-phase_frame_state
.section .note.GNU-stack,"",@progbits
