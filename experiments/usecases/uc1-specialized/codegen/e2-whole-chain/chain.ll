; Behavioral compiler fixture, not a kernel workload or performance result.
target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
@selected_ops = constant { ptr } { ptr @selected_read }
@peer_ops = constant { ptr } { ptr @peer_read }
@selected_file = global { ptr, ptr } { ptr @peer_ops, ptr @selected_ops }
@peer_file = global { ptr, ptr } { ptr @selected_ops, ptr @peer_ops }
@rebound_ops = constant { ptr, ptr } { ptr @selected_read, ptr @peer_read }
@rebound_file = global { ptr, ptr } { ptr @peer_ops, ptr @rebound_ops }
define i64 @selected_read(i64 %x) {
 %a = mul i64 %x, 7
 %b = add i64 %a, 13
 ret i64 %b
}
define i64 @peer_read(i64 %x) noinline {
 %a = mul i64 %x, 3
 %b = sub i64 %a, 4
 ret i64 %b
}
define i64 @through(ptr %callback, i64 %x) {
 %r = call i64 %callback(i64 %x)
 ret i64 %r
}
define i64 @root(ptr %file, i64 %x) noinline {
 %slot = getelementptr i8, ptr %file, i64 8
 %table = load ptr, ptr %slot, align 8
 %callback = load ptr, ptr %table, align 8
 %r = call i64 @through(ptr %callback, i64 %x)
 ret i64 %r
}
define i64 @volatile_root(ptr %file, i64 %x) noinline {
 %slot = getelementptr i8, ptr %file, i64 8
 %table = load volatile ptr, ptr %slot, align 8
 %callback = load ptr, ptr %table, align 8
 %r = call i64 @through(ptr %callback, i64 %x)
 ret i64 %r
}
define i64 @generic_root(ptr %file, i64 %x) noinline {
 %slot = getelementptr i8, ptr %file, i64 8
 %table = load ptr, ptr %slot, align 8
 %callback = load ptr, ptr %table, align 8
 %r = call i64 @through(ptr %callback, i64 %x)
 ret i64 %r
}
; The table address changes while the selected method pointer stays fixed.
; A nested-field assumption must preserve observations of that new table.
define i64 @nested_root(ptr %file, i64 %x) noinline {
 %slot = getelementptr i8, ptr %file, i64 8
 %table = load ptr, ptr %slot, align 8
 %callback = load ptr, ptr %table, align 8
 %r = call i64 @through(ptr %callback, i64 %x)
 %same = icmp eq ptr %table, @rebound_ops
 %result = select i1 %same, i64 %r, i64 -99999
 ret i64 %result
}
define i64 @nested_volatile_root(ptr %file, i64 %x) noinline {
 %slot = getelementptr i8, ptr %file, i64 8
 %table = load ptr, ptr %slot, align 8
 %callback = load volatile ptr, ptr %table, align 8
 %r = call i64 @through(ptr %callback, i64 %x)
 ret i64 %r
}
define i32 @main() {
entry:
 br label %loop
loop:
 %i = phi i64 [ -1000, %entry ], [ %next, %loop ]
 %sum = phi i64 [ 0, %entry ], [ %all, %loop ]
 %selected = call i64 @root(ptr @selected_file, i64 %i)
 %peer = call i64 @generic_root(ptr @peer_file, i64 %i)
 %volatile = call i64 @volatile_root(ptr @selected_file, i64 %i)
 %nested = call i64 @nested_root(ptr @rebound_file, i64 %i)
 %nested_volatile = call i64 @nested_volatile_root(ptr @rebound_file, i64 %i)
 %one = add i64 %sum, %selected
 %two = add i64 %one, %peer
 %three = add i64 %two, %volatile
 %four = add i64 %three, %nested
 %all = add i64 %four, %nested_volatile
 %next = add i64 %i, 1
 %done = icmp eq i64 %next, 1001
 br i1 %done, label %end, label %loop
end:
 %bad = icmp ne i64 %all, 96048
 %status = zext i1 %bad to i32
 ret i32 %status
}
