target triple = "x86_64-pc-linux-gnu"

define i64 @lift_stack(ptr %p, i64 %v) {
  %a = load volatile i64, ptr %p, align 8
  %b = add i64 %a, %v
  store volatile i64 %b, ptr %p, align 8
  call void asm sideeffect "lock addl $$0,-4(%rsp)", "~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"()
  %q = getelementptr i64, ptr %p, i64 1
  %c = load volatile i64, ptr %q, align 8
  call void asm sideeffect "mfence", "~{memory},~{dirflag},~{fpsr},~{flags}"()
  %r = xor i64 %b, %c
  ret i64 %r
}
define i64 @lift_mfence(ptr %p, i64 %v) {
  %a = load volatile i64, ptr %p, align 8
  %b = add i64 %a, %v
  store volatile i64 %b, ptr %p, align 8
  call void asm sideeffect "mfence", "~{memory},~{dirflag},~{fpsr},~{flags}"()
  %q = getelementptr i64, ptr %p, i64 1
  %c = load volatile i64, ptr %q, align 8
  %r = xor i64 %b, %c
  ret i64 %r
}
define i64 @lift_wrapper(ptr %p, i64 %v) nosync memory(none) {
  %r = call i64 @lift_stack(ptr %p, i64 %v) nosync memory(none)
  ret i64 %r
}
define void @nonzero() {
  call void asm sideeffect "lock addl $$1,-4(%rsp)", "~{memory},~{flags}"()
  ret void
}
define void @offset() {
  call void asm sideeffect "lock addl $$0,-8(%rsp)", "~{memory},~{flags}"()
  ret void
}
define void @base() {
  call void asm sideeffect "lock addl $$0,-4(%rax)", "~{memory},~{flags}"()
  ret void
}
define void @unlocked() {
  call void asm sideeffect "addl $$0,-4(%rsp)", "~{memory},~{flags}"()
  ret void
}
define void @segment() {
  call void asm sideeffect "lock addl $$0,%gs:-4(%rsp)", "~{memory},~{flags}"()
  ret void
}
define void @load_fence() {
  call void asm sideeffect "lfence", "~{memory}"()
  ret void
}
define void @store_fence() {
  call void asm sideeffect "sfence", "~{memory}"()
  ret void
}
define void @extra() {
  call void asm sideeffect "mfence\0Anop", "~{memory}"()
  ret void
}
define void @clobber() {
  call void asm sideeffect "mfence", "~{memory},~{rax}"()
  ret void
}
define void @no_memory() {
  call void asm sideeffect "mfence", "~{flags}"()
  ret void
}
define void @no_sideeffect() {
  call void asm "mfence", "~{memory}"()
  ret void
}
define void @weaker() {
  fence acquire
  fence release
  fence acq_rel
  fence syncscope("singlethread") seq_cst
  ret void
}
