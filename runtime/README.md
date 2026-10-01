# L1 control runtime

`include/ebpfos_runtime.h` is the userspace control API. Register a stable
object handle and contract ID, then supply a package with 1..N prepared BPF
program FDs to `ebpfos_runtime_replace`. The caller retains each package and
its FDs while that package is current, and joins its own callers before
destroying the runtime. The runtime's registry is a control
plane mirror; it does not dispatch live kernel calls.

Replacement blocks diagnostic calls, waits for them to finish, admits the
whole package, asks the kernel object gate to quiesce and drain live calls,
exports one opaque state chunk from the old provider, checks
its 32-byte contract schema hash, imports it into the candidate, and invokes
the `publish` callback for the kernel compare-and-publish. An admission,
migration, or publication error leaves the old package current. The
`abort_import` callback discards a partial candidate state on either import
or publication failure. The `resume` callback reopens the live call gate on
either outcome. A successful kernel publication is the cutover point;
the kernel retains old binding references until old-epoch calls finish.

`ebpfos_runtime_kernel_quiesce` and `ebpfos_runtime_kernel_resume` are the
default ioctl adapters for a published executor-root handle. The control FD
owns one quiesced handle; closing it aborts the gate and reopens old-epoch
calls. `ebpfosctl gate-run <handle> <expected-epoch> <command> [args...]`
holds that gate while a migration command runs, then resumes calls. A failed
command leaves the old epoch published if it did not itself publish a package.

The callbacks are adapters to existing substrate, not alternative security
checks. `admit` must check every FD's actual verifier/admission identity and
authority. `publish` must submit all admitted members as one kernel root
bundle. See `cmd/ebpfos-elf.h` for the existing prepared-set transaction and
`tests/component-call-execution` for seal and publish examples. A callback
must not reenter the same runtime object; a failed `quiesce` must reopen any
gate it partially closed. `ebpfos_runtime_call` is only a
diagnostic entry and must not be used to route a live OS object.

## Kernel dispatch boundary for E3

The current kernel root stores an immutable bundle keyed by `object_id`, with
roles inside it. A BPF meta caller with a sealed import manifest fills
`struct ebpfos_executor_call` with the object's stable `object_id`, role,
method and context, then calls `bpf_ebpfos_executor_root_call`. The kernel
looks up the binding under RCU, pins it for the entire invocation, validates
the import, runs the provider, and reports `observed_epoch`. Publication
swaps one bundle pointer and retires removed bindings atomically. Old calls
holding binding references drain; a post-retirement entry is rejected and
retried against the new bundle. See `kernel/kernel/ebpfos/executor_root.c`.

E3's pipe `file_operations` boundary is native kernel C, so it needs a kernel
dispatch entry that accepts a stable handle, role, method and typed frame and
uses the same lookup, invocation pin, and retirement rules. The existing
`bpf_ebpfos_executor_root_call` is restricted to admitted BPF meta callers;
native file operations cannot call that kfunc as an ordinary C function.
The current root also has one global active slot, so it cannot hold many
simultaneous object handles. Both gaps require lane K coordination before
E3 can make a real pipe operation use this runtime. The exact request is in
`STATUS.md`.

State export of a live object additionally needs a kernel-side acquisition
gate. The retained `component_graph.c` transaction already provides engage,
wait-drained, refresh, commit and abort primitives; E3 should reuse that
gate around its state snapshot and import. The userspace diagnostic gate in
this library cannot quiesce file operations in the kernel.

The initial Linux-to-component replacement also quiesces the object before
publication. Its `export_state` hook receives a null old package and must
export the donor Linux object's state through the kernel gate.
