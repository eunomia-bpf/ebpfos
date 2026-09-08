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
declare i32 @kernel_execve(ptr, ptr, ptr)
declare ptr @vfs_kern_mount(ptr, i32, ptr, ptr)
declare void @set_fs_root(ptr, ptr)
declare void @set_fs_pwd(ptr, ptr)
declare ptr @unpack_to_rootfs(ptr, i64)
declare void @flush_delayed_fput()
declare void @task_work_run()
declare i32 @init_elf_binfmt()
declare void @pcpu_setup_first_chunk(ptr, ptr)
declare void @sched_init()

@init_fs = external global [56 x i8]
@rootfs_fs_type = external global [64 x i8]
@__ebpfos_successor_initramfs_data = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_initramfs_bytes = global i64 0,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_pcpu_info_object = external global [4096 x i8],
    section ".ebpfos.runtime-object.successor-pcpu-allocation-info"
; A zero-length external array declares a runtime-sized allocation.
@__ebpfos_successor_pcpu_arena_object = external global [0 x i8],
    section ".ebpfos.runtime-object.successor-dynamic-percpu-arena"

@__ebpfos_successor_pcpu_alloc_info = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_pcpu_base = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_user_task_flags = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_user_task_flags_value = global i32 0,
    section ".data.ebpfos.exec-adapter", align 4
@__ebpfos_successor_preempt_count = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_preempt_enabled_value = global i32 0,
    section ".data.ebpfos.exec-adapter", align 4
@__ebpfos_successor_rootfs_name = private constant [7 x i8]
    c"rootfs\00", align 1

@__ebpfos_successor_launch_path = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_launch_argv = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8
@__ebpfos_successor_launch_envp = global ptr null,
    section ".data.ebpfos.exec-adapter", align 8

