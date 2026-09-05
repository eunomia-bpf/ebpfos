# Implementation TODO

Last updated: 2026-09-05

This file is the ONE current TODO. Read it at every continuation and advance the
highest open outcome from actual raw KVM/test/commit evidence. Planning, docs,
ledgers and markers are not business progress. Keep the `ebpfos-linux` delta
minimal, use the pinned upstream Linux BPF verifier and x86_64 JIT, keep
post-handoff OS semantics canonical eBPF / verifier-proven KOperation, and allow
no native business-logic fallback.

## Live baseline (2026-09-05)

- Latest real four-vCPU KVM gate
  `results/upstream-jit-busybox-compiler-20260904-terminal-unconditional-traversal-v44/`
  is `status=failed`: the upstream verifier rejects insn 130870
  `(61) r1 = *(u32 *)(r9 +8)` with `R9 invalid mem access 'scalar'` (R9 comes
  from `r9 = *(u64 *)(r10 -64)` at insn 130864, i.e. a stack-cursor offset that
  lost pointer provenance).
- The two dirty files `tools/component-gen/target_upstream_jit_request.py` and
  `tests/target-upstream-jit-request/test_pointer_provenance.py` are a candidate
  answer, not a pass: `python3 -m unittest discover -s
  tests/target-upstream-jit-request -p 'test_*.py'` gives 38/39 with
  `test_stack_cursor_loop_offset_rejects_scalar_retag_fixes` red (an
  authenticated loaded-scalar retag projection is still emitted). The later GLM
  session log reported the same 38/39 with one red provenance regression. The
  retained log is `/workspaces/.agent-state/ebpfos-supervisor/opencode/
  glm-1788571509.log` (join the wrapped path).
- Supervisor: an idle, process-free workspace is resumed after 10 minutes
  (equality at the threshold counts), correct activity suppresses duplicates, a
  nonzero cloud assistant exit execs the configured local OpenCode immediately, and
  a fully exited chain is retried by the next eligible check once the previous
  attempt is ten minutes old (the interval is measured from the attempt, so
  noticing the exit never starts a new hold).

## Current TODO (outcome-level)

1. Reconcile the compiler/provenance blocker. Oracle: the focused command above
   passes the full focused suite (currently 39 tests), the cursor fact is
   carried generically by the source/LLVM path, and verifier projection versus
   executed semantics is accounted for. The resolution is committed and pushed on
   `origin/main`. Evidence: the focused unittest output plus the parent commit.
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
