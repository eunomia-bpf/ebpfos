; SPDX-License-Identifier: MIT
; LLVM-first ABI adapter between Linux file_operations.write and the selected
; tinyconfig early-console component.  All output semantics remain in the
; compiled Linux early_serial8250_write component and its KOperation leaves.

target triple = "bpf"

@__ebpfos_successor_stdio_file = global [4096 x i8] zeroinitializer,
    section ".bss.ebpfos.stdio-file", align 4096
@__ebpfos_successor_stdio_fops = global [4096 x i8] zeroinitializer,
    section ".bss.ebpfos.stdio-fops", align 4096
@__ebpfos_successor_stdio_inode = global [4096 x i8] zeroinitializer,
    section ".bss.ebpfos.stdio-inode", align 4096
@__ebpfos_successor_early_console = global [4096 x i8] zeroinitializer,
    section ".bss.ebpfos.early-console", align 4096
@__ebpfos_successor_earlycon_device = global [4096 x i8] zeroinitializer,
    section ".bss.ebpfos.earlycon-device", align 4096

declare void @early_serial8250_write(ptr, ptr, i32)
declare i64 @_copy_from_user(ptr, ptr, i64)

define dso_local i64 @__ebpfos_successor_linux_console_file_write(
    ptr nocapture readnone %file, ptr nocapture readonly %buffer,
    i64 %count, ptr nocapture readnone %position) local_unnamed_addr nounwind
    section ".text.ebpfos.console-adapter" {
entry:
  %local = alloca [128 x i8], align 8
  %bounded = icmp ule i64 %count, 128
  br i1 %bounded, label %copy, label %invalid

copy:
  %remaining = call i64 @_copy_from_user(
      ptr nonnull %local, ptr %buffer, i64 %count)
  %copied = icmp eq i64 %remaining, 0
  br i1 %copied, label %emit, label %fault

emit:
  %count32 = trunc i64 %count to i32
  call void @early_serial8250_write(
      ptr nonnull @__ebpfos_successor_early_console, ptr nonnull %local,
      i32 %count32)
  ret i64 %count

invalid:
  ret i64 -22

fault:
  ret i64 -14
}
