# eBPF, Components, Contracts, And External Assets

Run: orchestrated BOOTSTRAP literature grounding
Node time: 2026-08-15T02:03:00-07:00 to 2026-08-15T02:08:00-07:00
Parent: `00-claim-boundary-and-search-tree.md`

## Objective

Determine whether existing eBPF update/state mechanisms, typed component systems, capability/behavioral-contract theory, or 2024–2026 systems already establish the remaining ambitious claim. Verify official artifacts and external experiment assets so the next gate can admit a real KVM experiment rather than inventing bespoke weak tests.

## Declared Coverage Boundary

Covered in this node:

- production BPF link/program replacement and persistent-map behavior;
- published layout-changing BPF state-migration protocols;
- current subsystem-specific eBPF implementations relevant to scheduling, security, and drivers;
- current eBPF reconfiguration, isolation, checkpointing, and verified code migration papers;
- WebAssembly component interfaces/resource handles and a production runtime;
- capability monotonicity, authority confinement, behavioral contracts, trace refinement, dynamic-update correctness, and compositional reasoning;
- official artifacts and accepted external test assets for theory, Linux UAPI, filesystems/storage, networking, scheduling, and KVM/device paths.

Excluded:

- eBPF observability systems without implementation replacement or persistent state;
- generic WebAssembly engines that do not implement the component model;
- formal verification papers unrelated to refinement, authority, concurrency, or dynamic change;
- benchmark aggregators and unofficial mirrors when an official owner exists.

Completion criterion: each proposed novelty ingredient is classified as prior, narrower, or unverified; each research question receives at least one accepted-paper protocol and an official runnable asset; exact repository revisions are recorded where available.

## Claims Under Test

1. The combination of typed components, state transformation, authority preservation, per-call epochs, and trace refinement is a new theoretical contribution.
2. eBPF supplies a new mechanism for stateful live implementation replacement across OS subsystems.
3. No existing eBPF system or current Linux facility already progressively retires Linux providers for a running application.

## Queries And Source Routes

Exact queries in this node:

- `site:docs.ebpf.io libbpf map reuse pinned map migration program update state official`
- `Linux BPF_LINK_UPDATE official UAPI libbpf update program pinned map reuse`
- `BPF map migration state layout hot update program official paper`
- `"BPF Map Tracing" hot updates stateful programs`
- `site:docs.kernel.org sched_ext official documentation`
- `site:docs.kernel.org HID-BPF official documentation`
- `site:docs.kernel.org BPF LSM official documentation`
- `2024 2025 operating system live component migration state transfer Linux eBPF paper`
- `site:usenix.org 2024 2025 live kernel update state migration operating system component`
- `site:dl.acm.org 2024 2025 operating system dynamic update state transfer component Linux`
- `eBPF operating system replace Linux subsystem live migration state paper`
- `MorphOS extensible networked operating system eBPF paper official PDF artifact`
- `"MorphOS" eBPF unikernel paper source code`
- `Heimdall formally verified migration legacy eBPF Rust official artifact 2026`
- `"Virtualizing eBPF with Late-Binding" OSDI 2026 paper`
- `WebAssembly component model official specification resource handles canonical ABI`
- `Wasmtime component model official documentation repository`
- `capability monotonicity formal model authority confinement operating system`
- `seL4 authority confinement formal verification official paper`
- `assume guarantee component refinement trace formal paper`
- `dynamic software update correctness state transformation client observable behavior`
- `transactional version consistency Proteus dynamic software update paper`
- `contextual trace refinement concurrent objects paper`
- `Singularity operating system behavioral contracts channels official paper`

Official repository verification used `git ls-remote`, `git ls-remote --symref <url> HEAD`, and tag lookups. No repository was cloned or modified during this node.

## eBPF Update And State

### Production BPF program replacement and map continuity

Primary sources:

