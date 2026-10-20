; SPDX-License-Identifier: GPL-2.0-only
; Retain the captured-byte/pointer PHIs and two exits found in the BTF query.
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
define i64 @bounded_pointer_scan(ptr %input, ptr %output) {
entry:
  %end = getelementptr i8, ptr %input, i64 512
  %initial = load i8, ptr %input
  %nonzero = icmp ne i8 %initial, 0
  %within = icmp ult ptr %input, %end
  %enter = and i1 %within, %nonzero
  br i1 %enter, label %head, label %exit
head:
  %cursor = phi ptr [ %input, %entry ], [ %next, %step ]
  %destination = phi ptr [ %output, %entry ], [ %outnext, %step ]
  %byte = phi i8 [ %initial, %entry ], [ %loaded, %step ]
  %sum = phi i64 [ 0, %entry ], [ %answer, %step ]
  %stop = icmp eq i8 %byte, 33
  br i1 %stop, label %exit, label %step
step:
  %wide = zext i8 %byte to i64
  %scaled = mul i64 %sum, 33
  %answer = xor i64 %scaled, %wide
  store i8 %byte, ptr %destination
  %outnext = getelementptr i8, ptr %destination, i64 1
  %next = getelementptr i8, ptr %cursor, i64 1
  %loaded = load i8, ptr %next
  %next_nonzero = icmp ne i8 %loaded, 0
  %next_within = icmp ult ptr %next, %end
  %more = and i1 %next_within, %next_nonzero
  br i1 %more, label %head, label %exit
exit:
  %result = phi i64 [ 0, %entry ], [ %sum, %head ], [ %answer, %step ]
  ret i64 %result
}
