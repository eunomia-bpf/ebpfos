; ModuleID = '/tmp/opencode/v70-stack-copy-execution/input.ll'
source_filename = "/tmp/opencode/v70-stack-copy-execution/input.ll"
target datalayout = "e-p:64:64-i64:64-n32:64-S128"

%box = type { ptr, i64, ptr }

@slot = global ptr null, section ".data..percpu", align 8
@__ebpfos_percpu_pointer_root_slot = external global ptr, align 8

declare i64 @read_cpu(ptr) #0

declare void @write_cpu(ptr, i64) #1

declare void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr, ptr, i64, i1)

define i64 @entry(ptr %first, ptr %second) {
  %source = alloca %box, align 8
  %destination = alloca %box, align 8
  %source_number = getelementptr %box, ptr %source, i64 0, i32 1
  %source_second = getelementptr %box, ptr %source, i64 0, i32 2
  store volatile ptr %first, ptr %source, align 8
  store volatile i64 123, ptr %source_number, align 8
  store volatile ptr %second, ptr %source_second, align 8
  store volatile i64 41, ptr %first, align 8
  store volatile i64 73, ptr %second, align 8
  call void @llvm.memcpy.p0.p0.i64(ptr align 8 dereferenceable(24) %destination, ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  %destination_number = getelementptr %box, ptr %destination, i64 0, i32 1
  %destination_second = getelementptr %box, ptr %destination, i64 0, i32 2
  %copied_first = load volatile ptr, ptr %destination, align 8
  %copied_second = load volatile ptr, ptr %destination_second, align 8
  %copied_number = load volatile i64, ptr %destination_number, align 8
  %first_value = load volatile i64, ptr %copied_first, align 8
  %second_value = load volatile i64, ptr %copied_second, align 8
  %copy_first_ok = icmp eq i64 %first_value, 41
  %copy_second_ok = icmp eq i64 %second_value, 73
  %copy_number_ok = icmp eq i64 %copied_number, 123
  %copy_pointers_ok = and i1 %copy_first_ok, %copy_second_ok
  %copy_ok = and i1 %copy_pointers_ok, %copy_number_ok
  store volatile i64 0, ptr %first, align 8
  store volatile i64 0, ptr %second, align 8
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
  %all_ok = and i1 %ok, %copy_ok
  %result = zext i1 %all_ok to i64
  ret i64 %result
}

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: readwrite)
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i64, i1 immarg) #2

attributes #0 = { "ebpfos.percpu.pointer.read"="volatile" }
attributes #1 = { "ebpfos.percpu.pointer.write"="volatile" }
attributes #2 = { nocallback nofree nounwind willreturn memory(argmem: readwrite) }
