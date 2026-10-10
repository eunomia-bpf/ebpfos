/* SPDX-License-Identifier: GPL-2.0-only */
/* Linked-entry family: wrapper and body have separate exact extents. */
.macro WRAPPER name
.text
.globl \name
.type \name,@function
\name:
 endbr64
 jmp \name\()_impl
.size \name,.-\name
.endm
.macro COMPUTE name,suffix,di,si,ax
.section .text.helpers,"ax",@progbits
.globl \name
.type \name,@function
\name:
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
.endm
WRAPPER cfg32
WRAPPER cfg64
COMPUTE cfg32_impl,l,%edi,%esi,%eax
COMPUTE cfg64_impl,q,%rdi,%rsi,%rax
.section .note.GNU-stack,"",@progbits
