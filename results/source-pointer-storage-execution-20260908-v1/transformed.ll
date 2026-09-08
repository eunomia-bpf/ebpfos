; ModuleID = '/tmp/source-pointer-storage-kvm-v4/input.ll'
source_filename = "/tmp/source-pointer-storage-kvm-v4/input.ll"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"

@a = internal global i64 11
@b = internal global i64 29
@slot = internal global ptr @a

define i64 @run(ptr %choice) {
  %bits = load volatile i64, ptr %choice, align 8
  %choose = icmp ne i64 %bits, 0
  %p = select i1 %choose, ptr @a, ptr @b
  store volatile ptr %p, ptr @slot, align 8
  %live = load volatile ptr, ptr @slot, align 8
  %ebpfos.storage.live.identity = icmp eq ptr %live, @a
  %ebpfos.storage.proved.object = select i1 %ebpfos.storage.live.identity, ptr @a, ptr @b
  %value = load i64, ptr %ebpfos.storage.proved.object, align 8
  ret i64 %value
}