; Instantiate the successor root through the compiled rootfs mount and
; initramfs unpack paths.  Pathname/VFS/ELF/task/MM semantics stay in the
; componentized Linux closure; this component only sequences its typed boot
; inputs and launch signature.
define dso_local i32 @__ebpfos_successor_linux_busybox_echo_launch()
    local_unnamed_addr nounwind section ".text.ebpfos.exec-adapter" {
entry:
  %root_path = alloca { ptr, ptr }, align 8
  %pcpu_info = getelementptr i8, ptr @__ebpfos_successor_pcpu_info_object, i64 0
  %pcpu_base = getelementptr i8, ptr @__ebpfos_successor_pcpu_arena_object, i64 0
  %pcpu_info_missing = icmp eq ptr %pcpu_info, null
  %pcpu_base_missing = icmp eq ptr %pcpu_base, null
  %pcpu_invalid = or i1 %pcpu_info_missing, %pcpu_base_missing
  br i1 %pcpu_invalid, label %invalid, label %pcpu_bootstrap

pcpu_bootstrap:
  call void @pcpu_setup_first_chunk(ptr nonnull %pcpu_info,
      ptr nonnull %pcpu_base)
  ; Restore the generic compiled scheduler root before VFS allocation.  This
  ; is the tinyconfig source initializer (including hashed wait queues), not
  ; a workload-specific replacement or native hook.
  call void @sched_init()
  ; sched_init deliberately leaves the boot idle context preempt-disabled.
  ; This launch continues in that same compiled task instead of forking the
  ; native kernel_init thread, so complete the equivalent generic task-context
  ; transition using generated x86 preempt ABI state.
  %preempt_count = load ptr, ptr @__ebpfos_successor_preempt_count, align 8
  %preempt_count_missing = icmp eq ptr %preempt_count, null
  br i1 %preempt_count_missing, label %invalid, label %task_context

task_context:
  %preempt_enabled = load i32,
      ptr @__ebpfos_successor_preempt_enabled_value, align 4
  store i32 %preempt_enabled, ptr %preempt_count, align 4
  ; sched_init establishes the boot idle task and therefore restores its
  ; PF_KTHREAD/PF_NO_SETAFFINITY flags.  Reapply the generated user-mode init
  ; transition derived from task_struct DWARF and Linux's user_mode_thread
  ; creation semantics before entering the compiled exec path.
  %task_flags = load ptr, ptr @__ebpfos_successor_user_task_flags, align 8
  %task_flags_missing = icmp eq ptr %task_flags, null
  br i1 %task_flags_missing, label %invalid, label %user_task

user_task:
  %task_flags_value = load i32,
      ptr @__ebpfos_successor_user_task_flags_value, align 4
  store i32 %task_flags_value, ptr %task_flags, align 4
  %root_mount = call ptr @vfs_kern_mount(
      ptr nonnull @rootfs_fs_type, i32 0,
      ptr nonnull @__ebpfos_successor_rootfs_name, ptr null)
  %root_mount_value = ptrtoint ptr %root_mount to i64
  %mount_failed = icmp uge i64 %root_mount_value, -4095
  br i1 %mount_failed, label %mount_error, label %bind_root

bind_root:
  %root_dentry = load ptr, ptr %root_mount, align 8
  %root_missing = icmp eq ptr %root_dentry, null
  br i1 %root_missing, label %invalid, label %unpack

unpack:
  %root_path_mount = getelementptr inbounds { ptr, ptr }, ptr %root_path,
      i32 0, i32 0
  %root_path_dentry = getelementptr inbounds { ptr, ptr }, ptr %root_path,
      i32 0, i32 1
  store ptr %root_mount, ptr %root_path_mount, align 8
  store ptr %root_dentry, ptr %root_path_dentry, align 8
  call void @set_fs_root(ptr nonnull @init_fs, ptr nonnull %root_path)
  call void @set_fs_pwd(ptr nonnull @init_fs, ptr nonnull %root_path)
  %archive = load ptr, ptr @__ebpfos_successor_initramfs_data, align 8
  %archive_bytes = load i64, ptr @__ebpfos_successor_initramfs_bytes, align 8
  %archive_missing = icmp eq ptr %archive, null
  %archive_empty = icmp eq i64 %archive_bytes, 0
  %archive_invalid = or i1 %archive_missing, %archive_empty
  br i1 %archive_invalid, label %invalid, label %populate

populate:
  %unpack_error = call ptr @unpack_to_rootfs(ptr nonnull %archive,
      i64 %archive_bytes)
  %unpack_failed = icmp ne ptr %unpack_error, null
  br i1 %unpack_failed, label %invalid, label %finish_unpack

finish_unpack:
  ; Match upstream init_flush_fput(): initramfs writers must be fully closed
  ; before deny_write_access() admits the same inode for exec.
  call void @flush_delayed_fput()
  call void @task_work_run()
  ; Execute the canonical Kbuild .initcall1.init registration component for
  ; the compiled ELF loader before using the compiled binary-handler list.
  ; Both registration and load semantics stay in the tinyconfig BPF closure.
  %elf_init_status = call i32 @init_elf_binfmt()
  %elf_init_failed = icmp ne i32 %elf_init_status, 0
  br i1 %elf_init_failed, label %elf_init_error, label %launch

launch:
  %launch_path = load ptr, ptr @__ebpfos_successor_launch_path, align 8
  %launch_argv = load ptr, ptr @__ebpfos_successor_launch_argv, align 8
  %launch_envp = load ptr, ptr @__ebpfos_successor_launch_envp, align 8
  %launch_path_missing = icmp eq ptr %launch_path, null
  %launch_argv_missing = icmp eq ptr %launch_argv, null
  %launch_envp_missing = icmp eq ptr %launch_envp, null
  %launch_vector_missing = or i1 %launch_path_missing, %launch_argv_missing
  %launch_input_missing = or i1 %launch_vector_missing, %launch_envp_missing
  br i1 %launch_input_missing, label %invalid, label %exec

exec:
  %status = call i32 @kernel_execve(
      ptr nonnull %launch_path, ptr nonnull %launch_argv,
      ptr nonnull %launch_envp)
  ret i32 %status

mount_error:
  %mount_status = trunc i64 %root_mount_value to i32
  ret i32 %mount_status

elf_init_error:
  ret i32 %elf_init_status

invalid:
  ret i32 -22
}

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
