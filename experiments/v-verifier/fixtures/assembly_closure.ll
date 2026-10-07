; Native compiler regression, not configured Linux execution evidence.
target triple = "x86_64-pc-linux-gnu"
@state = global [2 x i64] zeroinitializer, align 8

define void @root(i64 %seed) {
  %unused = call i64 asm sideeffect "call hidden_callee", "={rdi},0,~{rax},~{rcx},~{rdx},~{rsi},~{r8},~{r9},~{r10},~{r11},~{memory},~{flags}"(i64 %seed)
  ret void
}
define void @hidden_callee(i64 %seed) noinline {
  %value = load volatile i64, ptr @state, align 8
  %next = add i64 %value, %seed
  store volatile i64 %next, ptr @state, align 8
  call void @nested_callee(i64 %seed)
  ret void
}
define void @nested_callee(i64 %seed) noinline {
  %other = getelementptr [2 x i64], ptr @state, i64 0, i64 1
  %value = load volatile i64, ptr %other, align 8
  %changed = xor i64 %value, %seed
  store volatile i64 %changed, ptr %other, align 8
  ret void
}

define void @plt_root() {
  call void asm sideeffect "call plt_callee@PLT", "~{memory},~{flags}"()
  ret void
}
define void @plt_callee() noinline { ret void }
define void @branch_root() {
  call void asm sideeffect "jmp branch_callee", ""()
  ret void
}
define void @branch_callee() noinline { ret void }
define void @alternative_root() {
  call void asm sideeffect "nop\0A.pushsection .altinstr_replacement,\22ax\22\0Acall alternative_callee\0A.popsection", ""()
  ret void
}
define void @alternative_callee() noinline { ret void }
define void @local_root() {
  call void asm sideeffect "1: nop\0Acall 1b", ""()
  ret void
}
define void @data_root() {
  call void asm sideeffect ".asciz \22call imaginary_callee\22", ""()
  ret void
}
define void @intel_root() {
  call void asm sideeffect inteldialect "call intel_callee", ""()
  ret void
}
define void @intel_callee() noinline { ret void }

define void @missing_root() {
  call void asm sideeffect "call missing_assembly_body", ""()
  ret void
}
define void @indirect_root() {
  call void asm sideeffect "call *%rax", ""()
  ret void
}
define void @indirect_branch_root() {
  call void asm sideeffect "jmp *%rax", ""()
  ret void
}
define void @offset_root() {
  call void asm sideeffect "call hidden_callee+8", ""()
  ret void
}
define void @temporary_root() {
  call void asm sideeffect "call .Lundefined", ""()
  ret void
}
define void @non_c_root() {
  call void asm sideeffect "call non_c_callee", ""()
  ret void
}
define fastcc void @non_c_callee() { ret void }
define void @partial_root() {
  call void asm sideeffect "not_an_instruction\0Acall hidden_callee", ""()
  ret void
}
