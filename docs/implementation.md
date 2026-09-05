# Implementation TODO

Last updated: 2026-09-05

This file is the ONE current TODO. Read it at every continuation and advance the
highest open outcome from actual raw KVM/test/commit evidence. Planning, docs,
ledgers and markers are not business progress. Keep the `ebpfos-linux` delta
minimal, use the pinned upstream Linux BPF verifier and x86_64 JIT, keep
post-handoff OS semantics canonical eBPF / verifier-proven KOperation, and allow
no native business-logic fallback.

## Live baseline (2026-09-05)

- Committed step (2026-09-05): the traversal projection is now SCC-based and
  control-flow only. It neutralizes only DFS feedback edges of strongly
  connected components that contain an LLVM-authenticated progress load, restores
  reachability by retargeting existing forward jumps, and never writes a
  register. The fabricated scalar retag that produced the old
  `R9 invalid mem access 'scalar'` rejection (`mov64 imm r9, 0` at insn 130805
  in
  `results/upstream-jit-busybox-compiler-20260904-terminal-unconditional-traversal-v44/`)
  is gone, and so is the irreducible-loop regression (`infinite loop detected at
  insn 130735` in the intermediate natural-loop candidate). Offline
  regeneration from the pinned load image passes: 1436 components, 143897
  instructions, 29 traversal projections, 0 retags, and every projected word is
  `JA` or `EXIT`. `python3 -m unittest discover -s
  tests/target-upstream-jit-request -p 'test_*.py'` gives 39/39.
- Latest real four-vCPU KVM gate
  `results/upstream-jit-busybox-compiler-20260905-scc-traversal-v48/` is
  `status=failed` with a new, later blocker: `BPF program is too large.
  Processed 1000001 insns (limit 1000000) total_states 11530`, `errno=28`
  (the old failures stopped at insn 130870 / `processed 23599 insns`). The
  verifier burns the budget inside `atomic_notifier_call_chain` (component entry
  insn 61126): its loop 61140..61156 advances the loop-carried pointer through
  the koperation call at 61153, whose return the log types as
  `R0=scalar(id=55924)`, so the walk has no verifier-provable bound and the
  `pointer_traversal_loops` relation
  `llvm-pointer-traversal-loop:atomic_notifier_call_chain:13:14:15:11:8+8/24`
  cannot be projected (no progress load exists in the emitted code).
  That run's request artifacts bind as
  `manifest sha256:3771ee95a09f2766c2cbf64f14102e4a62d90d34f5b9ec5897d24ebd8e4fedab`
  and `program.bpf.bin sha256:0cfab2ee61e9cf74ed200705219da612e44a456069affc6fd9e665a65d6477cd`.
- Remaining open compiler blocker, measured: 409 manifest-reachable components
  still contain at least one real cycle with no loop-family specialization
  record. The blocker class is therefore loop-termination provability for
  LLVM-unbounded walks and koperation-typed scalar pointer advances, not
  provenance retags.
- Supervisor: an idle, process-free workspace is resumed after 10 minutes
  (equality at the threshold counts), correct activity suppresses duplicates, a
  nonzero cloud assistant exit execs the configured local OpenCode immediately, and
  a fully exited chain is retried by the next eligible check once the previous
  attempt is ten minutes old (the interval is measured from the attempt, so
  noticing the exit never starts a new hold).

## Current TODO (outcome-level)

1. Close loop-termination provability so the upstream verifier accepts every
   manifest-reachable component. Oracle: the focused suite (39 tests) stays
   green, the generic source/LLVM pass plus KOperation backend carry the bound
   or pointer-return fact for each remaining cyclic component (no workload,
   function, or subsystem allowlists), and the real four-vCPU compiler gate
   `results/<run>/status.txt` reports `status=completed` with an artifact. The
   fabricated-retag and irreducible-loop parts of this blocker are closed; the
   walk-bound/pointer-advance part is not.
2. Successor image plus real four-vCPU KVM `/bin/busybox echo EBPFOS` PASS.
   Oracle: a fresh real four-vCPU successor run with guest UART `EBPFOS`,
   continued execution after `exit_group`, and the publication monitor
   `EBPFOS_SELFHOST_SUCCESSOR_BUSYBOX_ECHO_KVM_PASS` result supported by raw
   serial output and monitor samples in `results/<run>/busybox-oracle.json`.
   The upstream-JIT compiler gate emits `status=completed` and an artifact;
   that compiler-only result is not BusyBox success. Commit and push the
   workload evidence and artifacts.
3. `cat /hello` through the successor file path. Oracle: same-class raw KVM run
   whose guest output contains the `/hello` contents; committed evidence.
4. `busybox sh -c 'echo EBPFOS; cat /hello'`. Oracle: same-class raw KVM run
   producing both outputs from one successor-launched `sh`; committed evidence.

Only after item 4 should the next milestone (virtio block/network, then
DMA/IOMMU) be planned here.

## Historical evidence (superseded)

The following dated state is retained as history only. The tmpfs/per-inode hook
frontier listed here is superseded by the current AGENTS.md and user direction:
no per-subsystem manual hooks, hook count is not ownership, and the delivery
order is nolibc continuity, then successor BusyBox `echo`, then `cat /hello`,
then `sh`, then virtio/DMA.

### 2026-08-15 status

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

What existed then: transactional raw eBPF dispatch, five typed `struct_ops`
registries, and call sites in syscall entry, VFS lookup/readdir, memory reclaim,
block submission, network receive/transmit, and driver lifecycle, plus separate
`sched_ext`, BPF LSM and TCP congestion-control integrations. The inherited
graph was a flat global slot table and the CELL path a single custom object with
native C state encoding, so neither could transfer a live Linux file, socket,
task, address space or device queue.

Canonical commands then and now:

```sh
git submodule update --init --depth 1
make kvm-test
```

Superseded frontier (historical, do not resume): a stable per-inode SRCU route,
split tmpfs `read_iter`/`write_iter` routed wrappers, map-backed eBPF tmpfs V1/V2
providers, and stock BusyBox on four KVM vCPUs with a history checker and zero
entries into retired tmpfs read/write bodies.
