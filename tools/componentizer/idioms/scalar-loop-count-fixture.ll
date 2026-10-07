target triple = "x86_64-unknown-linux-gnu"
define i64 @scalar_loop(ptr %input, ptr %output, i32 %count) {
entry:
  %empty = icmp eq i32 %count, 0
  br i1 %empty, label %done, label %loop.preheader
loop.preheader:
  br label %loop
loop:
  %remaining = phi i32 [ %count, %loop.preheader ], [ %next, %loop ]
  %sum = phi i64 [ 0, %loop.preheader ], [ %result, %loop ]
  %p = phi ptr [ %input, %loop.preheader ], [ %p.next, %loop ]
  %q = phi ptr [ %output, %loop.preheader ], [ %q.next, %loop ]
  %byte = load i8, ptr %p, align 1
  %value = zext i8 %byte to i64
  %result = add i64 %sum, %value
  store i8 %byte, ptr %q, align 1
  %p.next = getelementptr i8, ptr %p, i64 1
  %q.next = getelementptr i8, ptr %q, i64 1
  %next = add i32 %remaining, -1
  %more = icmp ne i32 %next, 0
  br i1 %more, label %loop, label %done
done:
  %answer = phi i64 [ 0, %entry ], [ %result, %loop ]
  ret i64 %answer
}
