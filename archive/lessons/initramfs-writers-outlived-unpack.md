# Returning from initramfs unpack did not finish file release

Unpacking executable bytes into rootfs does not necessarily complete release of their writer files. Linux defers final file cleanup, and exec can refuse an inode still open for writing. The September script-registration patch removed the adapter's release calls; a later repair restored them before exec. [Removal](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3), [restoration](https://github.com/eunomia-bpf/ebpfos/commit/d3e87fe37c62c82febcaf2e03c58df674ad88ccb).

## What happened

On 2026-09-20 the complete [32e4b972 patch](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3) added script registration but also deleted calls to `flush_delayed_fput()` and `task_work_run()` after `unpack_to_rootfs()`. Their declarations remained in the [whole adapter](https://github.com/eunomia-bpf/ebpfos/blob/32e4b9720d9114569b12b582e4c9f2b52a2c28d3/tools/component-gen/target-successor-linux-console-adapter.ll). The new host assertion checked the two format registrations, not these cleanup calls. On 2026-09-23 [d3e87fe3](https://github.com/eunomia-bpf/ebpfos/commit/d3e87fe37c62c82febcaf2e03c58df674ad88ccb) restored both calls in `finish_unpack` before handler registration and exec. Its full patch also repairs unrelated BPF padding; it has no fixture, raw run path or KVM rerun for file release. No specific failed exec is recovered here.

The pinned [whole init helper header](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/init/do_mounts.h) defines `init_flush_fput()` as these two calls. [Initramfs source](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/init/initramfs.c) invokes it after population. The inspected [file-release implementation](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/fs/file_table.c) queues final cleanup in task work or delayed work and explicitly documents boot's need to finish initramfs writer releases before exec. **Source inference:** omitted cleanup can leave a positive inode writer count; [deny_write_access()](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/include/linux/fs.h) then returns `-ETXTBSY`. This describes a possible retained-source path, not an executed error.

## Root cause

Inference from the [two patches](https://github.com/eunomia-bpf/ebpfos/commit/d3e87fe37c62c82febcaf2e03c58df674ad88ccb): the adapter's boot sequence lost an asynchronous completion dependency while another required initialization was added. Returning from unpack, having the executable bytes and retaining cleanup declarations did not establish that its final file release ran. The exact reason those calls were deleted is not recorded by the September 20 body.

## Options and trade-offs

Preserving Linux's two release steps keeps its task-work/delayed-work behavior and adds their real compiled closure. Waiting an arbitrary time is simpler but does not establish that this task's work ran. Forcing synchronous release globally may avoid the delay but changes Linux scheduling/locking assumptions; the pinned file-table source cautions against blindly converting these calls. Compiling the actual boot ordering costs more analysis and fits today's source-fidelity requirement. Cleanup execution and stock admission need real linked programs; neither source restoration nor host archive execution measures boot success or performance. [Linux contracts](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/fs/file_table.c), [Design P4 and Bootstrap](../../docs/design.md).

## Decision and rule location

The historical adapter restored both cleanup calls before exec, fixing the inspected sequence in source. Its actual execution and exact historical failure remain **open** in this evidence. [Design Compilation/Bootstrap](../../docs/design.md) owns the full initialization and asynchronous-work closure; [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) keeps source corrections distinct from KVM results. This does not propose retaining the retired donor adapter.

## Notice it early

When reviewing a boot-sequence change, compare all removed effectful calls as well as the newly added feature. Track final file release through both task work and delayed work before executing an unpacked inode. A proposed negative control should leave a writer's final release pending and observe the actual exec result; this audit ran none. [Source ordering and restoration](https://github.com/eunomia-bpf/ebpfos/commit/d3e87fe37c62c82febcaf2e03c58df674ad88ccb).
