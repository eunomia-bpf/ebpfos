; SPDX-License-Identifier: GPL-2.0-only
; Opaque pointers permit a mismatched call type: the importer must still
; discover that call and apply its unchanged source/native ABI checks.
@alias = alias i32 (i32), ptr @native
@stored = global ptr @native

define i32 @native(i32 %x) { ret i32 %x }
declare void @consume(ptr, ptr)
declare i32 @personality(...)

define i32 @caller() {
entry:
  call void @consume(ptr @native, ptr @native)
  %direct = call i32 @native(i32 1)
  %zero = getelementptr i8, ptr @native, i64 0
  %via_zero = call i32 %zero(i32 2)
  %space = addrspacecast ptr @native to ptr addrspace(1)
  %back = addrspacecast ptr addrspace(1) %space to ptr
  %via_space = call i32 %back(i32 3)
  %wrong_type = call i64 @native(i64 4)
  %via_alias = call i32 @alias(i32 5)
  %loaded = load ptr, ptr @stored
  %indirect = call i32 %loaded(i32 6)
  br label %join
join:
  %single = phi ptr [@native, %entry]
  %via_phi = call i32 %single(i32 7)
  %selected = select i1 true, ptr @native, ptr @native
  %via_select = call i32 %selected(i32 8)
  ret i32 %direct
}

define i32 @invoke_caller() personality ptr @personality {
  %result = invoke i32 @native(i32 9) to label %normal unwind label %failed
normal:
  ret i32 %result
failed:
  %pad = landingpad {ptr, i32} cleanup
  ret i32 0
}
