/* SPDX-License-Identifier: GPL-2.0-only */
.section .fixup,"ax",@progbits
.type movzx_recovery,@notype
movzx_recovery:
 movq $-14,%rax
 retq
.size movzx_recovery,.-movzx_recovery
.text
.macro LOAD name,opcode,part
.globl \name
.type \name,@function
\name:
 movq %rsi,%rax
 testq %rdx,%rdx
 jz movzx_recovery
 stc
1: \opcode (%rdi),\part
 adcq %rdx,%rax
 retq
.size \name,.-\name
.pushsection __ex_table,"a",@progbits
.balign 4
.long 1b-.
.long movzx_recovery-.
.long 3
.popsection
.endm
LOAD zx16_8,movzbw,%ax
LOAD zx32_8,movzbl,%eax
LOAD zx32_16,movzwl,%eax
LOAD zx64_8,movzbq,%rax
LOAD zx64_16,movzwq,%rax
.section .note.GNU-stack,"",@progbits
