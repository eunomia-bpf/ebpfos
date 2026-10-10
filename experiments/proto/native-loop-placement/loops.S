/* Fixed native compiler control; no BPF text is copied or modified. */
.text
.macro JUMP opcode, name, part
#if GLOBAL_TARGETS
 \opcode \name\()_\part
#else
 \opcode .L\name\()_\part
#endif
.endm
.macro WORK name, phase, exit_branch
 .p2align 6
 .globl \name
 .type \name,@function
\name:
 push %rbp
 mov %rsp,%rbp
 sub $128,%rsp
 mov %rbp,%r9
 mov %rdi,%rax
 xor %edi,%edi
 JUMP jmp,\name,fill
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
 JUMP jne,\name,fill
 xor %edi,%edi
 xor %esi,%esi
 JUMP jmp,\name,fold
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
 JUMP je,\name,end
 JUMP jmp,\name,fold
 .else
 JUMP jne,\name,fold
 .endif
 .globl \name\()_end
\name\()_end:
.L\name\()_end:
 leave
 ret
 .size \name,.-\name
.endm

WORK ne_p0,0,0
WORK exit_p0,0,1
WORK ne_p4,4,0
WORK exit_p4,4,1
WORK ne_p8,8,0
WORK exit_p8,8,1
WORK ne_p12,12,0
WORK exit_p12,12,1
WORK ne_p16,16,0
WORK exit_p16,16,1
WORK ne_p20,20,0
WORK exit_p20,20,1
WORK ne_p24,24,0
WORK exit_p24,24,1
WORK ne_p28,28,0
WORK exit_p28,28,1
WORK ne_p32,32,0
WORK exit_p32,32,1
WORK ne_p36,36,0
WORK exit_p36,36,1
WORK ne_p40,40,0
WORK exit_p40,40,1
WORK ne_p44,44,0
WORK exit_p44,44,1
WORK ne_p48,48,0
WORK exit_p48,48,1
WORK ne_p52,52,0
WORK exit_p52,52,1
WORK ne_p56,56,0
WORK exit_p56,56,1
WORK ne_p60,60,0
WORK exit_p60,60,1
.section .note.GNU-stack,"",@progbits
