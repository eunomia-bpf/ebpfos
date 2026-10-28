# Current implementation work

Decisions are in [design/README.md](design/README.md) and [../formal/design.md](../formal/design.md). Rules are in [../AGENTS.md](../AGENTS.md).

This file is the schedule. An item is done when three things hold:
- it is merged on main;
- `make test` passes;
- it works in a KVM run.

Progress is measured by items done, not by function counts (operator, 2026-10-28).

## What exists

- **Compiler.** The compiler builds the whole image from unmodified source through one driver. A function that cannot be lowered stays native as a whole.
- **Verifier.** Its rules include the typed-pointer store, kfunc-style argument contracts and raised budgets. The protocol-loop rule (option E) is implemented but is not yet the default.
- **Entry links.** The kernel journal patches function entries in place, with generations, multi-function transactions, rollback and stack-checked retirement.
- **Binding.** Binding works per task (through the syscall table) and per object (at open).
- **Native versions.** Native versions are built from source and relinked live, including syscall entry, page fault, `__switch_to` and virtio-blk.
- **Components.** The component command packages entry programs with their members. It checks callback selection and link-time compatibility. Disjoint table bindings compose.
- **Formal.** The Lean development has the core consistency results and a plugin-host instance, and the paper is started.
- **Tooling.** There is one evaluation command, a KVM guest package, and the pytest and lit tests.

## Schedule

| # | Item | Lane | Target |
|---|---|---|---|
| C1 | Per-CPU `%gs` rule in the production compiler: existing KOperation, then inlined `bpf_this_cpu_ptr`, then the whole function stays native | P | 10-29 |
| C2 | Indirect calls as callx: LLVM emits callx, the verifier types the call by the field's BTF prototype at load time, the JIT emits a native indirect call | P | 10-29 |
| C3 | Frames over 512 bytes in LLVM, the JIT and the verifier | P | 10-31 |
| C4 | x86 calling convention: a sixth argument, and aggregates by value | P | 10-31 |
| C5 | Remaining compile-failure classes, largest first, one generic rule each | P | 11-03 |
| L1 | Entry-replacement bpf_link (create over BTF IDs, update, detach, pin) and the native program type, on the journal; the ioctl interface is removed | V | 10-29 |
| L2 | Minimal components for the whole image: one function each, with inline holders, `noinstr` functions and functions without a patchable entry joining the component they are attached to; one BPF object per component and one program per entry | V | 10-31 |
| L3 | Cgroup attachment for selection per process | V | 10-31 |
| L4 | Generated operations-table objects for selection per object, and bpftool listing | V | 11-02 |
| L5 | Owned-type layout changes: CO-RE relocation, side tables, the migration epoch | V | 11-03 |
| X1 | Hybrid owned-type access: the compiler emits an owned-type BTF tag, and the verifier applies a bounded-region rule to scalar fields | U | 10-29 |
| X2 | Field-range facts as BTF tags | U | 10-31 |
| X3 | Options E and F on by default, with the options each function relies on recorded | U | 11-01 |
| X4 | Remaining verifier-failure classes, largest first, one upstreamable rule each | U | 11-03 |
| W1 | Privileged trusted load path: rewriting and fixups without the safety proof, with the tier recorded | WK | 10-29 |
| W2 | Every compiled function linked in place as eBPF through L1, in one transaction, then restored | WK | 10-30 |
| W3 | Boot, BusyBox and the evaluation workloads running on the eBPF kernel, compared with native Linux for output and per-call cost | WK | 10-31 |
| W4 | The page-fault, context-switch and syscall C paths running as eBPF | WK | 11-01 |
| W5 | Evaluation: a per-cgroup canary with rollback, a comparison with livepatch and sched_ext, and whole-kernel performance | WK | 11-03 |
| F1 | Local two-version obligations and the composition theorem in Lean | FORMAL | 10-30 |
| F2 | Rollback availability, state-transfer correctness and mixed trust | FORMAL | 11-01 |
| F3 | Three instances: eBPFOS (each rule mapped to its code), an in-process shared-memory system, and a distributed rolling upgrade | FORMAL | 11-02 |
| F4 | The paper in formal/paper/, with the related work | FORMAL | 11-03 |

Later, and not scheduled now:
- bootstrap (P8): a loader admits every component before handoff, and the verifier and JIT themselves run as components;
- new KOperations, which are deferred.

## Lanes

Five lanes work the items above in order: P, V, U, WK and FORMAL. Each lane lands code for its current item every hour. When an item is blocked, the lane moves to its next item and records the blocker in its lane CSV.
