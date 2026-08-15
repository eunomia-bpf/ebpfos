# Zero-C Terminal Architecture

## Terminal condition

Linux is a donor implementation, not the permanent host. The handoff is
complete only when all Linux C text and data are unreachable and reclaimable.
For every retired provider, the system must establish:

```text
old admission is closed
and every acquired old call has completed
and no route, callback, timer, work item, RCU callback, IRQ, or DMA queue refers to it
and authoritative state has migrated at one fenced frontier
and every committed delta was replayed and verified exactly once in order
and the successor received no more authority than was delegated to the old provider
and rollback is either closed or owned by another non-Linux provider
```

The whole-machine certificate is stronger:

```text
reachable successor roots intersect no Linux kernel data
every CPU PC, SP, syscall target, and interrupt/exception target is outside Linux text
the active component import closure contains no Linux symbol
device queues and IOMMU roots reach no Linux donor page
```

The decisive test is constructive rather than a best-effort pointer scan:
successor state lives in a separate arena and may contain only typed handles;
after the handoff, a new page table unmaps or poisons all donor text and data.
A hidden dependency must fault in KVM.

## Component code path

Normal components use the existing compiler ecosystem:

```text
restricted C or Rust
  -> component contracts, state schemas, capability/effect checks
  -> LLVM IR plus eBPFOS intrinsics
  -> ordinary LLVM BPF legalization and code generation
  -> canonical BPF ELF plus a component manifest
```

The project must not replace LLVM's BPF backend merely to create a new default
language. The missing tool is a componentizer in front of that backend.
`clang -target bpf` already performs code generation, but it cannot infer a
stable resource identity, the application's abstract state, a correct state
migration, capability authority, or a linearization point from arbitrary Linux
C.

The component manifest contains at least:

- typed imports, exports, owned and borrowed resource handles;
- contract version and application-visible results and errors;
- abstract and concrete state schemas, representation invariant, schema hash,
  export/import/migration functions, and ordered delta codec;
- read/write, allocation, blocking, yield, atomic, IRQ, MMIO, DMA/IOMMU,
  page-table, TLB, helper, and primitive effects;
- resource budgets, failure semantics, recovery metadata, and refinement
  witnesses;
- deterministic hashes binding all code, schema, manifest, and proof inputs.

Componentization rewrites declared global state into component arenas and
cross-component calls into typed handle invocations. It rejects hidden imports,
raw pointer escape, undeclared effects, and opaque assembly. Legacy Linux code
that fails these checks must be explicitly refactored; silently compiling it as
native code would preserve the system being retired.

## Assembly leaves

Raw or inline assembly is an exceptional bounded leaf, not a second component
format. If an instruction cannot be expressed by the eBPF ISA, the component
calls a typed primitive whose package includes:

```text
contract + capability/effect bounds
verifier-visible eBPF semantics
architecture-specific native instruction sequence
an equivalence obligation binding the two
```

ReverseSim/NativeBPF techniques may construct or check the verifier-visible
semantics. KOperation-style lowering may emit the final instruction sequence.
The primitive may not own an OS object, persistent state, scheduling policy, or
undeclared authority. The research-only `native_lab` raw-blob path has no
verifier protection and is only a performance oracle or negative test; it is
never an execution path for eBPFOS.

## Minimal non-C substrate

An eBPF program cannot execute before some machine code can load and interpret
or JIT it. The terminal system therefore retains a non-C machine substrate,
not a smaller Linux kernel. Its closed surface is:

- reset, AP startup, syscall/trap/interrupt entry and return;
- atomic context, page-table, TLB, IOMMU, and device-entry primitives;
- a minimal verifier/checker and interpreter or verified JIT;
- typed capability dispatch and atomic epoch publication.

It contains no POSIX, VFS, TCP, scheduler policy, memory policy, driver policy,
or object semantics. It is generated assembly or independently verified
low-level code. Linux first installs this substrate and the initial component
graph; the successor then re-verifies or re-instantiates every component,
switches all CPU and hardware roots, and reclaims Linux's verifier, JIT, maps,
metadata, text, and data as well.

## Falsifiable migration stages

1. **Provenance first.** Classify privileged pages and separate donor,
   successor, component, and application arenas. An unclassified page or Linux
   import fails the run.
2. **Compiler MVP.** Generate the current file ABI, schema hashes, manifests,
   headers, and loader checks from one contract source. ABI, effect, schema,
   capability, and hash mutants must all be rejected.
3. **Live protocol.** Keep the same BusyBox PIDs, FDs, OFDs, and inode through
   Linux E0, eBPF V1, eBPF V2, faulting E3, and fresh E4. Any duplicate/lost
   commit, epoch mix, fault-attempt commit, or retired-provider call fails.
4. **File-provider death.** Move migration policy into a BPF meta-component;
   reduce C to atomic primitives; unmap the covered tmpfs C bodies after
   cutover and continue read, append, stat, and close.
5. **Object-layout independence.** Move task, fdtable, inode, socket, and VM
   identities into successor arenas while preserving application-visible IDs
   and addresses. Any successor root into donor objects fails.
6. **Cross-subsystem hardware closure.** Migrate scheduling, VM, signals,
   timers, filesystem, TCP, virtio storage/network, interrupts, and DMA through
   the same contract model. Any Linux entry or donor IOMMU reference fails.
7. **Terminal handoff.** Switch every CPU stack, CR3, IDT, syscall MSR, APIC,
   device queue, and IOMMU root; poison/unmap all Linux C text and data; then
   continue long-running multicore workloads and dynamic component updates.

The mathematical model is deliberately independent of eBPF, but canonical
eBPF is the project's component representation and the shortest credible path
from a running Linux machine to this terminal state.
