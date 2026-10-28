; RUN: %opt -load-pass-plugin=%x86_lower -passes=p-x86-lower,verify -S %s | %FileCheck %s
; Indirect calls require no marker or target enumeration in the production pass.
target triple = "x86_64-pc-linux-gnu"

; CHECK-LABEL: define i64 @field(
; CHECK-SAME: !ebpfos.verifier.scope ![[SCOPE:[0-9]+]]
; CHECK: %fn = load ptr, ptr %owner
; CHECK: %result = call i64 %fn(i64 %argument)
define i64 @field(ptr %owner, i64 %argument) {
  %fn = load ptr, ptr %owner
  %result = call i64 %fn(i64 %argument)
  ret i64 %result
}

; The verifier decides whether a producer supplies a field prototype.
; CHECK-LABEL: define i64 @parameter(
; CHECK-SAME: !ebpfos.verifier.scope ![[SCOPE]]
; CHECK: %result = call i64 %fn(i64 %argument)
define i64 @parameter(ptr %fn, i64 %argument) {
  %result = call i64 %fn(i64 %argument)
  ret i64 %result
}

; CHECK-LABEL: define i64 @helper() {
; CHECK: call i64 inttoptr (i64 5 to ptr)()
define i64 @helper() {
  %result = call i64 inttoptr (i64 5 to ptr)()
  ret i64 %result
}

; CHECK-LABEL: define i64 @direct() {
define i64 @direct() {
  %result = call i64 @helper()
  ret i64 %result
}

; CHECK: ![[SCOPE]] = !{!"C"}