- [`BPF_LINK_UPDATE` in the Linux UAPI](https://github.com/torvalds/linux/blob/master/include/uapi/linux/bpf.h)
- [libbpf repository](https://github.com/libbpf/libbpf) and [libbpf header](https://github.com/torvalds/linux/blob/master/tools/lib/bpf/libbpf.h)
- [Linux BPF map documentation](https://www.kernel.org/doc/html/latest/bpf/maps.html)
- [Linux BPF selftests](https://github.com/torvalds/linux/tree/master/tools/testing/selftests/bpf)

Verified capabilities:

- A BPF link can atomically replace the attached program through the kernel UAPI/libbpf.
- Pinned maps survive process lifetime and can be reused by a replacement program when schemas and compatibility constraints permit.
- libbpf exposes program-update and map-reuse APIs used in production loaders.

Novelty boundary:

- Same-layout program replacement with persistent maps is established production behavior.
- Persisting a map is not arbitrary state-layout migration and says nothing about transferring a Linux kernel object’s ownership or authority.
- Every eBPF component update experiment must include this production path as the lower-complexity baseline.

### BPF Map Tracing: strongest mechanism-level threat

Primary sources:

- [Linux Plumbers Conference contribution](https://lpc.events/event/11/contributions/942/)
- [Paper PDF](https://lpc.events/event/11/contributions/942/attachments/814/1535/bpf_map_tracing_paper.pdf)
- [RFC patch](https://patchew.org/linux/20211102021432.2807760-1-jevburton.kernel%40gmail.com/20211102021432.2807760-2-jevburton.kernel%40gmail.com/)

Verified mechanism:

- The protocol targets zero-downtime update of a set of stateful BPF programs when map schemas change.
- It bulk-copies existing map state, invokes a migration handler to translate records, and traces concurrent writes with copy-on-write behavior.
- It changes consumers before producers according to a dependency ordering and then switches attachments atomically.

Verified limitations from the primary paper/RFC:

- The prototype focuses on update/delete paths; concurrent lookups and some local-storage writes are not fully handled.
- Failure/error semantics are incomplete.
- Dependency-cycle/loop handling is incomplete.
- The RFC was not verified as merged into current upstream Linux.

Threat judgment:

| Dimension | Judgment |
|---|---|
| Same problem | Narrower: updates BPF-owned program state, not arbitrary Linux-owned live OS objects. |
| Same mechanism | Very close: bulk copy, concurrent deltas, dependency order, and atomic cutover overlap directly. |
| Same metric | Close: zero downtime/continuity during stateful update. |
| Same setting | Yes for Linux eBPF, no for whole-OS ownership transfer. |

Consequence: bulk copy plus delta capture or dependency-ordered BPF cutover cannot be claimed as new by itself. The project must extend it to kernel-object authority/identity, arbitrary operation classes, errors/cycles, graph transformations, and a global correctness argument.

### Subsystem-specific Linux mechanisms

Primary sources:

- [sched_ext documentation](https://docs.kernel.org/scheduler/sched-ext.html) and [official scx repository](https://github.com/sched-ext/scx)
- [BPF LSM documentation](https://docs.kernel.org/bpf/prog_lsm.html)
- [HID-BPF documentation](https://docs.kernel.org/hid/hid-bpf.html)

Verified boundary:

- sched_ext lets BPF implement scheduling policy through a purpose-built scheduler class and supports safe fallback when the BPF scheduler exits or fails.
- BPF LSM supplies security-policy hooks inside the established Linux Security Module framework.
- HID-BPF lets verified BPF alter HID device behavior through a driver-specific framework.
- These are production-relevant runnable controls for scheduling, security, and driver slices, but each inherits subsystem-specific object ownership and lifecycle semantics from Linux.

Consequence: a “common runtime” must show a state/transaction/proof capability shared across these slices that their separate hook frameworks lack. Merely normalizing their APIs does not establish the thesis.

## Current Nearby Work (2024–2026)

### The eBPF runtime in Linux

Primary source: [The eBPF Runtime in the Linux Kernel](https://arxiv.org/abs/2410.00026).

The paper describes eBPF as a mature safe in-kernel runtime increasingly used to program complete kernel components, while working with rather than replacing Linux. It supports the project’s feasibility premise and simultaneously prevents broad claims that eBPF is newly capable of component-scale kernel functionality.

### MorphOS

Primary sources:

- [Author publication page](https://peter-okelmann.de/publication/morphos/)
- [Accepted CoNEXT 2025 paper](https://peter-okelmann.de/publication/morphos/morphos.pdf)

Verified facts:

- MorphOS embeds eBPF hookpoints in a Unikraft network-function system.
- It preserves state in maps across reconfiguration, loads/JIT-compiles replacement programs, performs out-of-band verification, and uses memory protection keys to isolate eBPF state and execution.
- It evaluates four network functions and compares Linux/Unikraft variants in VMs with real 10 Gb/s networking.

Boundary: it reconfigures network-function logic in a purpose-built unikernel. It does not transfer Linux-owned filesystem/task/address-space/device objects or progressively retire a running Linux kernel.

Consequence: avoid “first state-preserving verified eBPF OS reconfiguration.” Use MorphOS as a network-slice comparator and copy its safety/reconfiguration measurements.

### bpfCP

Primary sources:

- [King’s College London publication record](https://kclpure.kcl.ac.uk/portal/en/publications/bpfcp-efficient-and-extensible-process-checkpointing-via-ebpf/)
- [ACM DOI](https://doi.org/10.1145/3748355)

Verified facts: the SIGCOMM 2025 eBPF workshop paper uses eBPF to dump multiple kinds of in-kernel process state more efficiently and extensibly than `/proc`/special syscall paths. It targets checkpointing, snapshotting, and migration.

Boundary: it extracts state for checkpoint/restore; it does not replace the implementation that owns that state while the process continues.

Consequence: bpfCP is an absorbable extraction/measurement mechanism and a CRIU-adjacent control. It removes any broad claim that eBPF-based kernel-state extraction is itself new.

### vBPF

Primary source: [Virtualizing eBPF with Late-Binding, OSDI 2026](https://www.usenix.org/conference/osdi26/presentation/zhang-jing).

Verified facts:

- vBPF turns physical hooks into generic interposition points and binds a logical program after attributing an event to a tenant.
- It supplies constant-time dispatch and compiler-assisted state isolation for multi-tenant eBPF on Linux 6.12.
- It evaluates latency and PostgreSQL throughput under contention.

Boundary: late binding and state isolation are about secure multi-tenant coexistence, not migration of existing Linux object implementations or state.

Consequence: stable generic dispatch and isolated per-component state are no longer defensible novelty axes alone. vBPF is relevant to the dispatch baseline and multi-tenant authority threat model.

### Heimdall

Primary source: [Heimdall preprint, 2026](https://arxiv.org/abs/2605.25411).

Verified claims:

- The system translates legacy libbpf C programs to Rust/Aya, rejects unsafe escape hatches, and uses symbolic execution plus an SMT solver to prove per-program observable equivalence.
- The paper reports proved translations for 96 of 102 programs and identifies verifier-accepted source-level bugs.

Boundary:

- It migrates source implementations, not live runtime state or Linux-owned objects.
- It is a preprint as of this run; no official artifact repository was verified in the declared search.

Consequence: the project may use per-component equivalence checking, but cannot claim first formally checked migration of eBPF implementations in broad terms. Its distinct theory is live state/authority/trace composition across components.

## Typed Component Interfaces

### WebAssembly component model

Primary sources:

- [Official component-model specification repository](https://github.com/WebAssembly/component-model), reachable at `4142913deca2cb162925c95cbffc904a93a3bdf6`.
- [Official component-model design documentation](https://component-model.bytecodealliance.org/design/components.html)
- [Wasmtime documentation](https://docs.wasmtime.dev/) and [repository](https://github.com/bytecodealliance/wasmtime); v46.0.1 tag verified at `823d1b8f251494a06288194d0df746191f535ff7`.

Verified ideas:

- Components declare typed imports and exports through WIT.
- The Canonical ABI adapts language/runtime representations across component boundaries.
- Resource handles express opaque owned/borrowed resources and lifetimes.
- Components have non-shared core memories by default and can nest/compose.

Novelty boundary:

- Typed interface composition and resource handles are established standards work.
- The specification does not define live implementation replacement, concrete-state migration, application trace preservation, authority non-amplification, or Linux-object ownership transfer.

Consequence: use the component model as an interface/type precedent and implementation inspiration, never as evidence that the live-update theorem or runtime is already solved. The project must specify how resource identity, authority, state schemas, epochs, and failure interact beyond WIT/Canonical ABI.

### Bascule and Singularity

Primary sources:

- [Bascule EuroSys paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/bascule_eurosys13.pdf)
- [Singularity project](https://www.microsoft.com/en-us/research/project/singularity/)
- [Singularity software-stack paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/osr2007_rethinkingsoftwarestack.pdf)

Verified boundary:

- Bascule demonstrates narrow OS-independent binary interfaces and adaptation across library OS/host combinations, including checkpoint/file translation.
- Singularity uses typed behavioral contracts on communication channels and a capability-like manifest/process model to constrain component interaction.
- Neither demonstrates progressive live migration of active Linux object graphs.

Consequence: typed interfaces and behavioral channel contracts should be cited foundations. A new contract must concern live state/authority/refinement under replacement, not merely restate typed communication.

## Formal Correctness And Authority

### Existing ingredients

Primary sources:

- [seL4 comprehensive formal verification](https://sel4.org/Research/pdfs/comprehensive-formal-verification-os-microkernel.pdf) and [l4v proof repository](https://github.com/seL4/l4v)
- [CHERI formal model](https://www.cl.cam.ac.uk/~pes20/cheri-formal.pdf)
- [Assume-guarantee component refinement](https://qav.cs.ox.ac.uk/papers/CJK14.pdf)
- [Safe dynamic software updating](https://mhicks.me/papers/hayden12dsucorrect.html)
- [Proteus transactional version consistency](https://www.cs.ucr.edu/~neamtiu/pubs/popl08neamtiu.pdf)
- [Contextual trace refinement for concurrent objects](https://arxiv.org/abs/1603.01412)
- [Linux Kernel Memory Model](https://github.com/torvalds/linux/tree/master/tools/memory-model) and RCU torture tests in the Linux source tree

Verified implications:

- Functional refinement from abstract specification to executable OS and authority-confinement properties can be machine checked at system scale (seL4/l4v).
- Capability monotonicity/non-forging foundations exist in CHERI formalization and capability-security work.
- Assume-guarantee and contextual-refinement frameworks already compose component/object behavior under environments and concurrency.
- Client-oriented dynamic-update specifications already define correctness across old/new versions and state transformation.
- Transactional version consistency already prevents an operation from observing an unsafe mixture of versions.
- Linux supplies established weak-memory and RCU adversarial tests for implementation-level epoch/reclamation reasoning.

Novelty boundary:

None of trace refinement, linearizability, assume-guarantee composition, state transformation, version consistency, authority confinement, or capability monotonicity is new. A publishable theory contribution must provide a new integrated theorem for a transformation class that matters to the artifact.

### Remaining theorem target

The strongest defensible theory target found by this survey is:

- a live directed graph of OS objects/providers, not one isolated module;
- stable externally visible resource identities and declared abstract state;
- a rewrite that may replace, split, merge, or rewire providers;
- concurrent operations linearized to old or new epochs while bulk state and deltas transfer;
- an explicit authority relation that cannot grow except through a separately authorized grant;
- assume/guarantee conditions for edges and global invariants that cross objects;
- failure at any stage with a proof of rollback/commit atomicity and reclamation safety;
- contextual trace refinement for unchanged applications;
- an executable witness relation tying model events and authority edges to KVM tracing.

This is an inference from the conjunction of the verified sources, not a claim that no abstract formalism could express it. Novelty depends on a concrete new rule/theorem, mechanization, counterexamples to weaker rules, and connection to the system.

## Artifact Verification Evidence

Repository reachability was checked with read-only `git ls-remote` on 2026-08-15. Revisions are evidence anchors, not a promise that every artifact will build.

| Artifact | Official URL | Verified revision/ref | Role | Reproduction judgment |
|---|---|---|---|---|
| Linux | https://github.com/torvalds/linux | HEAD `15ef2f78c49d20d53ec7c0f1c9b40b02e089f2d6` | Current docs/selftests and upstream control | Runnable, but experiment uses the project’s pinned fork |
| Project Linux fork | https://github.com/eunomia-bpf/ebpfos-linux | local submodule `4e9093d9b718f527f34a7cb7c0dedf9a48f18169` | Same-KVM baseline and mechanism | Required; custom/private remote access may vary |
| Theseus | https://github.com/theseus-os/Theseus | HEAD `1fbfe567075a65ed749b6680db1aeb538819c70c`; `osdi20ae` `ec634bc4c5de747a4ea905d20e7695a652e4c9ed` | Live-evolution artifact/protocol | Runnable in documented environment; medium/high cost |
| Bento | https://gitlab.cs.washington.edu/sm237/bento | `feaf2d529251bdd94d38bf6f65cd3132e3a40187` | Stateful Linux filesystem baseline | Reachable; historical toolchain/kernel risk high |
| MINIX | https://github.com/Stichting-MINIX-Research-Foundation/minix | `4db99f4012570a577414fe2a43697b2f239b699e` | Service-update/rollback protocol | Reachable; x86/LLVM historical setup risk high |
| K42 mirror | https://github.com/jimix/k42 | `0974d1cd792242eefd1ffb201b16555e573a768b` | Conceptual protocol only | Non-official, PowerPC-era, very high risk |
| libbpf | https://github.com/libbpf/libbpf | HEAD `f7081a6baf3f54949aacb8c2fc11bb30783b83e9`; v1.7.0 `f5dcbae736e5d7f83a35718e01be1a8e3010fa39` | Production BPF update/map baseline | Low risk |
| scx | https://github.com/sched-ext/scx | `558aa09887a51420ef30c97924454e07c221d149` | Scheduler slice control | Medium; depends on kernel config/version |
| WebAssembly component model | https://github.com/WebAssembly/component-model | `4142913deca2cb162925c95cbffc904a93a3bdf6` | Interface/resource precedent | Low for spec/examples |
| Wasmtime | https://github.com/bytecodealliance/wasmtime | HEAD `bc2f967927f9f0e839095a752bf554c4a09fdd13`; v46.0.1 `823d1b8f251494a06288194d0df746191f535ff7` | Production component implementation reference | Low/medium |
| l4v | https://github.com/seL4/l4v | `f49402738d48a902c2426be7ee4a8c4d5ef3ca2d` | Proof architecture/reference | High expertise and build cost, but maintained |
| seL4 | https://github.com/seL4/seL4 | v16.0.0 peeled to `6e7c3b733d296cfd88d5fbf635c96e447a882374` | Verified OS/capability precedent | Maintained; not a direct runtime baseline |

The current Wasmtime HEAD and v46.0.1 tag are evidence anchors only. Experiment design should choose and freeze one version if it admits that optional comparison.

## External Experiment Assets

Official assets verified with read-only remote lookup:

| Asset | Official source | Verified revision | What it tests | Accepted use in this project | Required glue |
|---|---|---|---|---|---|
| Linux Test Project | https://github.com/linux-test-project/ltp | `d76cc07de59f708a9d94169365338f814d4e2ab6` | Linux UAPI/system-call behavior | Application-visible compatibility before/during/after replacement | Select tests inside the declared replaced-path closure and retain exact configs |
| xfstests | https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git | `acb6d4cb84205a8e3f19ca470cfcf7bf6d93a509` | Filesystem correctness, crash, and edge cases | Storage/filesystem state and failure oracle | Map each admitted case to supported operations; fixed KVM disk image |
| fio | https://github.com/axboe/fio | `1de4a3dc5d10a0107b51c496dc96a07f58bdc5c9` | Storage workload/latency and verification | Continuous writes, mixed I/O, data verification, state-size/write-rate sweeps | Freeze job files and durability mode |
| Filebench | https://github.com/filebench/filebench | `22620e602cbbebad90c0bd041896ebccf70dbf5f` | Application-derived filesystem workloads | Macrobenchmark throughput/tails during cutover | Freeze workload personality and cache state |
| packetdrill | https://github.com/google/packetdrill | `2c4001c4d6fc04a3bbd01d4b92be62717a37648a` | Network protocol behavior and timing | Socket/state continuity and exact protocol oracle | Add replacement trigger points and KVM network setup |
| kvm-unit-tests | https://gitlab.com/kvm-unit-tests/kvm-unit-tests | `f20b0b8d3373ab489ef3ed9f2ebdf6839bcddd9c` | KVM/architecture/device primitives | Native nucleus and virtio/device cutover checks | Select tests affected by replaced path; no claim of full device coverage |
| CRIU | https://github.com/checkpoint-restore/criu | `91d552257809d0e5c7148190e9aa0372f13b76a0` | Process/kernel state checkpoint/restore | Restart-with-state baseline and bpfCP-adjacent comparison | KUP-style kernel/provider switch orchestration |

Linux-tree assets to use at the pinned project revision:

- `tools/testing/selftests/bpf`
- `tools/testing/selftests/livepatch`
- `tools/testing/selftests/liveupdate`
- `tools/testing/selftests/sched_ext`
- `tools/memory-model`
- RCU torture suites under `tools/testing/selftests/rcutorture` or the exact equivalent in the pinned tree.

The experiment gate must verify the exact paths/config support in the custom fork; their presence in upstream is not proof they build in the fork.

## Accepted Protocols By Research Question

### RQ1: theory

Accepted precedents:

- seL4 proof refinement layers and authority-confinement argument.
- CHERI capability monotonicity/non-forging formalization.
- Client-oriented dynamic-update correctness and transactional version consistency.
- Contextual trace refinement and assume-guarantee composition.
- Linux memory-model litmus and RCU torture for epoch/reclamation counterexamples.

Reuse:

- Separate abstract behavior, implementation relation, authority relation, concurrency/version condition, and environment assumptions.
- Construct machine-checked counterexamples showing why local state equality, per-function quiescence, or per-object linearizability alone is insufficient.
- Generate runtime trace assertions from model events and authority edges.

### RQ2: mechanism

Accepted precedents:

- Theseus live IPC, scheduler/runqueue, Ethernet/network/driver evolution.
- Bento state-layout-changing filesystem update with concurrent synchronized writes.
- PROTEOS isolated state transfer, state validation, and rollback.
- BPF Map Tracing bulk copy/delta capture/dependency switching.
- Linux maintained BPF/livepatch/live-update/sched_ext selftests.

Reuse:

- Preserve stage-by-stage update latency and disruption measurements.
- Exercise concurrent state mutation and dependency ordering.
- Inject failures in preparation, bulk copy, delta capture, validation, cutover, draining, and reclaim.
- Run the same typed object/transaction path across at least filesystem and one coupled network/scheduler/device path.

### RQ3: provider retirement

Accepted precedents:

- K42 lazy conversion and explicit old-code non-invocation/reclamation.
- KUP application continuity across kernel replacement.
- Bento application-visible Linux upgrade.

External assets:

- LTP for unchanged UAPI behavior.
- xfstests/fio/Filebench for stateful filesystem/storage behavior.
- packetdrill for exact socket/protocol state.
- kvm-unit-tests for declared low-level KVM/device paths.

Required new evidence:

- A real continuously running application retains original process and object identifiers.
- Complete instrumentation accounts for control flow, state reads/writes, allocation/free, callbacks/interrupts, and authority edges into every retired provider in the declared workload closure.
- A native oracle and shadow execution validate exact outputs/final state.
- The paper reports what remains in the native nucleus and why it is irreducible, avoiding a false claim that no Linux-derived/native code remains anywhere.

### RQ4: practicality

Accepted precedents:

- K42 real maintenance changes and ReAIM under lazy update.
- Theseus stage latency, fault recovery, and LMBench.
- Bento synchronized-write and real filesystem/application workloads.
- PROTEOS 50-update engineering-effort study and repeated updates.

External assets:

- fio/Filebench, xfstests, LTP, packetdrill, standard server/network workloads, and KVM/virtio tests.

Required reporting:

- fixed KVM CPU/RAM/device/image configuration;
- exact kernel, loader, verifier/JIT, and workload versions;
- warm-up, duration, repetitions, variance/confidence intervals;
- throughput, tail latency, disruption, state bytes, write rate, transfer time, delta backlog, validation cost, drain time, rollback time, CPU/memory overhead, and engineering effort;
- unsupported operations and incomplete provider coverage.

## Novelty, Baseline, And Experiment Impact

Novelty:

- eBPF is an implementation vehicle, not a novelty claim. Program replacement, persistent state, subsystem-scale policy, isolation, state extraction, and even per-program verified migration all have current precedents.
- WebAssembly-style typed imports/exports and resource handles are established. The project’s contribution must be live identity/state/authority semantics and replacement proof, not a new syntax for typed interfaces.
- Formal ingredients are established. The theory contribution must be a new integrated rule/theorem for concurrent topology-changing graph replacement and must be mechanized.
- The strongest unverified conjunction remains running commodity Linux progressively transferring live object ownership across subsystems to verified components, with unchanged application objects and complete retired-provider evidence.

Baseline impact:

- Production `BPF_LINK_UPDATE` plus map reuse is mandatory.
- BPF Map Tracing is a mandatory protocol/control for layout-changing state.
- sched_ext/scx, BPF LSM, and HID-BPF are mandatory per-slice controls.
- MorphOS is a network reconfiguration comparator; bpfCP/CRIU are state-extraction/checkpoint alternatives; vBPF is a dispatch/isolation comparator; Heimdall is a formal per-program equivalence precedent.
- The WebAssembly component model and Wasmtime are reference implementations, not main performance baselines unless the component interface itself becomes a measured contribution.

Experiment impact:

- Include concurrent map lookup/update/delete and local-storage-like state, dependency cycles, and explicit migration errors so the system strictly exceeds the BPF Map Tracing protocol’s known boundary.
- Compare the common runtime against each specialized Linux mechanism on its own valid slice and then demonstrate a coupled transaction they cannot express jointly.
- Connect the proof to emitted trace/authority evidence; do not present an unrelated theorem next to a KVM demo.

## Alternatives Not Adopted

- Claim “a WebAssembly component model for the OS.” Not adopted as the thesis because typed components/resource handles are prior standards and the user requires live Linux replacement. The component model remains an interface inspiration.
- Claim “verified eBPF code migration.” Not adopted because Heimdall already makes a close per-program claim; the project targets live state and global application behavior.
- Claim “state-preserving eBPF reconfiguration.” Not adopted because MorphOS and BPF map mechanisms cover narrower versions. The larger claim is cross-subsystem Linux-object ownership transfer.
- Replace the common runtime with independent sched_ext/LSM/HID hooks. Not adopted because it cannot derive one graph/transaction/refinement model and violates the requested cross-OS mechanism.
- Treat capability safety as memory safety. Not adopted because authority preservation is a stronger semantic relation; verifier acceptance or memory isolation alone does not prove non-amplification.

## Tree And Search-Strategy Changes

- The search expanded from production BPF link/map APIs to BPF Map Tracing after ordinary map reuse proved too weak a threat.
- The current-work sweep added MorphOS, bpfCP, vBPF, and Heimdall, which narrowed allowable “first” language around eBPF state, isolation, extraction, and verification.
- The component branch expanded from WebAssembly interfaces to Bascule and Singularity because binary adaptation and behavioral contracts are closer to the proposed boundary semantics.
- The theory branch changed from “prove trace preservation” to an explicit conjunction of trace, authority, concurrency, failure, and graph topology, because each isolated property has established formal literature.
- Artifact verification separated historical protocol baselines from credible same-KVM numerical baselines.

## Canonical Updates

`docs/background-related-work.md` now includes:

- BPF Map Tracing, MorphOS, bpfCP, vBPF, and Heimdall in the current threat boundary;
- production BPF update/maps and subsystem-specific controls as mandatory comparisons;
- WebAssembly component model, Bascule, and Singularity as interface/contract precedents;
- seL4/l4v, CHERI, dynamic-update correctness, version consistency, and contextual refinement as non-novel ingredients;
- exact artifact/benchmark revisions and accepted protocols for all four research questions.

## Remaining Uncertainty

- No merged upstream descendant of BPF Map Tracing was found under the searched names. Experiment design should inspect the exact pinned kernel for similar map-migration facilities before implementing a control.
- MorphOS code was linked from the author page in search results but its exact public repository/revision was not verified in this run; retain paper-level comparison unless a reproducible official artifact is resolved.
- Heimdall artifact availability and peer-review status remain uncertain; treat it as a current primary preprint, not a mandatory runnable baseline.
- Wasmtime and the component-model specification are moving targets; the verified revisions are adequate for this survey, but an admitted runtime comparison must freeze one mutually compatible pair.
- Authority non-amplification for Linux credentials, namespaces, LSM state, file/socket capabilities, DMA/IOMMU, and interrupts may require distinct concrete relations even if the abstract theorem is uniform. Experiment design must not assume one toy capability covers them.

## Next Node

`03-coverage-verdict-and-experiment-handoff.md` consolidates same-claim risk, baseline admission roles, falsifiers, mandatory external protocols/assets, and the exact handoff to `research-experiment-design`.
