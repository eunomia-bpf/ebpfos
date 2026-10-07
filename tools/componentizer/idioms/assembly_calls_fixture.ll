; Read-only dependency cases, never execution evidence.
target triple = "x86_64-pc-linux-gnu"
module asm "call module_target"
define void @direct() {
  call void asm sideeffect "call preempt_schedule_thunk", ""()
  ret void
}
define void @plt_call() {
  call void asm sideeffect "call external_target@PLT", ""()
  ret void
}
define void @register_call() {
  call void asm sideeffect "call *%rax", ""()
  ret void
}
define void @memory_call() {
  call void asm sideeffect "call *8(%rax)", ""()
  ret void
}
define void @literal_address() {
  call void asm sideeffect "call 1234", ""()
  ret void
}
define void @arithmetic_target() {
  call void asm sideeffect "call external_target+8", ""()
  ret void
}
define void @local_label() {
  call void asm sideeffect "1: nop\0Acall 1b", ""()
  ret void
}
define void @alternative() {
  call void asm sideeffect "nop\0A.pushsection .altinstr_replacement,\22ax\22\0Acall rep_movs_alternative\0A.popsection", ""()
  ret void
}
define void @data_only() {
  call void asm sideeffect ".asciz \22call invented_target\22", ""()
  ret void
}
define void @unknown_instruction() {
  call void asm sideeffect "not_an_instruction\0Acall retained_target", ""()
  ret void
}
define void @unexpanded(ptr %fn) {
  call void asm sideeffect "call ${0:c}", "i"(ptr %fn)
  ret void
}
define void @mixed_template(i64 %n) {
  call void asm sideeffect "mov $0,%rax\0Acall literal_target", "r"(i64 %n)
  ret void
}
define void @intel() {
  call void asm sideeffect inteldialect "call intel_target", ""()
  ret void
}
define void @not_a_call() {
  call void asm sideeffect "jmp jump_target", ""()
  ret void
}
define void @conditional_jump() {
  call void asm sideeffect "jnz condition_target", ""()
  ret void
}
define void @indirect_jump() {
  call void asm sideeffect "jmp *%rax", ""()
  ret void
}
