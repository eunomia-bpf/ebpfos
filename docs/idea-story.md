# Idea And Hypothesis History

## Initial Narrative

### Problem and stakes

Operating systems accumulate decades of hidden state and cross-subsystem
coupling. Updating, specializing, or replacing a kernel therefore still means
rebooting, restarting applications, or confining change to a narrow policy
hook. The unsolved problem is to change the implementation of a running OS as
aggressively as a cloud service changes its implementation while preserving
the identities, state, authority, and externally visible behavior of live
applications. Solving this would turn kernel evolution from rare machine-wide
events into continuous, workload-specific replacement.

### Challenged belief

The prevailing compromise is that a stable monolithic kernel owns objects and
mechanisms while extensions may replace selected policies. This project
challenges the assumption that implementation lifetime must equal object or
machine lifetime. An open file, socket, task, address space, or device queue
should be able to outlive the Linux code currently implementing it.

### Central insight and thesis

Object identity and application-visible abstract state persist;
implementations may die. If every live OS object is reached through a stable,
typed capability, then replacing a component becomes a local refinement of an
abstract state machine: migrate concrete state, preserve authority, atomically
change the object's implementation epoch, and drain or roll back the old
implementation. Under explicit assume/guarantee conditions, local refinement
preserves the application's global observable trace.

### Proposed system

eBPFOS boots an ordinary Linux ABI and progressively moves live objects from
Linux implementations to verified eBPF component graphs. Linux begins as the
compatibility implementation and rollback provider, but it is not the terminal
host. Syscalls, VFS, networking, storage, memory policy, scheduling, security,
and drivers become adapters to the same object and component model rather than
independent extension frameworks. Each adapter has a death certificate:
retirement is complete only after its control flow, authoritative state,
allocation ownership, and capability or hardware authority have transferred,
so that its C text and data can be reclaimed while applications keep their
identities and state.

The prototype initially implements replacement and machine mediation in Linux
C so that the handoff can start on commodity hardware. This code is explicitly
self-eliminating scaffolding. The terminal system has zero reachable Linux C:
all OS policy and object semantics are eBPF components, while the unavoidable
bootstrap cycle (first instruction, exception entry, MMU transition, verifier
and component dispatch) is a minimal machine-generated or machine-verified
non-C substrate rather than a smaller C kernel.

### Intended contributions

1. A compositional model of live OS replacement that connects typed component
   compatibility, abstract-state migration, authority non-amplification,
   per-call epoch linearizability, and application trace refinement.
2. A commodity-Linux path that moves individual live objects into verified
   eBPF implementations without modifying or restarting applications, while
   measuring and eventually eliminating execution in retired Linux providers.
3. A transactional runtime for shadow execution, state migration, atomic
   cutover, fault containment, rollback, and cross-component replacement.
4. A real KVM evaluation across stateful storage, network, scheduling, memory,
   syscall, security, and device paths, including a continuous application
   whose underlying OS implementation and state layout change while it runs.

### Scope

The target is zero reachable native Linux C, not merely zero calls on selected
hot paths. Unmodified Linux applications retain the Linux UAPI while every OS
object implementation, policy, and service migrates into the component graph.
eBPF cannot execute before an instruction engine exists, so the literal
self-reference is broken by a minimal non-C machine substrate. That substrate
is not allowed to grow into a hidden kernel: it provides only hardware entry,
verification, capability mediation, and component execution primitives, and is
generated or verified independently of Linux.

Component authors normally write restricted C or Rust and use LLVM's existing
BPF backend. A component-aware frontend adds contracts, abstract-state schema,
effects, capabilities, and migration metadata before ordinary BPF code
generation. Raw or inline assembly is an exceptional leaf case: a
ReverseSim/NativeBPF-style path may supply a verifier-facing semantics for an
instruction unavailable in eBPF, but that leaf remains subordinate to the same
typed component boundary and cannot become a general native-code escape hatch.

