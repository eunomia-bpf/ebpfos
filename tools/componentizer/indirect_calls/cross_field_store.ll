; The store starts in flags, but its second half overwrites run.
%struct.method_links = type { ptr, ptr }
%struct.linked_methods = type { i64, ptr, %struct.method_links }
@linked_object = external global %struct.linked_methods
define void @cross_field_write(i128 %bits) {
  store i128 %bits, ptr @linked_object
  ret void
}
; The same span can observe the callback's source pointer representation.
define i128 @cross_field_read() {
  %bits = load i128, ptr @linked_object
  ret i128 %bits
}
; A complete span over two ordinary pointer fields remains data storage.
define void @data_record_write(i128 %bits) {
  %data = getelementptr i8, ptr @linked_object, i64 16
  store i128 %bits, ptr %data
  ret void
}
define i128 @data_record_read() {
  %data = getelementptr i8, ptr @linked_object, i64 16
  %bits = load i128, ptr %data
  ret i128 %bits
}
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)
define void @data_record_copy() {
  %data = getelementptr i8, ptr @linked_object, i64 16
  call void @llvm.memcpy.p0.p0.i64(ptr %data, ptr %data, i64 16, i1 false)
  call void @llvm.memset.p0.i64(ptr %data, i8 0, i64 16, i1 false)
  ret void
}
define void @data_record_unknown_read(ptr %source) {
  %data = getelementptr i8, ptr @linked_object, i64 16
  call void @llvm.memcpy.p0.p0.i64(ptr %data, ptr %source, i64 16, i1 false)
  ret void
}
; Both possible eight-byte slots stay inside the native data subobject.
define void @bounded_data_write(i64 %index, i64 %bits) {
  %bounded = and i64 %index, 1
  %data = getelementptr i8, ptr @linked_object, i64 16
  %slot = getelementptr i64, ptr %data, i64 %bounded
  store i64 %bits, ptr %slot
  ret void
}
define i64 @bounded_data_read(i64 %index) {
  %bounded = and i64 %index, 1
  %data = getelementptr i8, ptr @linked_object, i64 16
  %slot = getelementptr i64, ptr %data, i64 %bounded
  %bits = load i64, ptr %slot
  ret i64 %bits
}
define void @bounded_data_copy(i64 %index) {
  %bounded = and i64 %index, 1
  %data = getelementptr i8, ptr @linked_object, i64 16
  %slot = getelementptr i64, ptr %data, i64 %bounded
  call void @llvm.memcpy.p0.p0.i64(ptr %data, ptr %slot, i64 8, i1 false)
  ret void
}
; A bounded index can still reach code storage or leave the native object.
define void @bounded_cross_field_write(i64 %index, i64 %bits) {
  %bounded = and i64 %index, 1
  %slot = getelementptr i64, ptr @linked_object, i64 %bounded
  store i64 %bits, ptr %slot
  ret void
}
define void @bounded_overrun_write(i64 %index, i64 %bits) {
  %bounded = and i64 %index, 1
  %data = getelementptr i8, ptr @linked_object, i64 24
  %slot = getelementptr i64, ptr %data, i64 %bounded
  store i64 %bits, ptr %slot
  ret void
}

; MC operand widths and offsets distinguish data from callback storage.
define void @assembly_data_write() {
  %data = getelementptr i8, ptr @linked_object, i64 16
  call void asm sideeffect "movq %rax, $0", "=*m,~{memory}"(ptr elementtype(i64) %data)
  ret void
}
define void @assembly_data_read() {
  %data = getelementptr i8, ptr @linked_object, i64 16
  call void asm sideeffect "movq $0, %rax", "*m,~{rax},~{memory}"(ptr elementtype(i64) %data)
  ret void
}
define void @assembly_cross_field_write() {
  call void asm sideeffect "movq %rax, 4($0)", "r,~{memory}"(ptr @linked_object)
  ret void
}
define void @assembly_overrun_write() {
  call void asm sideeffect "movq %rax, 28($0)", "r,~{memory}"(ptr @linked_object)
  ret void
}
define void @assembly_changed_address() {
  %data = getelementptr i8, ptr @linked_object, i64 16
  call void asm sideeffect "xorq $0, $0; movq %rax, ($0)", "r,~{memory},~{cc}"(ptr %data)
  ret void
}
