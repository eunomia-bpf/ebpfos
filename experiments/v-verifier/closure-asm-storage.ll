; Regression: assembly operands are part of the source closure.
target triple = "x86_64-unknown-linux-gnu"
@missing_storage = external global i32
@owned_storage = internal global i32 7

define void @external_asm() {
  call void asm sideeffect "", "*m,~{memory}"(ptr elementtype(i32) @missing_storage)
  ret void
}
define void @owned_asm() {
  call void asm sideeffect "", "*m,~{memory}"(ptr elementtype(i32) @owned_storage)
  ret void
}
