/* SPDX-License-Identifier: GPL-2.0-only */
/* One cache-opcode family fixture; not a replacement for Linux code. */
.text
.globl cache_state
.type cache_state,@function
cache_state:
 testq %rsi,%rsi
 stc
 clflush (%rdi)
 clflushopt 1(%rdi)
 clwb 2(%rdi)
 movzbl 3(%rdi),%eax
 adcq %rsi,%rax
 retq
.size cache_state,.-cache_state
.section .note.GNU-stack,"",@progbits
