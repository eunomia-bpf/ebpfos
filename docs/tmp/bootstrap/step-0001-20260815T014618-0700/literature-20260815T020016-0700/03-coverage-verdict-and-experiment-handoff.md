# Coverage Verdict And Handoff To Experiment Design

Run: orchestrated BOOTSTRAP literature grounding
Completed: 2026-08-15T02:08:19-07:00
Parents: `00-claim-boundary-and-search-tree.md`, `01-dynamic-os-and-live-update-threats.md`, `02-ebpf-components-contracts-and-assets.md`

## Objective

Close the declared literature loop, state the same-claim risks without shrinking the requested thesis, and hand `research-experiment-design` a finite set of competing scientific positions, runnable artifacts, accepted protocols/assets, falsifiers, and one highest-value KVM experiment candidate.

## Declared Coverage Boundary And Completion Decision

The completed branches are:

- object-, component-, service-, subsystem-, and whole-kernel live update;
- clean-slate OS, microkernel, Linux subsystem, running Linux, eBPF, and unikernel settings;
- stable indirection, state transfer, layout change, quiescence/epochs, concurrent delta capture, dependency switching, rollback, and reclamation;
- typed interfaces/resources, capability authority, behavioral contracts, dynamic-update correctness, contextual trace refinement, and compositional reasoning;
- old-code/provider retirement metrics;
- current 2024–2026 eBPF and Linux mechanisms;
- official artifacts and accepted external test assets for all four research questions.

Coverage is sufficient for the bootstrap decision because each candidate claim has at least one verified strongest same-problem source, strongest same-mechanism source, same-setting source, and accepted evaluation protocol. Residual uncertainties concern artifact reproducibility and unpublished work, not whether another query is needed before choosing the first experiment.

## Claims And Final Same-Claim Risk

### Claim 1

Name-free claim: stable live object identity, state, and authority survive implementation/representation replacement; per-call version boundaries and local refinement compose to global application trace preservation.

Risk: **High**.

Why:

- K42 covers per-resource stable references, state conversion, lazy replacement, interface adaptation, and old-code retirement.
- Theseus covers dependency rewriting and live core-component state evolution.
- PROTEOS covers transactional component replacement, automatic transfer/checking, and rollback.
- Trace refinement, dynamic-update correctness, version consistency, assume-guarantee reasoning, and authority confinement exist separately.

Defensible larger target:

- machine-check a rule for concurrent **graph** replacement with split/merge/rewire transformations;
- combine contextual trace refinement, authority non-amplification, failure atomicity, and safe reclamation;
- expose proof obligations as runtime witnesses checked in KVM.

### Claim 2

Name-free claim: a running commodity Linux workload progressively transfers live objects across OS subsystems into one verified/sandboxed component runtime without application modification or restart.

Risk: **High**.

Why:

- K42 and Theseus already show broad dynamic OS replacement in purpose-built systems.
- Bento shows state-layout-changing live replacement in Linux for filesystems.
- Linux livepatch, live-update orchestration, kexec handover, and KUP/CRIU cover current function, resource, kernel, and application continuity alternatives.
- Specialized eBPF frameworks cover multiple subsystem slices.

Defensible larger target:

- begin with **already-live Linux-owned objects**, not a Linux-compatible clean-slate OS;
- transfer ownership rather than leave every operation mediated by a permanent Linux provider/hook;
- use one object/transaction/proof model across coupled filesystem, network, memory/scheduling/security, storage, and device paths;
- preserve the original application process and object identities.

### Claim 3

Name-free claim: after cutover, covered operations make zero use of retired Linux providers while correctness, authority, identities, and continuity hold in KVM.

Risk: **Medium** and the strongest defensible gap.

Why:

- K42 explicitly eliminates old-code invocation for converted objects and can reclaim old modules, so “retire old code” alone is prior art.
- No verified public primary source starts with running commodity Linux, incrementally migrates live Linux-owned objects into eBPF components across subsystems, preserves unchanged application objects, and supplies complete post-cutover control-flow/state/allocation/authority accounting.

Required strengthening:

- define a falsifiable workload closure;
- account for callbacks, interrupts, deferred work, memory management, allocation/free, state reads/writes, and authority edges, not only top-level function entries;
- show completeness of instrumentation and a proof-to-trace correspondence;
- state exactly what remains in the small native nucleus.

