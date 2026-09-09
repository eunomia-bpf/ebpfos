---
name: ebpfos-milestone-delivery
description: Deliver load-bearing eBPFOS implementation milestones through batched incremental development and one authoritative KVM gate. Use for eBPFOS componentization, runtime, handoff, successor execution, rollback, application continuity, donor retirement, and related kernel or userspace implementation work.
---

# eBPFOS Milestone Delivery

1. Select one load-bearing product milestone that removes a demonstrated
   blocker. Define success by executable behavior, not artifact counts or
   identity markers.
2. Preserve unrelated dirty work and failed evidence. Use incremental artifacts
   and focused tests while iterating. Once a coherent change closes the observed
   blocker, commit and push it immediately; keep failed experiments and
   temporary diagnostics uncommitted.
3. Do not add one-shot preflights, proof-only slices, evidence-only commits, or
   a full authoritative rebuild per micro-step. Keep fail-closed checks
   proportional and tied to the implementation path.
4. When the whole workload milestone is ready, run its one clean authoritative
   source-to-real-4-vCPU-KVM gate and preserve the raw output.
5. Change and push the kernel first only for an irreducible generic privileged
   or root substrate. Otherwise keep the step in the parent and do not create a
   kernel commit.
6. Immediately continue with the next useful authorized step. Prefer available
   local OpenCode execution, but assistant may implement and verify directly when
   local models are unavailable or cannot progress. Preserve genuine active
   source work and use independent work or review to avoid competing writers.
   A report of incomplete work is not completion; recover unjustified stops
   without adding penalties, helpers or gates. Recent progress does not justify
   ending an active task while useful work is unowned; the unattended ten-minute
   threshold is not a waiting rule. Preserve actual authorization boundaries
   and evidence of real blockers.
7. Dirty files alone do not stop development or owned commits: preserve unrelated
   changes and stage explicit verified paths. Reuse applicable validation;
   repeat checks only for changed inputs, failures or unresolved concerns.
   Instruction-only repairs need instruction validation, not a fresh KVM gate.

When an OpenCode worker is intended to outlive the supervisor command, give it
an independent process session and file-backed output with detached stdin.
A tool's temporary command-session ID is not evidence of durable execution.
Retain the existing OpenCode session and raw event path when recovering a worker
that disappears without a completion result. Distinguish verified survival past
command exit from unobserved survival across supervisor turns; add no runner or
scheduler for this launch plumbing.

## eBPFOS Product Constraints

- Minimize the upstream `ebpfos-linux` submodule delta. Put source/LLVM
  componentization, manifests, generated roots, admission, orchestration, and
  workload code in the parent or generated artifacts, including ordinary state
  initialization, portal ABI classification, resource caching, allocator
  layout, and root tables. Linux changes must be the
  smallest general policy-free execution or privileged-effect substrate that
  cannot live elsewhere, with no workload/syscall/subsystem/vector/device/driver
  special case; reuse upstream interfaces/generated tables and delete obsolete
  experimental hooks.
- Treat ordinary expansion as Kconfig/source input to the generic LLVM
  componentizer and KOperation backend. Fail closed on unsupported semantics,
  then extend the generic toolchain once; never add a workload/subsystem Linux
  special case or manual hook.
- Require LLVM-produced sidecars to carry object identity, bounds, mutability,
  and pointer provenance across calls, returns, stack copies, and object
  copies. Writable pointers must descend from an admitted successor arena/map
  root; `bpf_rdonly_cast` stays read-only. Python only authenticates/packages
  these facts and must not guess a pointer or retag a scalar. Fail compilation
  when uniqueness, bounds, or write authority is unproved. Prefer upstream BPF
  arenas and verifier-aware graph/iterator contracts when semantics match, and
  never reinterpret an arbitrary Linux list/tree without proof.
- For a non-returning effect, use a generic verifier terminal-call flag that
  removes only that verified call's fall-through edge. Keep ordinary infinite
  loops rejected; bind the call to a distinct admitted KOperation/portal,
  root-only terminal capability, and exact emitted bytes; reject active locks,
  RCU/preemption/IRQ critical sections, and unreleased references. Do not use a
  symbol-name/workload allowlist, verifier bypass, or mark a shared
  fall-through operation terminal.
- Permit full native Linux only as the pre-handoff donor. Post-handoff semantics
  must be canonical eBPF or verifier-proven/hash-bound KOperation; allow native
  instructions only in the generated policy-free executor and verified emits.
  Never use donor policy fallback or manual kprobe/ftrace/static-call/root hooks.
- Workload order is: Linux-tree nolibc continuity (`getpid`,
  `write("EBPFOS_ALIVE")`, UART, IRQ, user counter, donor app-page
  poison/unmap/reclaim); successor-launched `/bin/busybox echo EBPFOS` via owned
  initramfs/VFS/exec/MM/write/exit_group; BusyBox `sh -c 'echo EBPFOS; cat
  /hello'`; then virtio block/network/DMA/IOMMU. Do not gate the first workload
  on clock/tk_core or broad timekeeping.
- Keep the already-pushed different-digest replacement/rollback result as
  regression evidence, not a repeated workload gate. Continue after each
  kernel-first then parent push toward all 34 roles and hardware roots with
  `unknown=0`, `native_fallback=0`, and `donor_references=0`.
- Never build a project-specific BPF verifier, interpreter, JIT, or runtime code
  cache. Freeze manifest-reachable artifacts produced before handoff by the
  pinned upstream Linux verifier/x86_64 JIT and admit exact component, ABI,
  root/portal, CPU-feature, compiler-build, and emitted-byte identities. Route
  later compilation only through a generated metered portal to an isolated
  donor compiler service, re-admit before publication, label that phase
  donor-assisted/`zero-donor=false`, and keep business data paths out of donor
  kernel code. Reach donor retirement by source/LLVM-first componentization of
  the upstream verifier/JIT implementation, not a handwritten substitute.
