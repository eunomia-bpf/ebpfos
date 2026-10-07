; SPDX-License-Identifier: GPL-2.0-only
source_filename = "original-module.c"
target triple = "x86_64-unknown-linux-gnu"
module asm ".text"
module asm ".globl module_store"
module asm ".type module_store,@function"
module asm "module_store:"
module asm "movl $0x1234,(%rdi)"
module asm "retq"
module asm ".size module_store,.-module_store"
module asm ".globl module_tail"
module asm ".type module_tail,@function"
module asm "module_tail:"
module asm "jmp external_callee"
module asm ".size module_tail,.-module_tail"
declare void @module_store(ptr)
declare void @module_tail()