## Overall Novelty Verdict

Overall same-claim risk is **high**, but the requested ambition remains viable as a larger conjunction. The literature does not justify retreating to a small hook or one subsystem. It requires a stronger result:

> A running commodity Linux system transfers a coupled graph of already-live OS objects, state, and authority into verified components through a concurrent, failure-atomic, machine-checked graph rewrite; the unchanged application continues, and complete KVM evidence shows that the retired Linux providers are no longer used for the declared workload.

This sentence is a name-free synthesis of the author’s existing thesis, not a replacement thesis or coined contribution name.

## Source Verification Used For This Decision

No new search query was issued in this consolidation node. It rechecked the decision against the primary sources admitted by the preceding nodes:

- [K42 2007](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/) for per-object/lazy update and old-code retirement.
- [Theseus OSDI 2020](https://www.usenix.org/conference/osdi20/presentation/boos) for core-component evolution and its artifact.
- [Bento FAST 2021](https://www.usenix.org/conference/fast21/presentation/miller) for Linux filesystem layout-changing live update.
- [PROTEOS ASPLOS 2013](https://www.minix3.org/docs/conf/asplos-2013.pdf) for transactional process-level update, automated state management, and rollback.
- [Linux livepatch](https://docs.kernel.org/livepatch/livepatch.html), [live-update orchestration](https://www.kernel.org/doc/html/latest/core-api/liveupdate.html), and [kexec handover](https://cdn.kernel.org/doc/html/latest/core-api/kho/index.html) for the current upstream comparison boundary.
- [KUP ATC 2016](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf) for application preservation across a kernel switch.
- [BPF Map Tracing](https://lpc.events/event/11/contributions/942/) for stateful layout-changing BPF program update under concurrent writes.
- [MorphOS](https://peter-okelmann.de/publication/morphos/), [bpfCP](https://doi.org/10.1145/3748355), [vBPF](https://www.usenix.org/conference/osdi26/presentation/zhang-jing), and [Heimdall](https://arxiv.org/abs/2605.25411) for current eBPF reconfiguration/state/isolation/verification boundaries.
- [WebAssembly component model](https://github.com/WebAssembly/component-model), [seL4/l4v](https://github.com/seL4/l4v), [CHERI formal model](https://www.cl.cam.ac.uk/~pes20/cheri-formal.pdf), [dynamic-update correctness](https://mhicks.me/papers/hayden12dsucorrect.html), and [contextual trace refinement](https://arxiv.org/abs/1603.01412) for the non-novel interface and proof ingredients.

## Competing Scientific Positions

Experiment design should choose baselines by position, not by paper count.

| Position | Representative baseline | What it says | Result that would weaken/falsify the project |
|---|---|---|---|
| Keep Linux as the permanent implementation | Pinned native Linux | Dynamic replacement is unnecessary overhead; specialization can remain within Linux. | It matches all functional/failure goals and replacement overhead or complexity is unjustifiable. |
| Replace the whole machine/kernel at a boundary | Reboot/kexec | Coarse replacement is operationally sufficient. | Downtime/state loss is comparable to the proposed mechanism for target workloads. |
| Patch code while preserving the kernel | Linux livepatch | Function-level version consistency is enough. | It expresses the same state/layout/authority change and matches continuity/performance. |
| Preserve selected resources across a kernel switch | Linux live-update orchestration/kexec handover | A supported handover ABI is enough; per-object epochs are unnecessary. | It covers the same objects/workload with comparable downtime, scope, and effort. |
| Stop and reconstruct applications | CRIU/KUP-style checkpoint/restore | Restart-with-state is simpler than continuous object migration. | It preserves the declared identity/behavior and matches disruption/failure recovery. |
| Update only BPF programs and their own state | `BPF_LINK_UPDATE`, pinned/reused maps, BPF Map Tracing protocol | Existing BPF update machinery already handles stateful change. | It handles the same schema/concurrency/failure cases without Linux-object ownership transfer. |
| Use the specialized Linux extension for each slice | sched_ext/scx, BPF LSM, HID-BPF, native module paths | A common runtime adds no useful cross-subsystem semantics. | Per-slice controls match functionality/effort and no coupled transaction is demonstrated. |
| Build a dynamic OS from scratch | K42, Theseus, PROTEOS/MINIX | Clean-slate object/component architectures already solve live evolution. | The project cannot show a material running-Linux start, graph/proof, or provider-retirement delta. |

## Mandatory Baseline Admission Handoff

Final admission belongs to `research-experiment-design`. The following information must be carried into its preflight.

### Same-KVM numerical main baselines

#### Pinned native Linux

- Artifact: project kernel submodule `4e9093d9b718f527f34a7cb7c0dedf9a48f18169`.
- Visible information: full workload and native implementation.
- Tuning budget: exactly the same KVM CPU, RAM, devices, disk image, kernel config, application config, warm-up, duration, and instrumentation; replacement disabled.
- Protocol: run identical operation traces; measure throughput, tails, CPU, memory, errors, and provider-path counts.
- Risk: low.
- If it wins: quantify the cost of the stronger replacement/extinction property; do not hide overhead.

#### Reboot and kexec

- Artifact: same old/new kernel images and upstream/pinned kexec support.
- Visible information: kernel images and declared state/restart policy.
- Tuning budget: equivalent preloading, storage, and initialization; no artificial sleeps.
- Protocol: apply the same semantic change; measure app-visible outage, lost connections/operations, identity/state reconstruction, and recovery.
- Risk: low.
- If it matches: the fine-grained migration motivation is weakened.

#### Linux livepatch

- Artifact: exact project fork and [`tools/testing/selftests/livepatch`](https://github.com/torvalds/linux/tree/master/tools/testing/selftests/livepatch).
- Visible information: patch and state/interface constraints.
- Tuning budget: same expressible change and workload; representative shadow-variable/system-state use.
- Protocol: patch during adversarial calls and measure consistency, latency, state, and failures.
- Risk: medium due to whether the chosen change is expressible.
- Fairness: report unsupported layout/authority transformations instead of forcing a nonsensical patch.
- If it matches: the new stateful mechanism is unnecessary for that slice.

#### Linux live-update orchestration and kexec handover

- Artifact: exact project fork, [`tools/testing/selftests/liveupdate`](https://github.com/torvalds/linux/tree/master/tools/testing/selftests/liveupdate), and [official kexec handover protocol](https://cdn.kernel.org/doc/html/latest/core-api/kho/index.html).
- Visible information: selected resource state and handover metadata.
- Tuning budget: same KVM/VFIO devices, state volume, kernel images, and failure timing.
- Protocol: preserve a supported resource across kernel switch; compare scope, identity semantics, downtime, rollback, and effort.
- Risk: medium/high because support is evolving and resource-specific.
- If it matches: the project needs a stronger incremental/coupled/proof result.

#### CRIU/KUP-style preservation

- Artifact: [CRIU](https://github.com/checkpoint-restore/criu) at `91d552257809d0e5c7148190e9aa0372f13b76a0`; [KUP protocol](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf).
- Visible information: application memory and kernel-exposed file/socket/process state.
- Tuning budget: same state size, equal pre-copy/storage budget, and optimized restore.
- Protocol: checkpoint, switch provider/kernel, restore; compare downtime, PID/fd/socket semantics, exact outputs, and fallback.
- Risk: medium; KUP-specific code may need minimal declared glue.
- If it matches all declared properties: per-object migration complexity is not justified.

#### Production BPF update and state continuity

- Artifact: [libbpf v1.7.0](https://github.com/libbpf/libbpf) at `f5dcbae736e5d7f83a35718e01be1a8e3010fa39`, `BPF_LINK_UPDATE`, pinned/reused maps.
- Visible information: BPF program, attachment, map schemas, and state.
- Tuning budget: equal verifier/JIT mode, map sizes, update rates, and cutover timing.
- Protocol: same-layout program replacement plus layout-changing comparison; concurrent lookup/update/delete, failure, and rollback.
- Risk: low for production path.
- If it matches: the runtime has no contribution for BPF-owned state; the claim must be Linux-object ownership/graph proof.

### Slice numerical controls

#### Bento filesystem update

- Artifact: [official repository](https://gitlab.cs.washington.edu/sm237/bento) at `feaf2d529251bdd94d38bf6f65cd3132e3a40187`.
- Visible information: filesystem semantic state and transform.
- Tuning budget: paper-compatible historical VM for reproduction; matched KVM disk, workload, sync/durability mode, and threads for project comparison.
- Protocol: provenance layout change, ten-thread 64 KiB synced writes, tar/untar/grep/git clone; then the same project path.
- Risk: high due to historical kernel/toolchain.
- If unavailable: retain as citation/protocol and reproduce the decisive state/layout workload faithfully against native ext4; do not claim Bento numerically.

#### sched_ext/scx, BPF LSM, and HID-BPF

- Artifacts: [sched_ext docs](https://docs.kernel.org/scheduler/sched-ext.html), [scx](https://github.com/sched-ext/scx) at `558aa09887a51420ef30c97924454e07c221d149`, [BPF LSM](https://docs.kernel.org/bpf/prog_lsm.html), [HID-BPF](https://docs.kernel.org/hid/hid-bpf.html).
- Visible information: the context each official subsystem interface exposes.
- Tuning budget: equal policy/component logic, privileges, verifier/JIT, and workloads.
- Protocol: compare only within each mechanism’s valid slice, then exercise one coupled transaction spanning at least two slices.
- Risk: medium due to kernel config/version and device availability.
- If they match: the common runtime must win through state ownership, coupled transactions, proof, or engineering effort.

### Protocol/artifact comparisons

#### Theseus

- Artifact: [`osdi20ae`](https://github.com/theseus-os/Theseus/tree/osdi20ae) at `ec634bc4c5de747a4ea905d20e7695a652e4c9ed`.
- Budget: documented 10–12 hours and artifact defaults.
- Protocol: IPC with in-flight messages, scheduler/runqueue, Ethernet/network/driver evolution, and fault recovery.
- Risk: medium/high.
- Fairness: compare protocol stages, supported transformations, disruption, and fault semantics; do not claim cross-OS application throughput equivalence.

#### K42

- Artifact: published USENIX papers; obsolete non-official mirror at `0974d1cd792242eefd1ffb201b16555e573a768b`.
- Protocol: global object indirection, common state representation, factories, lazy per-object conversion, interface adaptation, and old-module reclamation; reproduce a layout change and explicitly exceed the unsupported one-to-many object transformation.
- Risk: very high for execution, low for conceptual comparison.
- Fairness: citation/protocol comparison is mandatory even if numerical reproduction is impossible.

#### PROTEOS/MINIX

- Artifact: [MINIX repository](https://github.com/Stichting-MINIX-Research-Foundation/minix) at `4db99f4012570a577414fe2a43697b2f239b699e` and official documentation/paper.
- Protocol: state predicate, isolated new implementation, transfer/checking, stable endpoint switch, injected failure, hot rollback, and multi-component transaction.
- Risk: high for historical execution.
- Fairness: compare semantics and manual effort; avoid modern numerical claims if the artifact environment is not comparable.

### Controls and ablations

- Shadow execution against native Linux as an oracle/control.
- Disable concurrent delta capture: should expose lost/duplicated updates or longer stop time.
- Disable authority checking: should allow a crafted over-privileged transfer/component to pass unless another mechanism prevents it.
- Disable transactional rollback: should expose partial state/authority after injected failure.
- Independent per-object epochs versus a coordinated multi-object transaction: should expose a coupled invariant violation if global coordination is actually necessary.

Only these load-bearing ablations are admitted; component-count or syntax ablations that cannot distinguish the mechanism are not recommended.

## Highest-Value First KVM Experiment Candidate

Experiment design should test this candidate against implementation feasibility and admit it only if the full protocol can run. It is intentionally stronger than a stateless hook or a Bento-like isolated filesystem update.

### Real workload

Run an unmodified stateful server in KVM whose client-visible operation couples a live network connection to durable file state—for example, a pinned Redis release with append-only persistence, or another established server with equivalent visible commit semantics. Keep the original process, PID, listening and accepted socket descriptors, open persistence-file descriptor, and relevant mapped/buffered state alive throughout.

The exact application must be selected by experiment design based on a transparent, reproducible oracle and a tractable declared path closure. A small custom demo is insufficient as the sole result; it may precede the real workload only as bring-up.

### Replacement sequence

1. Begin with the declared file/network operation path owned by native Linux.
2. Transfer a coupled set of live file/storage and socket/network objects to first verified eBPF component implementations while client requests and persistence writes continue.
3. Replace those components with a second version whose concrete state layout and at least one graph edge/topology differ.
4. Inject failures independently during preparation, bulk copy, delta capture, validation, cutover, drain, and reclaim; show rollback to the prior committed epoch.
5. Complete a successful cutover and continue workload long enough to detect deferred callbacks/interrupts/work.
6. Demonstrate zero calls, state accesses, allocations/frees, callbacks, and authority use in every retired Linux provider inside the declared workload closure.

If file plus network is infeasible for the first admitted experiment, the fallback is a coupled open-file/inode/address-space/storage graph under a real database or Filebench workload, with a one-to-many provider rewrite. It may establish RQ1/mechanism evidence but cannot, by itself, satisfy the paper’s cross-subsystem RQ2/RQ3 claims.

### Minimal theory artifact bound to the experiment

Mechanize:

- an abstract trace containing request acceptance, state transition, durable commit, and reply;
- stable application-visible resource handles;
- old/new concrete-state relations plus bulk/delta transfer;
- an authority relation for file/socket/storage operations;
- per-call epoch linearization and a multi-object commit condition;
- failure/rollback and safe reclamation;
- a graph rewrite that changes at least one provider edge or splits one provider responsibility;
- a theorem that the transformed implementation contextually refines the abstract trace without authority amplification.

The proof must generate or consume the same event identifiers emitted by the KVM runtime. A disconnected toy proof is not sufficient.

### Falsifiers

Reject the hypothesis or reopen the model if any occurs without a violated stated assumption:

- a request/operation is lost, duplicated, reordered beyond the application contract, or acknowledged without the required durable state;
- the final external oracle differs from native execution;
- a caller observes a mixed old/new operation that violates the abstract trace;
- any capability/credential/object authority grows during transfer without an explicit authorized grant;
- rollback resumes an inconsistent epoch or leaks new-version state/authority;
- any retired provider entry/state/allocation/callback/authority edge occurs post-cutover in the declared closure;
- instrumentation cannot establish that its provider coverage is complete;
- the same behavior is achieved by livepatch, live-update orchestration/kexec handover, CRIU/KUP, or production BPF update with comparable or lower cost;
- the implementation requires application modification or object recreation contrary to the claim.

### Metrics

Correctness and continuity:

- exact operation IDs and exactly-once outcomes;
- unchanged PID/fd/resource handles where Linux promises stable observability;
- client-visible response and persistent-state oracle;
- protocol state before/during/after each epoch;
- authority sets before/after and denied-operation tests;
- rollback success and leaked-state/resource checks.

Migration:

- total state bytes, dirty/write rate, bulk-copy time, delta backlog, validation time, cutover pause, drain/reclaim time, and rollback time;
- fraction of objects migrated lazily/eagerly and worst cold-object first access;
- dependency graph size and number/type of rewritten edges.

Practicality:

- throughput and p50/p95/p99/p99.9 latency before/during/after migration;
- CPU, memory, verifier/JIT, tracing, and proof-check overhead;
- failure-recovery time and success rate;
- component/transformer/glue lines changed plus developer time/annotations;
- native nucleus size and remaining Linux/provider path count.

Retirement:

- post-cutover retired-provider control-flow entries;
- reads/writes of retired provider-owned state;
- allocations/frees through retired allocators/types;
- deferred work, callback, interrupt, DMA/IOMMU, and device-path entries;
- authority/capability edges into retired providers;
- instrumentation coverage proof or audit for the declared workload closure.

### Accepted External Protocols And Assets

Use rather than replace with bespoke microbenchmarks:

- LTP `d76cc07de59f708a9d94169365338f814d4e2ab6` for Linux UAPI behavior.
- xfstests `acb6d4cb84205a8e3f19ca470cfcf7bf6d93a509` and fio `1de4a3dc5d10a0107b51c496dc96a07f58bdc5c9` for filesystem/storage correctness and verified continuous I/O.
- Filebench `22620e602cbbebad90c0bd041896ebccf70dbf5f` for application-derived filesystem workloads.
- packetdrill `2c4001c4d6fc04a3bbd01d4b92be62717a37648a` for socket/protocol semantics.
- kvm-unit-tests `f20b0b8d3373ab489ef3ed9f2ebdf6839bcddd9c` for selected KVM/device primitives.
- Linux BPF/livepatch/live-update/sched_ext selftests and memory-model/RCU torture at the pinned kernel revision.
- Theseus, Bento, K42, and PROTEOS protocols exactly as specified above.

Custom code is acceptable only for:

- migration triggers and declared component implementations;
- proof-to-runtime event IDs and provider-coverage tracing;
- minimal adapters to run official workloads in the fixed KVM image;
- fault injection at the defined migration stages.

## Experiment Admission Gates

Before spending on a long run, experiment design should require:

1. **Artifact preflight:** KVM boots the pinned project kernel; native workload and external oracle pass; relevant upstream selftests pass or documented failures are understood.
2. **Baseline preflight:** native Linux, production BPF update, and at least the directly expressible Linux update baseline run on the same image; historical artifacts are classified numerical or protocol-only based on real build attempts.
3. **Theory preflight:** the abstract operation/state/authority relation and falsifiers are explicit; at least one weaker rule has a machine-checked counterexample.
4. **Path-closure preflight:** the precise syscalls, kernel objects, callbacks, workqueues/interrupts, allocators, and device interactions in scope are enumerated and instrumentable.
5. **Stateful migration preflight:** a schema-changing old/new pair and concurrent writer produce oracle-equivalent state in a short run.
6. **Failure preflight:** every stage has a deterministic injection point and rollback oracle.
7. **Retirement preflight:** a deliberately planted call into the retired provider is detected, proving the zero counter is not trivially blind.

If the path-closure or retirement preflight fails, the experiment cannot support Claim 3 and should not be presented as host/provider extinction evidence.

## Alternatives Considered But Not Adopted

These remain visible alternatives, not silent changes to the requested research direction:

- **Single stateless syscall hook:** fast to build but has no state-layout, concurrency, authority, or graph evidence; reject as a paper experiment.
- **Single Bento-like filesystem module swap:** useful preflight/baseline but same-claim risk is high and cross-subsystem scope is absent; reject as the sole decisive experiment.
- **Clean-slate eBPF OS:** loses the running-Linux migration claim and collides with K42/Theseus/Exokernel; reject.
- **CRIU around kexec:** credible competing baseline but replaces continuous object migration with restart/reconstruction; do not adopt as the design.
- **Only a machine-checked abstract theorem:** cannot support the systems claim or show real provider retirement; reject unless bound to KVM traces.
- **Only many subsystem demos:** breadth without a shared coupled transaction/theorem can be dismissed as engineering over existing extension points; reject as sufficient evidence.

## Tree And Search-Strategy Changes

This consolidation introduced no new source branch. It changed the experimental handoff in three ways:

1. The first decisive candidate became a coupled stateful network-plus-storage path rather than a single stateless hook.
2. “Zero calls” expanded into complete control-flow/state/allocation/callback/authority accounting with an instrumentation-detection control.
3. Historical systems were separated into protocol comparisons, while current Linux/eBPF alternatives became mandatory same-KVM numerical baselines.

## Canonical Updates

The final canonical file contains the complete search log, primary-source corpus status, claim map, closest work, mandatory baselines with versions/risk/fairness/consequences, accepted protocols/assets, absorbable mechanisms, adjacent communities, venue patterns, must-read list, verdict, and experiment-design next action.

## Remaining Uncertainty And Reopen Conditions

- Reopen the closest-work search if a reviewer/author supplies a system that begins with running commodity Linux and progressively transfers live kernel-object ownership, or if current Linux adds general live object migration beyond selected handover callbacks.
- Reopen BPF Map Tracing descendants after inspecting the pinned fork and current mailing-list history if the first experiment needs map-layout migration.
- Reopen automatic state-transformer literature if transformer synthesis becomes a claimed contribution rather than an implementation detail.
- Reopen device-state work when the declared path includes passthrough hardware, DMA, or IOMMU state beyond virtio; current KVM/device assets are only a starting boundary.
- Reopen capability literature when concrete Linux credential/namespace/LSM/device authority relations are fixed; one abstract authority order may not cover all.
- Reopen workload selection if Redis or an equivalent real server does not expose a reproducible end-to-end commit oracle or tractable path closure without application modification.

## Next Node

Handoff to `research-experiment-design`: choose and preflight the highest-paper-value real KVM experiment using the admission gates, preserve all three ambitious claims, and return any infeasibility as evidence that changes the mechanism—not as permission to replace the thesis with a small hook experiment.
