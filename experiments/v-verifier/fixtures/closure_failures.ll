; Compiler diagnostic only: no execution or Linux coverage claim.
target triple = "x86_64-pc-linux-gnu"
@missing_storage = external global i64
@second_storage = external global i64
@owned_storage = global ptr @leaf
@leaf_alias = alias void (), ptr @leaf
declare void @missing_c_body()

define void @root(ptr %callback) {
  %value = load volatile i64, ptr @missing_storage
  call void asm sideeffect "call hidden", ""()
  call void @missing_c_body()
  call void %callback()
  call void @leaf_alias()
  ret void
}
define void @hidden() {
  %value = load volatile i64, ptr @second_storage
  %callback = load volatile ptr, ptr @owned_storage
  call void @leaf()
  call void asm sideeffect "call missing_machine_body\0Acall *%rax", ""()
  ret void
}
define void @leaf() { ret void }
