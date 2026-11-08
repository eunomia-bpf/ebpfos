/* SPDX-License-Identifier: GPL-2.0-only */
/* One user-window family, two real cleanup exits and an ordinary scalar ABI. */
.text
.globl file_user_window
.type file_user_window,@function
file_user_window:
 movq %rdi,%rax
 stac
 testq %rsi,%rsi
 jnz .Lfile_window_alternate
 xorq $0x12345,%rax
 addq $7,%rax
 clac
 retq
.Lfile_window_alternate:
 xorq $0x54321,%rax
 addq $11,%rax
 clac
 retq
.size file_user_window,.-file_user_window
.section .note.GNU-stack,"",@progbits
