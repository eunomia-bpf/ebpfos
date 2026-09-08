; ModuleID = '/tmp/opencode/v68-pointer-storage-final/input.ll'
source_filename = "/tmp/opencode/v68-pointer-storage-final/input.ll"
target datalayout = "e-p:64:64-i64:64-n32:64-S128"

@slot = global ptr null, section ".data..percpu", align 8
@__ebpfos_percpu_pointer_root_slot = external global ptr, align 8

declare i64 @read_cpu(ptr) #0

declare void @write_cpu(ptr, i64) #1

define i64 @entry(ptr %first, ptr %second) {
  %first_bits = ptrtoint ptr %first to i64
  store volatile ptr %first, ptr @__ebpfos_percpu_pointer_root_slot, align 8
  %ebpfos.percpu.pointer = load volatile ptr, ptr @__ebpfos_percpu_pointer_root_slot, align 8
  %ebpfos.percpu.pointer.bits = ptrtoint ptr %ebpfos.percpu.pointer to i64
  %second_bits = ptrtoint ptr %second to i64
  store volatile ptr %second, ptr @__ebpfos_percpu_pointer_root_slot, align 8
  %ebpfos.percpu.pointer1 = load volatile ptr, ptr @__ebpfos_percpu_pointer_root_slot, align 8
  %ebpfos.percpu.pointer.bits2 = ptrtoint ptr %ebpfos.percpu.pointer1 to i64
  %first_ok = icmp eq i64 %ebpfos.percpu.pointer.bits, %first_bits
  %second_ok = icmp eq i64 %ebpfos.percpu.pointer.bits2, %second_bits
  %different = icmp ne i64 %ebpfos.percpu.pointer.bits, %ebpfos.percpu.pointer.bits2
  %both = and i1 %first_ok, %second_ok
  %ok = and i1 %both, %different
  %result = zext i1 %ok to i64
  ret i64 %result
}

attributes #0 = { "ebpfos.percpu.pointer.read"="volatile" }
attributes #1 = { "ebpfos.percpu.pointer.write"="volatile" }
