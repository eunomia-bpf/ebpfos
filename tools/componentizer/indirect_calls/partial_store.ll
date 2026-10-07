; A partial write cannot provide a whole function value, even if its low bits
; were read from a typed callback field.
%struct.operations = type { ptr }
define void @partial_callback_write(ptr %dst, ptr %src) {
  %input = getelementptr %struct.operations, ptr %src, i64 0, i32 0
  %output = getelementptr %struct.operations, ptr %dst, i64 0, i32 0
  %bits = load i32, ptr %input
  store i32 %bits, ptr %output
  ret void
}
