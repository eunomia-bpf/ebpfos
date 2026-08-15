# Dynamic-OS And Live-Update Threats

Run: orchestrated BOOTSTRAP literature grounding
Node time: 2026-08-15T02:01:00-07:00 to 2026-08-15T02:06:00-07:00
Parent: `00-claim-boundary-and-search-tree.md`

## Objective

Verify the strongest prior work on replacing active OS implementations and state, distinguish same problem from same mechanism/metric/setting, and determine whether the requested large claim survives without being narrowed.

## Declared Coverage Boundary

This node covers:

- per-resource/object update in a dynamic OS;
- live evolution of core OS components;
- transactional user-mode OS service replacement;
- state-layout-changing replacement of a Linux subsystem;
- Linux function patching, whole-kernel switching, selected-resource handover, and checkpoint/restore continuity;
- safe/extensible-kernel and library-OS precedents that constrain end-state novelty.

It does not decide eBPF-specific, WebAssembly component, or formal-contract novelty except where needed to interpret a dynamic-OS source. Those branches are in `02-ebpf-components-contracts-and-assets.md`.

Completion criterion: verify the paper text and available artifact for the smallest set that covers object, component/service, subsystem, and whole-kernel granularity, then run a contradiction review against all three name-free project claims.

## Claims Under Test

1. Stable live object identity/state/authority plus an implementation boundary composes to application trace preservation.
2. A running commodity Linux system can transfer live ownership across OS subsystems into one replacement runtime without application restart/modification.
3. The system can demonstrate zero use of retired Linux providers for a declared live workload.

## Queries And Source Routes

Exact queries in this node:

- `K42 operating system hot swapping object implementation paper official IBM K42 dynamic update`
- `operating system component hot swap live state migration K42 Theseus closest work`
- `Theseus OS state spill intralingual design paper official artifact`
- `Bento filesystem hot swap Rust Linux paper official artifact`
- `PROTEOS live update operating system state transfer paper MINIX official`
- `PROTEOS operating system live update safety critical paper artifact`
- `site:usenix.org PROTEOS live update MINIX`
- `site:vu.nl PROTEOS live update operating systems`
- `site:docs.kernel.org livepatch consistency model shadow variables official Linux`
- `Linux LUO live update orchestrator paper kernel official`
- `Linux KHO kexec handover official documentation kernel`
- `Linux live update operating system LUO KHO research paper`
- `site:usenix.org operating system live update state transfer unmodified applications kernel objects paper`
- `live kernel update arbitrary state transformation Ginseng Ksplice Kitsune official artifact`
- `SPIN extensible operating system paper official proceedings artifact`
- `VINO extensible operating system official paper safe kernel extensions`
- `Exokernel operating system architecture application-level resource management official paper MIT`
- `Bascule operating system live update component paper`

Primary-source navigation included full-text searches within K42 and Theseus for `object`, `translation table`, `state transfer`, `lazy`, `old code`, `interface`, `split`, `scheduler`, `IPC`, `Ethernet`, `driver`, and `application`.

## Primary-Source Verification

### K42: direct object-replacement threat

Primary sources:

