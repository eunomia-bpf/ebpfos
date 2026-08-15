# Implementation Status

Last updated: 2026-08-15

## Current artifact

- Private superproject: `eunomia-bpf/ebpfos`, `main`.
- Public Linux fork: `eunomia-bpf/ebpfos-linux`, branch
  `ebpfos/v7.1.8`, based on Linux commit
  `25c76bea853d0db65b51fb4697a47cbfd9e35e76`.
- Patched kernel commit:
  `308744ade689b45c526e366a884706a217c1c9ed`.
- The superproject pins that commit as the `kernel` submodule.
- A full `bzImage` and BTF-enabled `vmlinux` build completed locally from the
  patched fork.
- A local KVM guest completed the bootstrap syscall, VFS, and native-component
  graph checks. The raw run is preserved under
  `results/bootstrap-kvm-20260815T020800Z/`.
- A bounded per-object CELL runtime now provides stable capability FDs,
  capability attenuation, epoch replacement, snapshot plus ordered deltas,
  bounded audit/history rings, and a one-generation forward-rollback path.
  It is a nucleus dependency slice, not a Linux-subsystem replacement.
- Fresh KVM run
  `results/cell-runtime-hardened-preflight-20260815T100259Z/` rebuilt the
  runtime and completed on two KVM vCPUs with 1,026 audited calls, 513 writes,
  three provider cutovers, and one fresh-epoch rollback. Both source trees were
  intentionally dirty during this pre-commit validation; a clean-tree handoff
  run is still required after the superproject pins the kernel commit.
- `formal/EpochReplace.tla` has been exhaustively checked in its declared
  finite configuration: TLC explored 2,772 distinct states and found no error
  in ten invariants or the abstract counter refinement property.

## What exists

The kernel has transactional raw eBPF dispatch, five typed `struct_ops`
registries, and call sites in syscall entry, VFS lookup/readdir, memory reclaim,
block submission, network receive/transmit, and driver lifecycle. Separate
native integrations cover `sched_ext`, BPF LSM, and TCP congestion control.

## What does not yet exist

The inherited graph is a flat global slot table and the new CELL path is a
single custom object. CELL state encoding, transition validation, and commit
remain native C, so its eBPF programs are pure transition callbacks rather than
complete providers. Neither mechanism can yet transfer an already-live Linux
file, socket, task, address space, or device queue. This is the bootstrap
nucleus, not whole-subsystem replacement.

## Canonical commands

```sh
git submodule update --init --depth 1
make kvm-test
```

Normal builds consume the committed kernel submodule. The old source rewriters
and duplicated overlay have been removed; the kernel fork is the only source of
the Linux patch.

## Immediate implementation frontier

1. Add a stable per-inode SRCU route binding without changing an already-open
   `struct file` or its `f_op` lifetime.
2. Split tmpfs `read_iter`/`write_iter` into routed wrappers and native bodies,
   so direct AIO/io_uring callers cannot bypass the route; explicitly gate all
   other managed-inode data and size paths.
3. Move append-only tmpfs state and semantics into map-backed eBPF V1 and V2
   providers using provider-owned export/import methods and concurrent deltas.
4. Run stock BusyBox on four KVM vCPUs and require an independent history
   checker plus zero entries into the retired tmpfs read/write bodies.
