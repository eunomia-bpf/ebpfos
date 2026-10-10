/* SPDX-License-Identifier: GPL-2.0-only */
/* MC control-flow family: dead privileged/fault bytes remain native source. */
.text
.macro COMPUTE name,suffix,di,si,ax
.globl \name
.type \name,@function
\name:
 jmp .Llive\@
.Ldead\@:
 rdmsr
.Ldeadfix\@:
 ud2
.Llive\@:
 mov\suffix \di,\ax
 test\suffix \di,\di
 js .Lnegative\@
 add\suffix \si,\ax
 jc .Lcarry\@
 retq
.Lcarry\@:
 xor\suffix $0x1735,\ax
 retq
.Lnegative\@:
 sub\suffix \si,\ax
 jo .Loverflow\@
 retq
.Loverflow\@:
 xor\suffix $0x7183,\ax
 retq
.size \name,.-\name
.pushsection __ex_table,"a"
.balign 4
.long .Ldead\@-.
.long .Ldeadfix\@-.
.long 9
.popsection
.endm
COMPUTE cfg32,l,%edi,%esi,%eax
COMPUTE cfg64,q,%rdi,%rsi,%rax
.section .note.GNU-stack,"",@progbits