- [System Support for Online Reconfiguration, USENIX 2003](https://www.usenix.org/legacy/events/usenix2003/tech/full_papers/soules/soules_html/)
- [Reboots Are for Hardware, USENIX 2007](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)
- [IBM Research publication page](https://research.ibm.com/publications/enabling-autonomic-behavior-in-systems-software-with-hot-swapping)
- Reachable but non-official/obsolete [source mirror](https://github.com/jimix/k42), verified at `0974d1cd792242eefd1ffb201b16555e573a768b` on branch `kitchsrc`.

Verified mechanism facts:

- K42 exposes the Linux API/ABI and was designed to run unmodified Linux applications.
- Each resource is represented by one or more object instances rather than a single global subsystem implementation.
- Object references pass through a global translation structure, permitting implementation changes behind stable references.
- State-transfer functions convert concrete object state through a common intermediate representation.
- Factories track instances of replaceable types and coordinate class-wide update.
- Interface adaptors allow old callers and new objects to coexist while callers transition.
- Lazy update installs wrappers and transforms individual objects on first access; the paper states that after this transition old code will not be invoked for wrapped objects and old modules can be reclaimed.
- The paper evaluates a file-cache manager update that changes an internal queue representation, using a small explicit state-transfer function under ReAIM.
- The paper reports that most studied maintenance changes were dynamically updateable, but large restructurings were harder.
- Crucially, the published mechanism did not support an interface change in which one old object becomes multiple new objects. This is a real limitation, not proof that arbitrary graph rewriting is open in general.

Threat assessment:

| Dimension | Judgment | Reason |
|---|---|---|
| Same problem | Yes | It replaces active OS resource implementations without reboot or service loss. |
| Same mechanism | Very close | Stable indirection, per-object state conversion, atomic redirection, lazy conversion, interface adaptation, and reclamation match much of the proposed runtime story. |
| Same metric/property | Partial | It explicitly reasons that old code is no longer invoked and can be reclaimed, but does not provide the project’s complete Linux-provider path/authority accounting. |
| Same setting | No | K42 is a clean-slate PowerPC research OS with Linux compatibility, not an already-running Linux kernel whose ownership is progressively transferred. |
| Same theory | No | No machine-checked integrated trace/authority/failure theorem was verified. |

Consequence: a paper centered on stable object identity, indirection, state migration, or lazy implementation replacement would look like a modern K42 reconstruction. The project must retain the larger Linux-start and complete-retirement claim and add transformations/proofs K42 did not establish.

### Theseus: direct core-component evolution threat

Primary sources:

- [OSDI 2020 presentation and paper](https://www.usenix.org/conference/osdi20/presentation/boos)
- [Official Theseus repository](https://github.com/theseus-os/Theseus), current reachable HEAD `1fbfe567075a65ed749b6680db1aeb538819c70c`; paper artifact branch `osdi20ae` at `ec634bc4c5de747a4ea905d20e7695a652e4c9ed`.

Verified mechanism/evaluation facts:

- Theseus is a from-scratch Rust OS organized as replaceable cells with explicit dependencies.
- Evolution rewrites dependencies and transfers state rather than requiring a reboot.
- The paper demonstrates live evolution of IPC while messages are in flight, scheduler/runqueue state, and Ethernet/network components while applications run.
- The artifact documents prebuilt x86_64 VM/real-machine experiments and an estimated 10–12 hour evaluation including live evolution, fault recovery, and LMBench.
- The paper does not present full Linux/POSIX compatibility and describes a relatively limited filesystem/network/application environment compared with commodity Linux.

Threat assessment:

| Dimension | Judgment | Reason |
|---|---|---|
| Same problem | Yes | Live evolution reaches core OS components and their state. |
| Same mechanism | Close | State transfer and dependency rewriting overlap directly with component-graph replacement. |
| Same metric/property | Partial | It measures live evolution and recovery, not complete retirement of a Linux provider graph. |
| Same setting | No | It is a purpose-built Rust OS; applications/components are developed in its ecosystem. |
| Same theory | Partial | Its language/type design supports reasoning, but the requested trace/authority theorem is not the paper’s demonstrated claim. |

Consequence: cross-subsystem examples alone are insufficient. The project must show those classes behind an unchanged Linux UAPI and connect the running mechanism to stronger proof and path-retirement evidence.

### PROTEOS and MINIX: transactional service replacement threat

Primary sources:

- [Safe and Automatic Live Update for Operating Systems, ASPLOS 2013](https://www.minix3.org/docs/conf/asplos-2013.pdf)
- [Official MINIX live-update developer documentation](https://wiki.minix3.org/doku.php?id=developersguide%3Aliveupdate)
- [Official MINIX repository](https://github.com/Stichting-MINIX-Research-Foundation/minix), reachable at `4db99f4012570a577414fe2a43697b2f239b699e`.
- [Time-traveling state transfer for live OS update, LISA 2013](https://www.usenix.org/conference/lisa13/technical-sessions/presentation/giuffrida) for the rollback/state-recovery continuation.

Verified mechanism/evaluation facts:

- Core OS subsystems execute as hardware-isolated event-driven processes above a message-passing kernel substrate.
- An update stops a service at a declared state predicate, starts the new version, transfers/checks state inside the new process, and atomically rebinds stable virtual endpoints.
- Failure kills the new version and resumes the old service, providing hot rollback.
- Compiler/link-time instrumentation automates common data transformations and supports custom callbacks for difficult cases.
- The paper evaluates 50 real updates sampled over more than two years, with 265 lines of custom transfer code total; it reports all OS components updated in one fault-tolerant transaction and millions of automated type transformations.
- Current MINIX documentation supports single- and multi-component update of user-mode services/drivers, including its reincarnation and virtual-memory services under constraints; the microkernel and user applications are not live-updated.

Threat assessment:

| Dimension | Judgment | Reason |
|---|---|---|
| Same problem | Yes | It safely replaces OS component implementations and state without reboot. |
| Same mechanism | Close | Stable endpoints, state predicates, isolated transfer, atomic switch, validation, and rollback cover most transactional-runtime elements. |
| Same metric/property | Close on update/rollback/effort | It measures update time, disruption, runtime overhead, manual effort, and failures. |
| Same setting | No | The OS architecture is designed for process-level update; it does not progressively move object ownership out of a running commodity monolithic kernel. |
| Same theory | Partial | State-quiescence reasoning is explicit, but not the project’s machine-checked global trace/authority theorem. |

Consequence: transactional update, automatic state transfer/checking, and hot rollback cannot be claimed as individually new. They should be absorbed and made stronger under concurrent non-quiescent migration and commodity-Linux ownership transfer.

### Bento: direct Linux state-layout replacement threat

Primary sources:

- [FAST 2021 presentation and paper](https://www.usenix.org/conference/fast21/presentation/miller)
- [Official Bento repository](https://gitlab.cs.washington.edu/sm237/bento), reachable at `feaf2d529251bdd94d38bf6f65cd3132e3a40187`.

Verified mechanism/evaluation facts:

- Bento runs Rust filesystems in the Linux kernel and allows a filesystem implementation to be replaced while unmodified applications continue.
- A read/write lock quiesces operations for transfer and cutover.
- The state boundary retains semantically relevant live filesystem state, allowing internal representation changes.
- The paper’s provenance upgrade is a concrete state-layout-changing update with roughly 15 ms update time.
- The evaluation includes ten threads issuing synchronized 64 KiB writes during update plus tar/untar, grep, and git-clone workloads and comparisons to ext4/FUSE.

Threat assessment:

| Dimension | Judgment | Reason |
|---|---|---|
| Same problem | Yes for a major subsystem | Active Linux filesystem implementation and state change without app restart. |
| Same mechanism | Close | Quiescence, semantic state extraction, layout transform, and implementation switch. |
| Same metric/property | Close | Measures update disruption and continuous writes; does not show whole-host retirement. |
| Same setting | Yes | Runs inside Linux with unmodified applications. |
| Scope difference | Material but not automatically novel | Filesystem-only and retains Linux ownership/mediation around the module. |

Consequence: the first filesystem prototype is a baseline reproduction, not a paper contribution by itself. It becomes useful only when it exercises the general object model, concurrent delta path, authority proof, rollback, and complete retired-provider instrumentation that later carries to other subsystems.

### Linux livepatch: current function-update baseline

Primary sources:

- [Livepatch consistency model](https://docs.kernel.org/livepatch/livepatch.html)
- [Shadow variables](https://docs.kernel.org/livepatch/shadow-vars.html)
- [System-state tracking](https://docs.kernel.org/livepatch/system-state.html)
- [Upstream livepatch selftests](https://github.com/torvalds/linux/tree/master/tools/testing/selftests/livepatch)

Verified facts:

- Per-task consistency tracks whether each task runs old or new functions.
- Stack checking and transitions at safe kernel/user or syscall boundaries prevent mixed execution in unsafe contexts.
- Shadow variables add per-object data without changing the original layout.
- System-state tracking prevents incompatible patch sequencing.

Boundary:

- Livepatch normally preserves the surrounding Linux implementation and object ownership.
- It is strongest for function changes whose semantics and state invariants can coexist; arbitrary representation replacement is not its general promise.

Consequence: livepatch is a mandatory numerical baseline for every change it can express. Unsupported changes must be reported as such, not constructed to make livepatch fail.

### Linux live-update orchestration and kexec handover: current whole-kernel baseline

Primary sources:

- [Linux live-update orchestration documentation](https://www.kernel.org/doc/html/latest/core-api/liveupdate.html)
- [Kexec handover documentation](https://cdn.kernel.org/doc/html/latest/core-api/kho/index.html)
- [Kexec handover administration guide](https://cdn.kernel.org/doc/html/latest/admin-guide/mm/kho.html)
- [Live-update user API](https://cdn.kernel.org/doc/html/latest/userspace-api/liveupdate.html)
- [Upstream live-update selftests](https://github.com/torvalds/linux/tree/master/tools/testing/selftests/liveupdate)

Verified facts:

- Live-update orchestration coordinates an update through kexec and participating subsystems, with selected resource/file-descriptor preservation and a stable interface.
- Current motivation prominently includes cloud-hypervisor and device/resource continuity.
- Kexec handover preserves declared memory/state regions and metadata across the old/new kernel boundary.
- The mechanism is workload-agnostic at the orchestration layer but requires subsystem participation and an explicit handover representation.

Boundary:

- This is a new-kernel boot boundary, not progressive per-object replacement while both implementations run under one kernel epoch framework.
- It does not by itself establish that an arbitrary ordinary application retains every original kernel object identity or that old Linux providers are incrementally retired.

Consequence: this is a mandatory current baseline, not merely related work. The project must win on continuity granularity, breadth, downtime, incremental rollback, proof, or a combination; otherwise current upstream facilities are sufficient.

### KUP: commodity-Linux continuity by checkpoint/restore

Primary source:

- [KUP, USENIX ATC 2016](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)

Verified facts:

- KUP checkpoints selected applications with CRIU, stores their user and kernel-exposed state, performs an optimized in-place kernel switch, initializes the new system, and restores the applications.
- Process memory, files, sockets, and related kernel-resident state are reconstructed after the new kernel boots.
- The design includes safe fallback to the old kernel and optimizations for checkpoint/restore downtime.

Boundary:

- Applications pause and are restored; the mechanism does not preserve continuous per-call execution across individual object cutovers.
- It is a competing end-to-end continuity strategy, not a component-replacement mechanism.

Consequence: current CRIU plus a KUP-style protocol is a mandatory scientific baseline. If it matches all claimed continuity, latency, identity, and failure properties, progressive live-object migration has not earned its complexity.

### SPIN, VINO, Exokernel, and Bascule: foundations, not same full claim

Primary sources:

- [SPIN SOSP 1995 DOI](https://doi.org/10.1145/224056.224077), [official distribution](https://www-spin.cs.washington.edu/Distro/spinindex.html)
- [VINO OSDI 1996](https://www.usenix.org/conference/osdi-96/dealing-disaster-surviving-misbehaved-kernel-extensions), [official slides](https://www.usenix.org/legacy/publications/library/proceedings/osdi96/talk_slides/seltzer/seltzer.talk.html)
- [Exokernel official project/archive](https://pdos.csail.mit.edu/archive/exo/) and [SOSP 1997 paper](https://pdos.csail.mit.edu/papers/exo-sosp97/exo-sosp97.html)
- [Bascule official Microsoft page](https://www.microsoft.com/en-us/research/publication/composing-os-extensions-safely-and-efficiently-with-bascule/) and [paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/bascule_eurosys13.pdf)

Verified boundaries:

- SPIN safely dynamically links language-safe extensions for filesystems, networking, and device infrastructure, but does not establish arbitrary active-state migration or whole-host implementation retirement.
- VINO uses software fault isolation and lightweight kernel transactions to contain misbehaving C++ extensions and supports graft/replacement at methods/events; its focus is safe fine-grained extension, not live object-graph transfer.
- Exokernel securely multiplexes raw resources so application-level library OSes choose abstractions and can run unmodified Unix applications. It is a close end-state architecture, but the abstraction choice occurs at construction/load time rather than by live migration from Linux.
- Bascule defines a narrow binary interface for OS-independent library-OS extensions and adapts files/checkpoints/architectures across hosts. It does not transfer active provider state or incrementally retire a running host implementation.

Consequence: safe extensibility, small-nucleus architecture, untrusted library-OS abstractions, and narrow cross-OS component boundaries are established. The project can use them but cannot present them as new.

## Cross-Work Overlap Matrix

Legend: `full` means the paper materially demonstrates the dimension; `slice` means within a subsystem or specific resource; `partial` means only one necessary mechanism/property; `no` means outside the demonstrated claim.

| Work | Live state/layout change | Stable identity/reference | Concurrent/non-stop callers | Multi-component/core OS | Running commodity Linux start | Unmodified apps | Rollback/failure transaction | Old-provider retirement evidence | Machine-checked trace + authority |
|---|---|---|---|---|---|---|---|---|---|
| K42 | full | full | partial (quiescence/lazy) | full | no | full Linux-compatible | partial | partial/full for wrapped old objects | no |
| Theseus | full | full/partial | full for shown cases | full | no | within Theseus | full/partial | partial | no |
| PROTEOS/MINIX | full | stable virtual endpoints | quiescent stop during transfer | full service layer | no | full POSIX within system | full | old process removed | no |
| Bento | full | application-visible filesystem identity | quiesced by lock; concurrent workload outside pause | filesystem slice | yes | yes | limited | old module replacement, not host graph | no |
| Linux livepatch | shadow-state partial | task/function continuity | full under consistency model | functions across kernel | yes | yes | patch transition | old function retirement partial | no |
| Live-update orchestration/kexec handover | selected resource state | selected handles/resources | reboot boundary | participating subsystems | yes | selected workloads | transition/fallback dependent | old kernel replaced at boundary | no |
| KUP | reconstructed process/kernel state | restored identity semantics | application checkpoint pause | whole kernel | yes | yes | safe fallback | old kernel switched, not incremental | no |
| Exokernel | no live transfer | bindings/resources | not update-focused | abstraction families | no | ExOS Unix apps | no | not applicable | no |

## Contradiction Review

### Could Claim 1 already be K42 plus known formal methods?

Substantially yes unless the theorem and transformation class are stronger. K42 covers the runtime pattern, while dynamic-update/refinement/capability literature covers the ingredients. The remaining defensible target is an integrated machine-checked result for concurrent, failure-atomic, authority-preserving **graph** replacement, connected to the actual KVM implementation. A theorem about one sequential object behind an unchanged interface is too close and too small.

### Could Claim 2 already be K42 or Theseus with Linux compatibility added?

The mechanism narrative is close, which makes the setting and demonstrated outcome load-bearing. K42 exposes a Linux API/ABI but is itself the running OS; Theseus is a new OS. The project’s larger claim starts with an ordinary running Linux kernel and progressively transfers ownership of already-live Linux objects into a separate runtime across multiple coupled subsystems, preserving the same application objects. That conjunction was not verified in prior work.

### Could Claim 3 already be K42’s lazy update and old-code reclamation?

K42 is a serious threat because it explicitly eliminates old-code invocation for converted objects and reclaims old modules. The unverified gap is not “old code can be retired.” It is **running commodity Linux as the source provider**, incremental cross-subsystem migration, complete path/state/authority accounting for an unchanged live workload, and a proof-to-measurement link. The paper must say this clearly and compare its retirement protocol directly to K42.

### Does current Linux live-update support erase the motivation?

It erases any broad claim that Linux cannot update while preserving state. Livepatch, live-update orchestration, kexec handover, and CRIU/KUP together cover function change, selected kernel-resource handover, whole-kernel switch, and application restoration. The motivation must be finer-grained live ownership transfer with stronger per-object continuity, composability, rollback, and provider-removal properties—not merely avoiding a cold reboot.

## Novelty, Baseline, And Experiment Impact

Novelty decisions:

- Claim 1: **high same-claim risk**.
- Claim 2: **high same-claim risk**.
- Claim 3: **medium same-claim risk**, strongest gap if measured completely.
- Overall: **high risk**, but the ambitious combined claim remains defensible as an unverified conjunction rather than being narrowed.

Mandatory comparison impact:

- Numerical in the same KVM: native Linux, reboot/kexec, livepatch, live-update orchestration/kexec handover, and CRIU/KUP-style preservation.
- Numerical per valid slice: Bento, sched_ext/scx, BPF LSM, HID-BPF, and production BPF update/map reuse.
- Protocol/artifact: Theseus; protocol/citation if historical execution fails: K42 and PROTEOS/MINIX.
- The K42 protocol comparison must include lazy migration, interface/layout change, reclamation, and its unsupported one-to-many object transformation.
- The PROTEOS comparison must include a state predicate, failed transfer, validation, hot rollback, and multi-component transaction.

First-experiment implications:

- Maintain one real unmodified process and original PID/fd/object handle.
- Start with a Linux-owned object, copy state while concurrent mutation continues, capture deltas, atomically switch per-call epochs, and change the concrete representation.
- Crash or corrupt each phase and show rollback without lost/duplicate operations or authority amplification.
- After successful cutover, account for every possible entry, state access, allocation, and authority edge into the retired provider for a declared workload closure.
- Include at least one coupled multi-object transformation or make it the immediate next experiment; a single filesystem function replacement does not distinguish the claim.

## Alternatives Not Adopted

- Replace the thesis with “Linux filesystem hot update.” This is Bento’s territory and violates the requested breadth.
- Replace the thesis with “safe transactional OS update.” PROTEOS already demonstrates that class and the user requested more.
- Replace live migration with checkpoint/restore. KUP already represents that path; it is retained as a baseline only.
- Claim a new small-nucleus or library-OS architecture. Exokernel and Bascule establish those foundations; the novel target is the live transition from Linux.
- Ignore K42 because its implementation is old. Rejected: artifact age affects numerical reproducibility, not conceptual priority or same-claim overlap.

## Tree And Search-Strategy Changes

- K42 became the root conceptual comparator rather than a historical background citation.
- PROTEOS/MINIX was added after Theseus references revealed the state-transfer lineage; it became the root rollback/automation comparator.
- Current Linux live-update orchestration/kexec handover replaced generic “kexec” as a mandatory modern baseline.
- KUP was added to separate continuous object migration from checkpoint/restore-based application continuity.
- The expansion search moved from “more subsystems” to “topology-changing graph rewrite plus complete provider retirement,” because adding subsystem examples alone does not escape K42/Theseus.

## Canonical Updates

The canonical file now records:

- K42, Theseus, Bento, PROTEOS/MINIX, KUP, livepatch, live-update orchestration/kexec handover, SPIN, VINO, Exokernel, and Bascule in the closest-work table;
- high/high/medium risk for the three claims;
- numerical versus protocol/citation comparison roles and reproduction risks;
- absorbed mechanisms and the larger graph-replacement axis.

## Remaining Uncertainty

- K42 source is only readily discoverable through an obsolete community mirror. The published primary evidence is sufficient for novelty; actual emulation remains uncertain.
- The current Linux live-update/kexec handover documentation is evolving. Exact support in the project fork must be preflighted by experiment design against the pinned revision rather than assumed from latest docs.
- The survey did not exhaust every historical dynamic-language or user-program updater because K42, PROTEOS, and established DSU semantics already cover the decisive mechanism classes. Reopen that branch if automatic transformer synthesis becomes a contribution.
- Bascule has verified paper text but no official public implementation found in this search; keep it citation-only.

## Next Node

`02-ebpf-components-contracts-and-assets.md` checks whether eBPF state migration, typed component systems, and formal capability/behavioral contracts erase the remaining conjunction, and verifies runnable artifacts and external evaluation assets.
