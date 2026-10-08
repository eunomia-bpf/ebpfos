/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl fence_state
.type fence_state,@function
fence_state:
 testq %rdi,%rdi
 stc
 lfence
 movq %rdi,%rax
 adcq %rsi,%rax
 retq
.size fence_state,.-fence_state
.section .note.GNU-stack,"",@progbits
