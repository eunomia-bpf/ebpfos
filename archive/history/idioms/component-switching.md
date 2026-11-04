# Component switching: frozen obligations

**Deferred until the common core is admitted.** This is the complete current
obligation list, consolidating switching preservation and wait handover.
It specifies work still needed; no complete switching closure or concurrent
KVM switch is established. [Phase](../2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster),
[architecture](../../../docs/design.md). All runtime code and dependencies are compiled
eBPF; only single-instruction KOperations are exceptions. Native Linux is the
separate differential oracle.

## 1. Complete update set and verified preparation

- Derive the functional component from functions, owned field groups,
  interfaces and Kconfig structure. Partitioning grants no additional field
  authority. Close the update set over changed implementations, inlined
  owners, affected callers, every layout user (including by-value containers),
  continuations and dependency cycles. Partial source inventories cannot
  exclude a user, target or escaped address.
- Stock-admit replacement code, the entire dependency graph, migrations,
  rollback, restart entries and independent handover in their actual contexts.
  Establish typed BTF links, contexts and layout assumptions for every callable
  target, including all indirect alternatives. Individual admission is a
  prerequisite, not a global composition proof. Prepare resources before drain.

## 2. Quiescence and whole-call publication

- Use existing entry/scheduling/re-entry boundaries to close affected admission
  and park arriving work. Preserve the old binding graph while active segments
  drain. Account for all CPUs, suspended tasks, saved returns/registers,
  IRQ/softirq/NMI frames and devices; CPU sampling or RCU alone is insufficient.
  Establish eventual drain without disabling the progress drain requires.
- Ordinary cross-component calls stay directly patched, with no per-call
  switching lookup, counter or check. Never expose new callee bindings to an
  old segment. While admission is closed and affected observers absent, patch
  all call sites and entries together: syscall slots, ops tables, function
  pointers, callbacks, timers, work and static-call bindings, including their
  updaters. Preserve source NULL/error behavior and callable target completeness.
- Release only one consistent code/type graph after instruction and data
  publication is visible in every execution context. Prove partial patch and
  publication failure recovery. Retire code/storage only when no executable,
  address or future-producer reference can reach the old version.

## 3. Migration, references and effects

- Prove `alpha_old(state) = alpha_new(migrate(state))`, including values,
  lifetimes, unread input, completed progress, errors and pending effects.
  Establish defaults, member correspondence, supported conversion domains and
  inverse/refusal conditions; BTF offsets do not establish semantic identity.
- Enumerate every live object/reference/root, including globals, per-CPU
  instances, external aliases, embedded/interior pointers and saved frames.
  Preserve object identity, aliasing, cycles and typed subobject selectors;
  rebase moved cells and targets using new offsets. Address comparisons,
  integer encodings, DMA and externally visible addresses require their own
  preservation argument. Unknown holders block the update.
- Publish one live type version per affected domain/epoch. Drain all users
  before layout changes; inactive abort storage is not another runnable layout.
  Track registration identity, context, inverse, ordering, deadlines and source
  multiplicity. Queued effects and saved/executing callbacks are separate
  holders. Close rearm producers, including timer/work cycles, before retirement.
  Unregistering does not undo completed callback effects or irreversible I/O.

## 4. Waits, arrivals and rollback

- Transfer waits only at source restart points with complete typed continuation,
  partial progress, registration and task/lock state. Resume after completed
  effects. Preserve arm-before-predicate-recheck and condition-before-wake
  ordering, source barriers, exclusive quotas, keys, signals, timeout deadlines,
  autoremove and woken-flag protocols. Unrepresentable state must finish first.
- Distinguish readiness notifications (which can coalesce) from conserved source
  operations. Serialize acceptance, continuation claims and publication; retain
  arrivals through every migration/patch/abort boundary in stable handover
  storage. Each accepted operation has one owner/disposition; no lost input,
  duplicate effect or readiness restored from a stale checkpoint.
- Abort reverses only unpublished update-owned changes from the **post-drain**
  state, retaining completed work and new arrivals. Switching back is a new
  drain and migration of current state. Do not restore pre-switch snapshots.
  Unsupported or information-losing inverses must be refused before publication.

## 5. Switching the switch and required evidence

- The runtime, scheduler, allocator, verifier and JIT obey the same obligations.
  Reserve an admitted handover whose code/layout dependencies are independent
  of everything it replaces, including parking/journal storage. Dependency
  cycles require a joint update or another independent handover. Re-entry after
  commit/abort must reach the corresponding live runtime; there is no native island.
- After core and subsystem admission, test both compiled variants and their
  complete runtime closures in four-vCPU KVM under concurrent load: real layout
  migration and back, blocked/partial operations, racing callbacks/wakes and
  failure at publication boundaries. Compare actual outputs, errors, abstract
  state and operation multiplicity with native Linux run separately. Establish
  no torn segment, stale retired target, lost or duplicated operation. Finite
  tests and conditional host lemmas remain diagnostics, not general proofs.

## Kernel views and object-owned implementations

P10, VIEWS and model extension are deferred. On resumption, task-entry bindings,
object-operation ownership and callbacks bound to their registering version
must preserve their separate lifetimes. Shared-state variants additionally
need a joint synchronization/interleaving refinement proof; serial correctness
and switching preservation are insufficient. No new view census or model now.

## History

The detailed designs/models at commit `cff6f114` are retained in git history:
[component switching](https://github.com/eunomia-bpf/ebpfos/blob/cff6f114/docs/idioms/component-switching.md),
[preservation](https://github.com/eunomia-bpf/ebpfos/blob/cff6f114/docs/idioms/switching-preservation.md),
[wait handover](https://github.com/eunomia-bpf/ebpfos/blob/cff6f114/docs/idioms/wait-handover.md).
Existing symbolic scripts/raw archives are frozen; their premises do not prove
compiled discovery, weak-memory publication, liveness or switching execution.
