; Compiler diagnostics only; no kernel function is rewritten in this fixture.
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
@target = internal global { i8, [63 x i8] } { i8 77, [63 x i8] zeroinitializer }, align 16
@captured_slot = global ptr null

define internal i64 @read_tag(ptr nocapture %slot) noinline memory(argmem: read) {
  %field = getelementptr i8, ptr %slot, i64 8
  %p = load ptr, ptr %field
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @positive(i64 %index, i1 %nullbase) {
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  %p = getelementptr i8, ptr @target, i64 %index
  %q = inttoptr i64 %index to ptr
  %selected = select i1 %nullbase, ptr %q, ptr %p
  store ptr %selected, ptr %field
  store ptr null, ptr %slot
  %result = call i64 @read_tag(ptr %slot)
  ret i64 %result
}
define i64 @positive_phi(i64 %index, i1 %nullbase) {
entry:
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  br i1 %nullbase, label %null, label %object
null:
  %q = inttoptr i64 %index to ptr
  br label %join
object:
  %p = getelementptr i8, ptr @target, i64 %index
  br label %join
join:
  %selected = phi ptr [ %q, %null ], [ %p, %object ]
  store ptr %selected, ptr %field
  %result = call i64 @read_tag(ptr %slot)
  ret i64 %result
}

define i64 @public_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define internal i64 @captured_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @captured(i64 %index) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  store ptr %slot, ptr @captured_slot
  %result = call i64 @captured_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @volatile_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load volatile ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @volatile_case(i64 %index) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  %result = call i64 @volatile_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @atomic_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load atomic ptr, ptr %slot monotonic, align 8
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @atomic_case(i64 %index) {
  %slot = alloca ptr, align 8
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  %result = call i64 @atomic_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @overlap_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @overlap_case(i64 %index) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  store i8 0, ptr %slot
  %result = call i64 @overlap_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @unknown_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @unknown_case(ptr %p) {
  %slot = alloca ptr
  store ptr %p, ptr %slot
  %result = call i64 @unknown_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @alias_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @alias_case(i64 %index, ptr %alias) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  store i8 0, ptr %alias
  %result = call i64 @alias_reader(ptr %slot)
  ret i64 %result
}

define i64 @positive_cfg(i64 %index, i1 %branch) {
entry:
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %field
  br i1 %branch, label %left, label %join
left:
  store i64 7, ptr %slot
  br label %join
join:
  %result = call i64 @read_tag(ptr %slot)
  ret i64 %result
}
define internal i64 @read_many(ptr nocapture %slot) noinline memory(argmem: read) {
  %field = getelementptr i8, ptr %slot, i64 8
  %p = load ptr, ptr %field
  %word = ptrtoint ptr %p to i64
  %one = and i64 %word, 1
  %two = and i64 %word, 3
  %three = and i64 %word, 7
  %b = shl i64 %two, 1
  %c = shl i64 %three, 4
  %ab = add i64 %one, %b
  %result = add i64 %ab, %c
  ret i64 %result
}
define i64 @positive_many(i64 %index, i1 %nullbase) {
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  %p = getelementptr i8, ptr @target, i64 %index
  %q = inttoptr i64 %index to ptr
  %selected = select i1 %nullbase, ptr %q, ptr %p
  store ptr %selected, ptr %field
  %result = call i64 @read_many(ptr %slot)
  ret i64 %result
}
define internal i64 @decode_low(ptr nocapture %slot) noinline memory(argmem: read) {
  %field = getelementptr i8, ptr %slot, i64 8
  %p = load ptr, ptr %field
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  %selected = icmp eq i64 %tag, 1
  %address = add i64 %word, -1
  %decoded = inttoptr i64 %address to ptr
  %view = select i1 %selected, ptr %decoded, ptr null
  %missing = icmp eq ptr %view, null
  br i1 %missing, label %absent, label %present
absent:
  ret i64 99
present:
  %byte = load i8, ptr %view
  %result = zext i8 %byte to i64
  ret i64 %result
}
define i64 @positive_decode(i64 %index) {
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  %tag = and i64 %index, 3
  %p = getelementptr i8, ptr @target, i64 %tag
  store ptr %p, ptr %field
  %result = call i64 @decode_low(ptr %slot)
  ret i64 %result
}
; Same tag, different higher offset: recovering @target would be incorrect.
define internal i64 @decode_high(ptr nocapture %slot) noinline memory(argmem: read) {
  %field = getelementptr i8, ptr %slot, i64 8
  %p = load ptr, ptr %field
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  %selected = icmp eq i64 %tag, 1
  %address = add i64 %word, -1
  %decoded = inttoptr i64 %address to ptr
  %view = select i1 %selected, ptr %decoded, ptr null
  %missing = icmp eq ptr %view, null
  br i1 %missing, label %absent, label %present
absent:
  ret i64 99
present:
  %byte = load i8, ptr %view
  %result = zext i8 %byte to i64
  ret i64 %result
}
define i64 @positive_decode_high(i64 %index) {
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  %tag = and i64 %index, 3
  %offset = add i64 %tag, 16
  %p = getelementptr i8, ptr @target, i64 %offset
  store ptr %p, ptr %field
  %result = call i64 @decode_high(ptr %slot)
  ret i64 %result
}
; Different source loads cannot share one reaching-store projection.
define internal i64 @two_fields_reader(ptr nocapture %slot) noinline memory(argmem: read) {
  %field = getelementptr i8, ptr %slot, i64 8
  %p = load ptr, ptr %slot
  %q = load ptr, ptr %field
  %a = ptrtoint ptr %p to i64
  %b = ptrtoint ptr %q to i64
  %one = and i64 %a, 1
  %two = and i64 %b, 3
  %result = add i64 %one, %two
  ret i64 %result
}
define i64 @two_fields_case(i64 %index) {
  %slot = alloca [2 x ptr], align 8
  %field = getelementptr i8, ptr %slot, i64 8
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  store ptr %p, ptr %field
  %result = call i64 @two_fields_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @divergent_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @divergent(i64 %index, i1 %branch) {
entry:
  %slot = alloca ptr
  br i1 %branch, label %left, label %right
left:
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  br label %join
right:
  store ptr null, ptr %slot
  br label %join
join:
  %result = call i64 @divergent_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @mixed_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @mixed_good(i64 %index) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  %result = call i64 @mixed_reader(ptr %slot)
  ret i64 %result
}
define i64 @mixed_bad(ptr %slot) {
  %result = call i64 @mixed_reader(ptr %slot)
  ret i64 %result
}
define internal i64 @cycle_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @cycle_case(i64 %index, i1 %again) {
entry:
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  br label %loop
loop:
  br i1 %again, label %loop, label %done
done:
  %result = call i64 @cycle_reader(ptr %slot)
  ret i64 %result
}

define internal i64 @bundled_reader(ptr nocapture %slot) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @bundled_case(i64 %index) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  %result = call i64 @bundled_reader(ptr %slot) [ "deopt"(i64 %index) ]
  ret i64 %result
}
define internal i64 @full_abi_reader(ptr nocapture %slot, i64 %a, i64 %b, i64 %c, i64 %d) memory(argmem: read) {
  %p = load ptr, ptr %slot
  %word = ptrtoint ptr %p to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @full_abi_case(i64 %index) {
  %slot = alloca ptr
  %p = getelementptr i8, ptr @target, i64 %index
  store ptr %p, ptr %slot
  %result = call i64 @full_abi_reader(ptr %slot, i64 0, i64 1, i64 2, i64 3)
  ret i64 %result
}
