; Read-only analysis controls, no runtime wait code.
declare i64 @prepare_to_wait_event(ptr, ptr, i64)
define void @finish_wait(ptr %head, ptr %entry) { ret void }
declare void @remove_wait_queue(ptr, ptr)
declare void @finish_swait(ptr, ptr)
declare void @schedule()
define void @paired(ptr %head) {
  %entry = alloca [64 x i8]
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  call void @schedule()
  call void @finish_wait(ptr %head, ptr %entry)
  ret void
}
define void @wrong_head(ptr %first, ptr %second, ptr %entry) {
  %r = call i64 @prepare_to_wait_event(ptr %first, ptr %entry, i64 1)
  call void @finish_wait(ptr %second, ptr %entry)
  ret void
}
define void @wrong_entry(ptr %head, ptr %first, ptr %second) {
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %first, i64 1)
  call void @finish_wait(ptr %head, ptr %second)
  ret void
}
define void @cleanup_first(ptr %head, ptr %entry) {
  call void @finish_wait(ptr %head, ptr %entry)
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  ret void
}
define void @missing_exit(ptr %head, ptr %entry, i1 %choose) {
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  br i1 %choose, label %cleanup, label %done
cleanup:
  call void @finish_wait(ptr %head, ptr %entry)
  br label %done
done:
  ret void
}
define void @split_cleanups(ptr %head, ptr %entry, i1 %choose) {
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  br i1 %choose, label %left, label %right
left:
  call void @finish_wait(ptr %head, ptr %entry)
  ret void
right:
  call void @remove_wait_queue(ptr %head, ptr %entry)
  ret void
}
define void @mixed_family(ptr %head, ptr %entry) {
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  call void @finish_swait(ptr %head, ptr %entry)
  ret void
}
@finish_wait_alias = alias void (ptr, ptr), ptr @finish_wait
define void @alias_and_cast(ptr %head, ptr %entry) {
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  %cast = getelementptr i8, ptr %entry, i64 0
  call void @finish_wait_alias(ptr %head, ptr %cast)
  ret void
}
define void @repeated_site(ptr %head, ptr %entry, i1 %again) {
start:
  br label %loop
loop:
  %r = call i64 @prepare_to_wait_event(ptr %head, ptr %entry, i64 1)
  call void @finish_wait(ptr %head, ptr %entry)
  br i1 %again, label %loop, label %done
done:
  ret void
}