### Provisional research questions

- **RQ1 — Theory:** What local compatibility, state, authority, concurrency,
  and failure conditions are sufficient for component replacement to preserve
  whole-application observable traces under composition?
- **RQ2 — Mechanism:** Can one object/component runtime replace stateful
  implementations across filesystem, network, memory, scheduling, syscall,
  security, storage, and driver paths without subsystem-specific extension
  semantics?
- **RQ3 — Host extinction:** Can real unmodified applications continue while
  their live objects migrate until the covered workload executes no retired
  Linux implementation paths?
- **RQ4 — Practicality:** Can the system achieve production-relevant latency,
  throughput, failure recovery, and engineering effort relative to reboot,
  live patching, specialized extension frameworks, and prior dynamic OSes?

### Evaluation promise

Every mechanism claim is tested inside KVM on the modified pinned kernel and a
real operation path. The decisive demonstration keeps one unmodified process,
PID, file descriptor, and object identity alive across native Linux, eBPF v1,
a state-layout-changing eBPF v2, injected failure, and rollback. Evidence must
show exactly-once operations, oracle-equivalent final state, unchanged
authority, bounded disruption, and zero post-cutover calls into the retired
provider for the covered path. Broader experiments use real server, storage,
network, scheduling, memory-pressure, security, and virtio workloads.

## Belief And Principle Evolution

| Date | Prior belief/model | External evidence | Updated principle | Paper impact |
|---|---|---|---|---|
| 2026-08-15 | OS extension points are the practical unit of safe change. | Initial implementation audit shows flat hooks cannot own or migrate live objects. | Object identity and abstract state, rather than subsystem implementation, are the stable unit. | Makes stateful per-object replacement the load-bearing mechanism. |

## Hypothesis Frontier

| ID | Parent | Prediction | Falsifier | Evidence for/against | Status | Decisive next test | Reopen condition |
|---|---|---|---|---|---|---|---|
| H1 | root | Typed capabilities plus abstract-state-preserving epoch migration suffice for local replacement to preserve application traces under composition. | A correctly modeled local replacement violates an application trace without violating a stated assumption. | Open. | leading | Mechanize the local theorem and test its concurrency obligations against the KVM object migration. | Counterexample isolates a missing compositional condition. |
| H2 | root | A shadow-and-rollback runtime can provide continuity without complete formal equivalence proofs for each component. | Shadow agreement fails to predict post-cutover behavior on valid workloads. | Open. | alternative | Inject delayed and state-dependent divergence during the first KVM slice. | A stronger runtime monitor closes the prediction gap. |
| H3 | root | Cross-subsystem replacement requires a globally coordinated transaction rather than per-object epochs. | Independent per-object replacements preserve the declared global invariants under adversarial concurrency. | Open. | alternative | Replace coupled file and network objects under a single application trace. | Evidence shows only specific invariants require global coordination. |

## Claim Evolution

| Date | Ambitious target claim | Evidence status | Unresolved uncertainty | Next evidence program |
|---|---|---|---|---|
| 2026-08-15 | A commodity Linux system can progressively stop implementing a live workload while unmodified applications and their abstract OS state continue on verified components. | Hypothesis; current code only supplies bootstrap boundaries. | Stateful exactly-once migration and host-dependency extinction are unproven. | Formal model plus the first stateful KVM object replacement. |

## Rejected Or Dormant Paths

| Path | Why rejected/dormant | Raw evidence | Revisit trigger |
|---|---|---|---|
| Add one extension API per Linux subsystem. | It preserves Linux-owned object state and cannot derive a whole-OS replacement theorem. | Current bootstrap source audit. | Only as temporary compatibility adapters to the common model. |

## Narrative Evolution

| Date | Before -> after | Reason and decisive evidence/instruction | Root disposition | Initial vs previous vs chosen comparison | Idea-audit report | Revisit condition |
|---|---|---|---|---|---|---|
