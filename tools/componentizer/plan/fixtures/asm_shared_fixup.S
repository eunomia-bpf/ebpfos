/* SPDX-License-Identifier: GPL-2.0-only */
/* MOV family: original shared recovery code, also reached by a plain branch. */
.section .fixup,"ax",@progbits
.type shared_recovery,@notype
shared_recovery:
 movq $-14,%rax
 retq
.size shared_recovery,.-shared_recovery

.text
.macro LOAD name,opcode,part
.globl \name
.type \name,@function
\name:
 testq %rsi,%rsi
 jz shared_recovery
 xorl %eax,%eax
 stc
1: \opcode (%rdi),\part
 adcq %rsi,%rax
 retq
.size \name,.-\name
.pushsection __ex_table,"a",@progbits
.balign 4
.long 1b-.
.long shared_recovery-.
.long 3
.popsection
.endm
LOAD shared_load8,movb,%al
LOAD shared_load16,movw,%ax
LOAD shared_load32,movl,%eax
LOAD shared_load64,movq,%rax
.section .note.GNU-stack,"",@progbits
