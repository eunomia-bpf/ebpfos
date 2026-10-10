/* Fixed native code; runtime arguments select only data placement. */
.text
.macro WORK name, phase, exit_branch
 .p2align 6
 .globl \name
 .type \name,@function
\name:
 push %rbp
 mov %rsp,%rbp
 mov %rsi,%r9
 mov %rdi,%rax
 xor %edi,%edi
 jmp .L\name\()_fill
 .p2align 6
 .globl \name\()_fill
\name\()_fill:
.L\name\()_fill:
 mov %r9,%rsi
 add $-128,%rsi
 add %rdi,%rsi
 mov %rax,0(%rsi)
 add $13,%rax
 add $8,%rdi
 cmp $128,%rdi
 jne .L\name\()_fill
 xor %edi,%edi
 xor %esi,%esi
 jmp .L\name\()_fold
 .p2align 6
 .space \phase,0x90
 .globl \name\()_fold
\name\()_fold:
.L\name\()_fold:
 mov %r9,%rdx
 add $-128,%rdx
 add %rdi,%rdx
 mov 0(%rdx),%rax
 imul $33,%rsi,%rsi
 xor %rsi,%rax
 add $8,%rdi
 mov %rax,%rsi
 cmp $128,%rdi
 .if \exit_branch
 je .L\name\()_end
 jmp .L\name\()_fold
 .else
 jne .L\name\()_fold
 .endif
 .globl \name\()_end
\name\()_end:
.L\name\()_end:
 leave
 ret
 .size \name,.-\name
.endm

WORK scratch_ne,0,0
WORK scratch_exit,0,1
.section .note.GNU-stack,"",@progbits
