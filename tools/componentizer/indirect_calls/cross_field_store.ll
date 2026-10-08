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
