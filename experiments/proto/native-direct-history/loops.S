/* Native controls only: identical loops at distinct function addresses. */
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
WORK history_0,0,0
WORK history_1,0,0
WORK history_2,0,0
WORK history_3,0,0
WORK history_4,0,0
WORK history_5,0,0
WORK history_6,0,0
WORK history_7,0,0
WORK history_8,0,0
WORK history_9,0,0
WORK history_10,0,0
WORK history_11,0,0
WORK history_12,0,0
WORK history_13,0,0
WORK history_14,0,0
WORK history_15,0,0
WORK history_16,0,0
WORK history_17,0,0
WORK history_18,0,0
WORK history_19,0,0
WORK history_20,0,0
WORK history_21,0,0
WORK history_22,0,0
WORK history_23,0,0
WORK history_24,0,0
WORK history_25,0,0
WORK history_26,0,0
WORK history_27,0,0
WORK history_28,0,0
WORK history_29,0,0
WORK history_30,0,0
WORK history_31,0,0
WORK history_32,0,0
WORK history_33,0,0
WORK history_34,0,0
WORK history_35,0,0
WORK history_36,0,0
WORK history_37,0,0
WORK history_38,0,0
WORK history_39,0,0
WORK history_40,0,0
WORK history_41,0,0
WORK history_42,0,0
WORK history_43,0,0
WORK history_44,0,0
WORK history_45,0,0
WORK history_46,0,0
WORK history_47,0,0
WORK history_48,0,0
WORK history_49,0,0
WORK history_50,0,0
WORK history_51,0,0
WORK history_52,0,0
WORK history_53,0,0
WORK history_54,0,0
WORK history_55,0,0
WORK history_56,0,0
WORK history_57,0,0
WORK history_58,0,0
WORK history_59,0,0
WORK history_60,0,0
WORK history_61,0,0
WORK history_62,0,0
WORK history_63,0,0

.p2align 6
.globl history_call
.type history_call,@function
history_call:
 jmp *%rdx
.size history_call,.-history_call
.section .note.GNU-stack,"",@progbits

/* Equal-layout native batches; inner calls differ only in their target. */
.text
.macro FIXED_BATCH name, target
 .p2align 6
 .globl \name
 .type \name,@function
\name:
 push %rbp
 mov %rsp,%rbp
 push %r12
 push %r13
 push %r14
 sub $8,%rsp
 mov %rdi,%r12
 mov %rsi,%r13
 xor %r14d,%r14d
 test %r12,%r12
 je .L\name\()_done
 jmp .L\name\()_loop
 .p2align 6
 .globl \name\()_loop
\name\()_loop:
.L\name\()_loop:
 mov $255,%edi
 mov %r13,%rsi
 lea scratch_ne(%rip),%rdx
 call \target
 add %rax,%r14
 dec %r12
 jne .L\name\()_loop
.L\name\()_done:
 mov %r14,%rax
 add $8,%rsp
 pop %r14
 pop %r13
 pop %r12
 leave
 ret
 .size \name,.-\name
.endm
FIXED_BATCH measured_direct,scratch_ne
FIXED_BATCH measured_indirect,history_call
.section .note.GNU-stack,"",@progbits
