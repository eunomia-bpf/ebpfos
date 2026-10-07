@holder = global i64 0
@object = global { i64, i64 } zeroinitializer
declare i64 @opaque(i64)

define i1 @equal(ptr %a, ptr %b) {
  %result = icmp eq ptr %a, %b
  ret i1 %result
}
define i1 @null_only(ptr %a) {
  %result = icmp ne ptr %a, null
  ret i1 %result
}
define i1 @ordered(ptr %a, ptr %b) {
  %result = icmp ult ptr %a, %b
  ret i1 %result
}
define i64 @hashed(ptr %p, ptr %slot, i1 %choose) {
  %address = ptrtoint ptr %p to i64
  %hash = xor i64 %address, 109
  %selected = select i1 %choose, i64 %hash, i64 0
  store i64 %selected, ptr %slot
  %result = call i64 @opaque(i64 %selected)
  ret i64 %selected
}
define ptr @roundtrip(ptr %p) {
  %address = ptrtoint ptr %p to i64
  %tag = or i64 %address, 1
  %result = inttoptr i64 %tag to ptr
  ret ptr %result
}
define i64 @looped(ptr %p, i64 %n) {
entry:
  %address = ptrtoint ptr %p to i64
  br label %loop
loop:
  %value = phi i64 [ %address, %entry ], [ %next, %loop ]
  %count = phi i64 [ %n, %entry ], [ %remaining, %loop ]
  %next = add i64 %value, 1
  %remaining = sub i64 %count, 1
  %keep = icmp ne i64 %remaining, 0
  br i1 %keep, label %loop, label %exit
exit:
  ret i64 %next
}
define i64 @select_condition(ptr %p) {
  %condition = ptrtoint ptr %p to i1
  %chosen = select i1 %condition, i64 11, i64 22
  ret i64 %chosen
}
define i64 @load_gap(ptr %p) {
  %address = ptrtoint ptr %p to i64
  store i64 %address, ptr @holder
  %loaded = load i64, ptr @holder
  %result = sub i64 %loaded, 1
  ret i64 %result
}
define i64 @callee_return_gap(ptr %p) {
  %address = ptrtoint ptr %p to i64
  %result = call i64 @opaque(i64 %address)
  ret i64 %result
}
define i64 @constant_origin() {
  %result = add i64 ptrtoint (ptr @object to i64), 5
  ret i64 %result
}
define <2 x i64> @vector_origin(<2 x ptr> %p) {
  %addresses = ptrtoint <2 x ptr> %p to <2 x i64>
  %result = add <2 x i64> %addresses, <i64 1, i64 2>
  ret <2 x i64> %result
}
define i1 @integer_compare(ptr %a, ptr %b) {
  %left = ptrtoint ptr %a to i64
  %right = ptrtoint ptr %b to i64
  %result = icmp eq i64 %left, %right
  ret i1 %result
}
define void @atomic_sink(ptr %p, ptr %slot) {
  %address = ptrtoint ptr %p to i64
  %old = atomicrmw xchg ptr %slot, i64 %address seq_cst
  %pair = cmpxchg ptr %slot, i64 %address, i64 0 seq_cst seq_cst
  call void asm sideeffect "", "r"(i64 %address)
  ret void
}
define i64 @plain_integer(i64 %number) {
  %result = xor i64 %number, 109
  ret i64 %result
}
