target triple = "x86_64-pc-linux-gnu"

module asm ".text"
module asm ".global asm_return"
module asm ".type asm_return,@function"
module asm "asm_return:"
module asm "911: .pushsection .discard.annotate_insn,\22M\22,@progbits,8; .long 911b - .,1; .popsection"
module asm "ret; int3"
module asm ".size asm_return,.-asm_return"
module asm ".type asm_return_only,@function"
module asm "asm_return_only: ret"
module asm ".size asm_return_only,.-asm_return_only"
module asm ".type mutable_return,@function"
module asm "mutable_return: ret; int3"
module asm ".size mutable_return,.-mutable_return"
module asm ".type integer_return,@function"
module asm "integer_return: ret"
module asm ".size integer_return,.-integer_return"
module asm ".type argument_return,@function"
module asm "argument_return: ret"
module asm ".size argument_return,.-argument_return"
module asm ".type variadic_return,@function"
module asm "variadic_return: ret"
module asm ".size variadic_return,.-variadic_return"
module asm ".type fast_return,@function"
module asm "fast_return: ret"
module asm ".size fast_return,.-fast_return"
module asm ".type never_return,@function"
module asm "never_return: ret"
module asm ".size never_return,.-never_return"
module asm ".type stack_return,@function"
module asm "stack_return: ret $8"
module asm ".size stack_return,.-stack_return"
module asm ".type side_effect,@function"
module asm "side_effect: movl $1,(%rdi); ret"
module asm ".size side_effect,.-side_effect"
module asm ".type jump_return,@function"
module asm "jump_return: jmp asm_return"
module asm ".size jump_return,.-jump_return"
module asm ".type relocated_return,@function"
module asm "relocated_return: ret; .quad external_variable"
module asm ".size relocated_return,.-relocated_return"
module asm ".type relocated_opcode,@function"
module asm "relocated_opcode: ret"
module asm ".reloc relocated_opcode,R_X86_64_8,external_variable"
module asm ".size relocated_opcode,.-relocated_opcode"
module asm "relocation_prefix: .quad 0"
module asm ".type straddling_relocation,@function"
module asm "straddling_relocation: ret"
module asm ".size straddling_relocation,.-straddling_relocation"
module asm ".reloc relocation_prefix+4,R_X86_64_64,external_variable"
module asm ".type unsized_return,@function"
module asm "unsized_return: ret"
module asm ".type data_return,@object"
module asm "data_return: ret"
module asm ".size data_return,.-data_return"
module asm "untyped_return: ret"
module asm ".size untyped_return,.-untyped_return"
module asm ".section .rodata"
module asm ".type nonexec_return,@function"
module asm "nonexec_return: .byte 0xc3"
module asm ".size nonexec_return,.-nonexec_return"

declare void @asm_return()
declare void @asm_return_only()
declare void @mutable_return()
declare i64 @integer_return()
declare void @argument_return(i64)
declare void @variadic_return(...)
declare fastcc void @fast_return()
declare void @never_return() noreturn
declare void @stack_return()
declare void @side_effect()
declare void @jump_return()
declare void @relocated_return()
declare void @relocated_opcode()
declare void @straddling_relocation()
declare void @unsized_return()
declare void @data_return()
declare void @untyped_return()
declare void @nonexec_return()

define i32 @main() {
  call void @asm_return()
  call void @asm_return_only()
  ret i32 0
}

!ebpfos.static.calls = !{!0}
!0 = !{!"mutable_return", !"mutable_key", !1}
!1 = !{}
