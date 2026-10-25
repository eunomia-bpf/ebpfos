; Read-only extractor controls; never loaded into a kernel.
%struct.file_operations = type { ptr, ptr }
%struct.work_struct = type { ptr }
%struct.timer_list = type { ptr }
@fops = constant %struct.file_operations { ptr @method, ptr @bypassed }
@work = global %struct.work_struct { ptr @work_callback }
@timer = global %struct.timer_list { ptr @timer_callback }
@sys_call_table = constant [1 x ptr] [ptr @__x64_sys_test]
define void @__x64_sys_test() {
  call void @private_helper()
  ret void
}
define void @private_helper() { ret void }
define void @do_syscall_64(i64 %index) {
  %slot = getelementptr [1 x ptr], ptr @sys_call_table, i64 0, i64 %index
  %fp = load ptr, ptr %slot
  call void %fp()
  ret void
}
define void @__x64_sys_unregistered() { ret void }
define void @object_helper() { ret void }
define void @method() {
  call void @object_helper()
  ret void
}
define void @bypassed() { ret void }
define void @work_callback() { ret void }
define void @timer_callback() { ret void }
define void @common_interrupt() {
  %slot = getelementptr %struct.file_operations, ptr @fops, i32 0, i32 0
  %fp = load ptr, ptr %slot
  call void %fp()
  call void @bypassed()
  ret void
}
define void @replace(ptr %fp) {
  %slot = getelementptr %struct.file_operations, ptr @fops, i32 0, i32 1
  store ptr %fp, ptr %slot
  %next = load ptr, ptr %slot
  call void %next()
  ret void
}
