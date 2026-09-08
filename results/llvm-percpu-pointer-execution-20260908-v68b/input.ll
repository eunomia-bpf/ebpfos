target datalayout = "e-p:64:64-i64:64-n32:64-S128"
@slot = global ptr null, section ".data..percpu", align 8
declare i64 @read_cpu(ptr) "ebpfos.percpu.pointer.read"="volatile"
declare void @write_cpu(ptr, i64) "ebpfos.percpu.pointer.write"="volatile"
define i64 @entry(ptr %first, ptr %second) {
  %first_bits = ptrtoint ptr %first to i64
  call void @write_cpu(ptr @slot, i64 %first_bits)
  %a = call i64 @read_cpu(ptr @slot)
  %second_bits = ptrtoint ptr %second to i64
  call void @write_cpu(ptr @slot, i64 %second_bits)
  %b = call i64 @read_cpu(ptr @slot)
  %first_ok = icmp eq i64 %a, %first_bits
  %second_ok = icmp eq i64 %b, %second_bits
  %different = icmp ne i64 %a, %b
  %both = and i1 %first_ok, %second_ok
  %ok = and i1 %both, %different
  %result = zext i1 %ok to i64
  ret i64 %result
}
