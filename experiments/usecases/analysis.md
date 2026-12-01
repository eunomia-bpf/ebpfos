# Use cases: test published limits before claiming a new capability

USECASE, operator requests of 2026-10-31; completed review 2026-11-01.
Literature and design analysis only. No compiler build,
unit test, guest, performance measurement or proof build was run for this
report. The demonstrations below are proposals, not execution results.

**Finding:** the requested exclusive new use cases are not established by the
counterexample tests. The strongest remaining experiments concern automatic
admission of existing C implementations, not new names for customization or
updating. All three requested groups are compared and ranked below; a ranking
of research tests must not be read as a list of demonstrated new capabilities.

## Question and decision rule

Which limitation stated in a 2020–2026 OSDI, SOSP, EuroSys, ASPLOS or ATC
paper becomes false under the frozen eBPFOS design, and does that change
enable something existing systems cannot already largely provide?

The maintainer's final instruction changes the method: start with published
limitations, rather than inventing more names for live patching, specialization
or kernel views. Earlier suggestions are retained below as rejected comparisons,
not a growing list of proposed paper contributions.

There are three separate questions:

1. **Does the design change the answer?** Identify the exact restriction it
   removes, including every condition on shared state and execution context.
2. **Is the change new?** Try the paper's own solution, later work, and
   combinations of existing systems. If they get most of the way, reject the
   use case. Adding an agent, the word verified, or another workload is
   insufficient.
3. **Has eBPFOS established the change?** A design target, a verifier verdict,
   a switching theorem, and a complete Linux execution have different scopes.
   A missing implementation or proof obligation cannot be filled by a proposed
   KVM demonstration.

An absolute claim about every possible combination of existing systems cannot
be established by this bounded literature search. The useful output is a
specific remaining restriction, with a way to disprove the proposed advantage.

## Priority: fine choices of code, and a process proposing its own changes

Groups 1 and 2 are the maintainer's preferred family. **Group 1** chooses code
at fine grain; **group 2** lets a process propose its own bounded changes.
The order below favors concrete
workloads and a clear implementation difference, not a claim of novelty. The
comparison credits the nearest existing capability before stating the gap.

| Candidate and useful scenario | Nearest prior work and counterexample | What could still be new; disposition |
|---|---|---|
| **G1: A TCP connection gets its own protocol implementation.** Generate code after negotiation; keep a small-RPC connection's stable option combination constant. | Synthesis and [automatic protocol-stack specialization, LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf) already specialize network processing. TCP congestion-control `struct_ops`, socket BPF hooks and Morpheus supply further close mechanisms. An exokernel can put a custom protocol handler with its application. | Automatic specialization of existing Linux code below today's hooks, admitted with its shared-object obligations, is the remaining compiler problem. Negotiated options, MTU and offload settings are not all immutable: path changes and device changes must invalidate assumptions safely. Keep generic synchronization. **Strong performance experiment; connection-specific code is not new.** |
| **G2: An application supplies a fast path for its files.** A database keeps long-lived handles and wants a smaller CPU path on hot-cache I/O. | Synthesis's open-file routines, Synthetix's process/file reads, K42 resource adaptation and exokernel handlers are direct precedents. [XRP](https://www.cs.columbia.edu/~junfeng/papers/xrp/) also places application storage functions inside Linux through a purpose-built interface. | Derive the replacement from existing Linux implementation code, use original application calls, preserve the same inode/page cache and admit it outside a prepared extension API. This is more general machinery, not a new fast-file use case. **Useful joint compiler/linking demo; reject an exclusive-capability claim.** |
| **G1: Specialize one request from captured arguments and file extents.** A large operation repeats a small inner operation over a known mapping. | Synthesis/Tempo partial evaluation, ordinary constant propagation, filesystem extent caching and XRP get much of the way. A profile alone is weaker than the state Linux already captures under its locks. | A generic pass could specialize a protected portion of an existing Linux operation while preserving faults, retries and concurrent updates. An extent map can change through truncate, hole punching or writes; a snapshot is not a source invariant. A one-shot small request is unlikely to amortize compilation. **Conditional optimization experiment; no novelty from request granularity alone.** |
| **G1: A container chooses its fault and reclaim implementation.** Different containers have different memory-access patterns but share physical pages. | [cache_ext, SOSP 2025](https://www.asafcidon.com/uploads/5/9/7/0/59701649/cache_ext.pdf) already combines per-workload cache policies with shared pages. [eBPF-mm](https://arxiv.org/abs/2409.11220) adds a page-fault hook for choosing page size. Linux memory policies, cgroups and userfaultfd cover other subsets. | Replacing fault/reclaim *implementation code*, beyond exposed policy callbacks, with automatic compatibility checks would broaden the domain. Shared reclaim lists, page references and locking remain global obligations; a cgroup rule does not prove ownership of pages. **Reject policy-only novelty; the deeper implementation case remains conditional.** |
| **G2: A developer tries a kernel change only on their production requests.** The controller deploys a verified candidate for that scope and retains the predecessor. | DynAMOS context-selected editions plus MultiK-style views and livepatch are close; per-application DSU and process A/B testing supply the operational pattern. sched_ext/struct_ops already support substantial scoped experimentation at their interfaces. | The hard difference is admission of an existing Linux implementation change with all shared effects checked, not the identity of the developer or deployment environment. A peer can still observe allowed shared writes. **Reject as a distinct new use case; use the safety test described below if evaluated.** |
| **G2: Instrumented copies run only for one process's operations.** Debug an internal path without inserting a probe into peers' copies. | [kprobes](https://docs.kernel.org/trace/kprobes.html), filtered eBPF tracing and ftrace already select processes; FACE-CHANGE/MultiK-style text views can separate executable copies. Split Kernel and PartiSan already select different instrumented variants. Filters alone can still execute on unselected hits. | Separately mapped, source-generated copies can avoid that filter instruction in peers' ordinary path. This is a concrete cost difference worth comparing, but known text views get close. New diagnostics must fit the effects contract; arbitrary sanitizer checks are not permitted by this design. Code/cache contention and telemetry costs are not zero. **Reject a new tracing capability claim.** |
| **G2: Fault-injecting versions run only for one test process.** Exercise a real kernel error path while peers keep their normal code. | Linux [fault injection](https://docs.kernel.org/fault-injection/fault-injection.html) already provides task filters, fail-function support and fail_* facilities. A scoped native version can extend locations using existing code views. | Automatic replacement could reach source paths without a hand-added injection point, with explicit error-effect and lifetime obligations. A memory-safe injected error may still break a shared object. Deliberate out-of-bounds faults are not admitted verified code. **Reject process-scoped fault injection as new.** |
| **G1: Build a process's live view from only the code it reaches.** Reduce code exposure without a separate kernel image. | [MultiK](https://arxiv.org/html/1903.06889), [FACE-CHANGE](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf), SHARD and kernel debloating are direct precedents. [seccomp](https://docs.kernel.org/userspace-api/seccomp_filter.html) restricts syscall entry behavior, though it does not itself remove internal code. | An observed trace is not a complete future reachability proof. Unseen error paths, callbacks and interrupts must remain available or be proved unreachable; restoring code with a fault is a runtime mechanism, not static admission. eBPFOS adds admitted source transformations and switching obligations, not discovery of future behavior from a finite trace. **Reject as a new use case.** |

For the first four, a serious demo needs two processes or containers using the
same real objects, a stable case followed by an invalidating change, comparison
with the closest native or eBPF mechanism, and complete preparation cost. A
surprising result would be a substantial *net* application improvement outside
existing hooks while preserving ordinary semantics and adding no dispatch or
assumption test to peer calls. No such result is asserted here.

For the last four, demonstrate that peers' emitted paths have no new filtering
instruction, then test descriptor transfer, queued work and rule removal.
Successful scope selection alone is insufficient: object effects and code
retirement must remain correct. These are discriminating engineering tests,
not eight surviving novelty claims.

## Group 3: ambitious changes beyond per-operation customization

| Idea | Counterexample test and what remains | Proposed demo, surprising result, and risks |
|---|---|---|
| **Never reboot for another kernel release** | [Ksplice](https://pdos.csail.mit.edu/papers/ksplice:eurosys.pdf), KUP's [checkpoint/restart across releases](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf), kexec plus restore, K42 and Theseus already preserve useful service state through updates. [Orthus](https://www.cs.fsu.edu/~zwang/files/asplos19.pdf) upgrades a VMM, not an arbitrary Linux release. [Livepatch atomic replace](https://docs.kernel.org/livepatch/cumulative-patches.html) replaces a patch set, not the kernel's entire persistent state. The remaining eBPFOS ambition is automatic verified Linux subsystem evolution without rebuilding applications or restarting the kernel. **Reject “never” and general live release upgrade as established novelty.** | **Demo:** move a real subsystem through adjacent supported release changes while shared descriptors, queued work and peer traffic remain live; include one representation change, every derived layout user, abort and return. **Surprise:** preserving those exact live objects through a real source change, using generated rather than hand-written converters. **Risks:** changed meanings cannot be inferred from BTF; type migration includes embedded users and aliases; shared layouts change globally, so an incompatible layout cannot be canaried independently per container. Unsupported hardware, boot/init changes and incompatible UAPI changes defeat an unconditional never-reboot claim. |
| **Bisect a regression on the running production kernel** | Native livepatch/Ksplice plus compatible prebuilt versions already provide much of rebootless A/B switching; git bisect supplies search. Fleet A/B and perf comparisons supply performance methodology. The combination is a plausible construction, not a claim that stock git bisect deploys live patches. **Reject bisection itself as a new capability.** | **Demo:** use a controlled workload and a frozen series of subsystem commits, repeatedly return to a baseline, and compare with conventional reboot-based bisection. **Surprise:** finding the same regression while preserving an irreplaceable live session and object population. **Risks:** later state may be invalid for earlier commits, invalidating a candidate instead of making it slow; shared-cache history and concurrent peers confound timing; performance is not necessarily monotone in commit order. Refuse incompatible points and report that the historical search is incomplete. No automatic causal conclusion follows from in-place timings. |
| **Compile the same kernel differently for fast and efficient cores** | Function multiversioning, compiler target variants, ifunc selection and Linux alternatives already choose optimized implementations. [Popcorn](https://popcornlinux.org/publications/asplos2017.pdf) tackles a stronger heterogeneous-ISA execution problem using multiple kernels and explicit state mechanisms. The possible eBPFOS difference is selecting code mappings with shared Linux objects and ordinary direct calls. **Reject a new per-core optimization use case.** | **Demo:** run the same source with two compiler choices on appropriate cores and migrate tasks while checking outputs; include in-flight kernel operations and interrupts. **Surprise:** a useful energy or latency improvement beyond ordinary multiversioning, with no per-call CPU test. **Risks:** an operation's selected version must remain valid after migration; a rule cannot silently change its version mid-operation. ISA-specific code needs compatible features or a supported migration restriction. Cross-ISA stack conversion and shared ABI compatibility are additional mechanisms, not consequences of BPF bytecode. KVM on one homogeneous CPU would only test selection, not the heterogeneous performance claim. |
| **Unmodified third-party C drivers cannot corrupt the kernel** | [Nooks](https://doi.org/10.1145/945445.945466), [SafeDrive](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf), LXDs, KSplit, microkernel drivers and Rust drivers already target driver protection. The important remaining eBPFOS test is automatic static admission of the original C implementation while accessing the original objects directly, with no inserted safety guards or protection-domain crossing. **The narrowed static-authority test is worth keeping; the blanket cannot-corrupt promise is unsupported.** | **Demo:** compile an unchanged out-of-tree software driver and its required closure; run concurrent compatible versions on the same real objects. Supply intentionally invalid stores in separate negative candidates and require verifier rejection before publication. Compare original/native behavior and emitted access/call paths. **Surprise:** useful existing C driver code runs after static checks with no new runtime bounds checks or marshaling. **Risks:** passing types does not prove correct values, device programming or recovery. DMA/MMIO can corrupt outside CPU stores unless their contracts and device authority are justified. Lifetime, interrupt and locking obligations remain; a buggy unchanged driver may simply fail admission. A software-driver demo must not be generalized to physical DMA devices. |
| **Each result comes with a proof certificate** | [PCC](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking) certifies admitted code. [seL4](https://docs.sel4.systems/projects/sel4/verified-configurations.html) and [SeKVM](https://www.usenix.org/conference/usenixsecurity21/presentation/li-shih-wei) establish particular implementation properties; attestation identifies an executing environment under a root of trust. None of these is identical to a proof of an individual answer. **Reject the result-certificate claim under the current design.** | **Demo needed:** an application validates a receipt bound to a specific invocation, its selected versions, relevant shared-state inputs and returned value. **Surprise:** checking the result rather than trusting a version name. **Risks:** eBPFOS has no such receipt or result-proof generator. Recording the actually executed path and returning a certificate adds work per operation. A static version list could report an allowed configuration, but is not execution provenance and proves neither the returned value nor the absence of unmodeled effects. Adding a receipt/attestation architecture would change the task and the design. |

Orthus is retained as a bounded primary-record/RELWORK comparison: the original
PDF returned 403 during this review. It is not evidence of a full reading or
of general Linux-release migration. LXDs and the other older protection systems
are background counterexamples, not entries in the 2020–2026 paper sample.

### Ranking across all three groups

These are the **three strongest proposed experiments**, ranked by likely
reviewer surprise if the exact result were obtained, then by the plausibility
of a focused demonstration. Ratings are judgments, not measurements. All still
face the novelty qualifications above; none is a certified exclusive use case.

| Rank | Group and retained test | Surprise if established | Feasibility and decisive comparison |
|---|---|---|---|
| 1 | **G3: Admit an unchanged C driver with direct shared-object accesses and no added safety checks** | High: removes the apparent need to rewrite the driver, add checks, or isolate it behind copied state | Medium for a supported software driver; low for the broad arbitrary-device claim. Compare SafeDrive's checks and KSplit's domain/interface work. Require complete driver/closure evidence and reject unsound authority or lifetime assumptions. |
| 2 | **G2: Let an application propose a replacement of existing Linux internals, and reject unsafe scope/state changes before publication** | High if the negative semantic cases are genuinely checked and peers keep their live state | Medium for a restricted contract, low for arbitrary changes. Compare a Kgent/SchedCP-style producer plus existing native views/updating. An eBPF-only policy-hook example does not pass. The detailed safety obligations below are essential. |
| 3 | **G1: Generate a complete per-connection hot path from the existing Linux source and beat matched native optimization after all costs** | Moderate to high only if the improvement reaches the application and survives invalidation, sharing and rollback | Medium for stable connection invariants; low for continually mutable state. Compare the actual protocol-specialization precedent, PGO/BOLT and the relevant eBPF policy implementation. A constant-return helper or already-exposed congestion policy does not pass. |

Release-by-release migration would be visually dramatic but has a much larger
unsupported domain than these focused tests. Live bisection is useful but close
to existing combinations. Neither should outrank a smaller demonstration merely
because the presentation sounds more dramatic.

## Setup and reading boundary

The local baseline is [the design](../../docs/design.md), its
[index](../../docs/design/README.md), [linking rules](../../docs/design/linking.md),
[shared-data rules](../../docs/design/shared-data.md),
[paper milestones](../../docs/evaluation/paper-milestones.md), and
[formal design](../../formal/design.md). Implementation qualifications come
from [the formal README](../../formal/README.md) and
[paper README](../../formal/paper/README.md).

Repository discovery searched RELWORK, related work and formal/paper. The
starting assessments were [RELWORK's positioning](../../docs/related-work/positioning-2026-10-28.md),
its [source register](../../docs/related-work/literature-2026-10-28.csv),
[live update](../../docs/evaluation/related-work/live-update.md),
[extensibility and specialization](../../docs/evaluation/related-work/extensibility-and-specialization.md),
[per-process components](../../docs/evaluation/related-work/per-process-components-2026-10-17.md),
[earlier capability proposals](../../docs/evaluation/related-work/new-capabilities.md),
and the [formal related-work handoff](../../formal/paper/related-work.md).
Their historical verifier restrictions and proof status are not assumed current.

Primary papers are inspected selectively around the limitation and its proposed
solution; this is not a full reading of every paper, a proceedings census, or
an artifact reproduction. Source locations below identify sections and PDF
pages, counting the first PDF page as 1. Comparisons are this report's
inferences, not impossibility theorems asserted by the cited authors.

## What the combination actually permits

The end state compiles an existing Linux source tree rather than rewriting
Linux in another language. Replacement source may differ; it still has to
satisfy its original effects and shared-state contracts. Functions are checked
separately. BTF supplies types and binding points, not the meaning of locks,
fields or migrations.

Several code versions can use the same objects. This does **not** allow several
incompatible representations of one shared type at once. Co-running versions
must preserve the same locking, reference, RCU and representation rules. A
shared layout change must relocate accesses, use side fields, or migrate and
publish all affected users together. A container is not the sole owner of
every object its operations reach.

Selection is resolved at an outer binding point and inherited by inner calls
and queued work. Cached selections and published direct calls avoid adding a
test to ordinary calls. Cold resolution, compilation, verification, code
duplication, view changes and update coordination still cost work. Layout
changes have the two explicitly permitted access costs: side-field lookup
and a temporary migration tag check.

The formal work distinguishes a fixed version configuration for an operation
from atomic execution of that operation. It does not turn shared memory into
transactions, undo completed I/O, establish arbitrary migration semantics, or
prove the whole Linux implementation correct. Trust assumptions and the
source-to-model connection remain relevant even when a mathematical switching
result is checked. The staged verified/trusted/native image cannot be relabeled
as the all-verified end state.

## Published limitations and answer-flip tests

These are actual statements from primary papers, including restrictions that
the paper itself subsequently addresses. Quotations are short excerpts; a
limitation of one implementation is not recast as a theorem about every OS.

| Paper and location | Published statement | Does eBPFOS change the answer? | Counterexample check and disposition |
|---|---|---|---|
| [Theseus, OSDI 2020](https://www.usenix.org/system/files/osdi20-boos.pdf), §6.1, PDF 11 | Earlier IPC changes in MINIX 3, seL4 and QNX: “all require a standard reboot to apply the change.” | Supported migration plus coordinated publication could change Linux IPC internals without rebooting. This is conditional on the actual state-transfer and continuation obligations. | Theseus itself demonstrates the transition; K42 and PROTEOS are earlier stateful-update precedents. **Already answered by existing work; reject the use case.** |
| [WfPatch, OSDI 2020](https://www.usenix.org/system/files/osdi20-rommel.pdf), introduction, PDF 3; §5 discussion, PDF 14 | “cannot apply patches that change the layout of data structures or global variables.” | eBPFOS allows a supported shared-layout migration, but quiesces all affected users. It does not provide arbitrary different shared layouts with WfPatch's local wait-free adoption. | Removing wait-freedom changes the question. K42/PROTEOS already migrate state with coordination. **A broader supported domain is a candidate mechanism result; no new exclusive use case.** |
| [RedLeaf, OSDI 2020](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf), introduction, PDF 2 | Isolation has been “prohibitively expensive for isolation of subsystems with tightest performance budgets.” | Typed direct accesses aim to remove extra data mediation. But type/field authority is not RedLeaf's complete fault-isolation and recovery contract. Performance remains empirical. | RedLeaf already demonstrates language-based isolation and zero-copy communication. Nooks/SafeDrive/KSplit cover other parts of existing-driver protection. **Do not claim a cost or recovery flip without matching the property.** |
| [ghOSt, SOSP 2021](https://cs.stanford.edu/~jhumphri/documents/ghost.pdf), abstract, PDF 1 | “impractical to deploy a custom OS image(s) at an application granularity” in a multi-tenant setting. | Views avoid a separate OS image and can select more than scheduler policy. | ghOSt itself supplies independently replaceable policies; Syrup, sched_ext, MultiK and library OSes are close depending on the target behavior. **Reject application-specific policies as a new capability.** |
| [Syrup, SOSP 2021](https://web.stanford.edu/~kkaffes/papers/syrup.pdf), §2, PDF 3 | Hosting applications in custom data-plane systems “requires starting multiple dedicated system instances.” | Shared-data versions can remove instance duplication for compatible implementations. | Syrup already provides safely coexisting application policies across layers. Whole implementations need more compatibility evidence, not just a new policy selector. **Reject policy-only or instance-count novelty.** |
| [KSplit, OSDI 2022](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf), abstract, PDF 2 | “some kernel idioms present ambiguities that cannot be resolved automatically at present” | BTF and compiler analysis can resolve some cases and verification can reject unproved cases. Neither implies a solution for every ambiguous alias, lifetime or shared invariant. | Rejection is not successful unchanged-driver execution. KSplit already automates much of isolation. **No general answer flip established.** |
| [SynCord, OSDI 2022](https://www.usenix.org/system/files/osdi22-park.pdf), abstract, PDF 2; §5.4, PDF 12 | Applications “cannot control or influence the policies that govern kernel synchronization behavior.” Its bypass APIs cannot ensure mutual exclusion. | Existing lock implementation code could be replaced, but the verifier does not automatically prove mutual exclusion. Shared-object coexistence still requires a valid lock contract. | SynCord itself changes live lock policies, including individual instances; its stronger bypass illustrates the remaining semantic obligation. **Reject live lock customization; do not claim automatic algorithm correctness.** |
| [Morpheus, ASPLOS 2022](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf), §4.3.6, PDF 7 | For read-write maps, “the constant propagation and dead code elimination passes are suppressed” because the lookup guard does not protect later code. | An operation's fixed code version does not make the map immutable. A writer can change data during that operation. BTF and memory-safety admission do not make a mutable value constant. | Original locking/capture may permit a narrower specialization; otherwise a new guard, snapshot or semantic change would be needed. **The general answer does not flip under the frozen rules.** |
| [LUCI, ATC 2023](https://www.usenix.org/system/files/atc23-heinloth.pdf), §6, listing 1, PDF 12–13 | A changed lock encoding is something “LUCI cannot automatically reject” using the structural information available. | A correct coexistence contract can reject the incompatible lock meanings before publication. BTF alone cannot infer that semantic contract. | Static semantic update conditions already have Proteus/contextual-effect and concurrent-verification precedents. A generic Linux source-to-obligation implementation remains substantial work. **Conditional assurance improvement; not a new operator use case.** |
| [Enoki, EuroSys 2024](https://danyangzhuo.com/papers/EuroSys24-Enoki.pdf), §3.2, PDF 6 | “Enoki trusts the scheduler to have short, well-defined code paths” so upgrade locks are released promptly. | Individual verified termination is weaker than a bounded real switch: waits, lock holders, scheduling and external events still matter. eBPFOS also coordinates quiescence. | Enoki already supports live upgrade. The formal progress assumptions must match actual scheduling and waits. **No unconditional latency or availability flip.** |
| [KFlex, SOSP 2024](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf), introduction, PDF 1; §2.2, PDF 3 | “automated verification techniques do not scale to arbitrary code” and existing verification restricts data structures/loops. | Generic typed-object rules, contracts and progress obligations target Linux idioms without adding runtime guards. This is a credible research target for the configured Linux domain. | It is not a solution for arbitrary programs or the undecidability of termination. KFlex, PCC and safe-language kernels already cover substantial subsets. A trusted/native fallback does not establish the static-only endpoint. **Potential compiler/verifier result; not yet a demonstrated broad answer flip.** |
| [cache_ext, SOSP 2025](https://www.asafcidon.com/uploads/5/9/7/0/59701649/cache_ext.pdf), abstract, PDF 1 | Custom cache policies are “very difficult to implement such policies in the page cache” because kernel modification is complex. | Automatically compiling/replacing the implementation could remove dependence on a cache-specific extension API. | The paper itself supports multiple per-workload policies and shared pages. **Reject custom per-container cache policy; wider implementation coverage needs a different demonstrated result.** |
| [Xkernel, OSDI 2026](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf), §2.2, PDF 4; §3.5.1, PDF 8 | “No existing KLP mechanism provides side-effect safety” for arbitrary function effects; the paper handles performance constants with explicit safe spans. | eBPFOS's local effects and coexistence obligations address a broader source-level question: compatible code families on shared state, with one configuration per operation. | Xkernel itself handles cross-function, cross-thread effects for its domain. Quiescing a function is not enough for either system. A complete Linux implementation-to-proof connection would be meaningful; merely restating the theorem or canary use case would not. **Candidate assurance contribution, not an established unique use case.** |

This sample spans the requested five venues and 2020–2026, not every paper in
those proceedings. The most useful newly located restrictions are Morpheus's
mutable-map optimization boundary, LUCI's semantic-lock example, Enoki's
upgrade-progress trust, and Xkernel's effect-safety boundary. They give better
tests than another claim that Linux cannot be customized.

## Surviving use cases

**None is established at the maintainer's strict standard by this review.**
That is a negative research finding, not a claim that the whole combination
is uninteresting. The evidence supports a potential compiler/verifier/linker
and proof contribution. It does not support inventing four to six exclusive
operator capabilities to fill a quota. Later instructions to keep only
survivors take precedence over the original requested number.

Two distinctions explain the result. First, an observed limitation often
motivates the very paper that already fixes it. Second, a stronger guarantee
on a familiar activity is not by itself a new activity. Calling an existing
canary, live update or specialization a new use case because its code is now
eBPF would fail the specified counterexample test.

Also, a local demonstration of one helper, connection or subsystem does not
intrinsically require compiling **all** of Linux. A whole-kernel claim needs
the separate whole-image evidence in the paper milestones. It cannot be made
necessary by appending that phrase to each local scenario.

## Earlier proposals: counterexamples that must not be forgotten

| Proposal | Existing system or combination that gets most of the way | What remains for eBPFOS; verdict |
|---|---|---|
| Per-tenant canary of arbitrary kernel changes over shared objects, with rollback | DynAMOS's context-selected function editions; MultiK's application-specific text over shared kernel data; Linux livepatch's task transitions and reversal. Combining native views and compatible native patches is an engineering construction, not a claim that stock livepatch offers a permanent tenant API. | Automatic admission and a proved shared-state switching contract remain substantial research. Canary deployment itself is established. Arbitrary incompatible changes are unsupported by eBPFOS too. Reject as a new use case. |
| Live fix of any function, verified before publication | Ksplice/kpatch/livepatch supply replacement; proof-carrying code supplies pre-execution checking without execution-time safety tests; Proteus and later DSU supply static update-safety reasoning. | Full unchanged-Linux compilation and the joint implementation guarantee remain. Verifying before publication is established; a memory-safe fix can still be semantically wrong. Reject the broad use case. |
| Sampled shadow execution on live objects | A native livepatch wrapper can run two read-only computations on a sample; ftrace/eBPF can observe inputs and results; VM forks or record/replay can isolate more effects. Split Kernel and PartiSan already select instrumented variants, though that alone is not duplicate shadow execution. | Two effectful executions on one object are not shadow isolation: they may send two packets, take locks twice or consume a queue twice. eBPFOS does not supply generic effect suppression or snapshots. Reject both the simple precedent and the unsupported generalization. |
| A kernel path specialized for one application's file handles | Synthesis generates routines for an open file; Synthetix specializes reads for a process/file; K42 selects and hot-swaps resource implementations. | Unchanged Linux, automatically derived internal boundaries and joint safety remain. The application/file use case predates eBPFOS. Reject as an exclusive capability. |

Primary comparisons: [DynAMOS](https://doi.org/10.1145/1272996.1273031),
[MultiK](https://arxiv.org/html/1903.06889),
[Linux livepatch consistency](https://docs.kernel.org/livepatch/livepatch.html),
[Ksplice](https://pdos.csail.mit.edu/papers/ksplice:eurosys.pdf),
[kpatch's author guide](https://github.com/dynup/kpatch/blob/master/doc/patch-author-guide.md),
[proof-carrying kernel extensions](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking),
[Proteus](https://www.cs.umd.edu/~mwh/papers/proteus-popl.pdf),
[Synthesis](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf),
[Synthetix](https://web.cecs.pdx.edu/~black/publications/Optimistic%20Incr%20Spec.pdf),
and [K42](https://www.usenix.org/legacy/event/usenix05/tech/general/full_papers/baumann/baumann_html/).
The DynAMOS comparison inherits RELWORK's partial primary reading; its original
PDF host was inaccessible here. Proteus, the updating calculus, and PROTEOS,
the later MINIX-derived OS, are different works.

## Operator candidates: specialization and agent changes

### A function specialized to a file, process or request

**Counterexample.** Synthesis already generates file-specific operations;
Synthetix adds process/file specialization and restoration when assumptions
change. Exokernels and library OSes permit application-specific implementations.
[Morpheus, ASPLOS 2022](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)
specializes existing eBPF/DPDK packet code as configuration and traffic change.
[LLVM's kernel BOLT guide](https://github.com/llvm/llvm-project/blob/main/bolt/docs/OptimizingLinux.md)
provides a native baseline beyond ordinary optimization and PGO.

eBPFOS could extend the *scope of automatically generated, statically admitted
specialization* to ordinary Linux internals, with BTF-derived binding, shared
objects, and no additional ordinary-call dispatch. That is the proposed compiler
and linking contribution. It does not make file-specific specialization a new
operator capability. “Any function” is an end-state coverage goal, subject to
verification, context and compatibility, not admission of arbitrary changes.

The useful performance cases are CPU-bound operations that repeat many times
under a stable assumption. Candidates include small hot-cache reads/writes on
long-lived descriptors, fixed-format local RPC or protocol processing, and
repeated filesystem operations with a stable filesystem/mount/type combination.
They are workload hypotheses, not measured gains. Disk-bound large transfers,
single-use requests and workloads dominated by lock contention or copying are
poor promises for constant folding alone. Removing locks or user-copy fault
handling is not justified by knowing a file descriptor or a buffer size.

Request flags can be constant within the operation that captured them. Open-file
flags, credentials, mount state and sysctls are not immutable merely because a
profile often observes one value. `dup`, `fork`, descriptor transfer and another
process changing shared state defeat process-private assumptions. Every relevant
mutator must participate in a safe invalidation before its change becomes
visible, or the specialization must keep the generic code. The design permits
no newly inserted guard on ordinary calls. A cached object table cannot vary by
the current caller unless the selected binding mechanism also represents that
caller; the same passed open file cannot silently become two private objects.

**Demo if pursued for performance, not novelty.** Compare identical application
binaries on matched native Linux with LTO/PGO/BOLT, generic eBPFOS, and specialized
eBPFOS. Use two processes with different stable contexts over the same inode,
then change flags and transfer a descriptor. Inspect emitted calls, retain
ordinary error/fault behavior, and include preparation and invalidation costs.
A tiny pure helper with hand-inserted constants would not establish transparent
whole-kernel specialization. No speedup is predicted here.

If a version saves `s` units of CPU work per use, costs `C` to prepare/publish
and `I` to invalidate/retire, it needs more than `(C + I) / s` uses just to
break even, before code-cache effects. Per-request compilation rarely pays
unless the request is long-running or the version is reused.

### An agent changes the implementation of its own kernel operations

**Counterexample.** [Kgent](https://escholarship.org/uc/item/3jg1f0jr) already
generates eBPF extensions from requests. [SchedCP/sched-agent](https://arxiv.org/abs/2509.01245)
generates or selects scheduler policies and validates deployment.
[OS-R1 v1, now TuneAgent v2](https://arxiv.org/abs/2508.12551)
studies agent-driven Linux tuning. [Learned Operating Systems](https://cseweb.ucsd.edu/~yiying/LearnedOS-OSR19.pdf)
already motivates learned OS decisions. `sched_ext`, `struct_ops`, ordinary
eBPF, SPIN and proof-carrying code precede agent-written admitted extensions.
An agent is a candidate producer, not a safety mechanism.

The stronger eBPFOS hypothesis is letting that producer replace existing Linux
implementation code outside predefined extension hooks, while enforcing the
original authority and coexistence contract. Neither a prompt nor a successful
verifier load establishes that entire claim.

| Required property | What would enforce it | Limit |
|---|---|---|
| The agent cannot bypass admission or acquire kernel administration rights | A trusted privileged controller uses the normal load and link path; accept only verified-tier candidates | This is not permission for an unprivileged agent to load kernel code directly. Do not give the agent the controller's credentials. |
| The candidate stays within authorized memory operations | The verifier checks pointer types, bounds and modeled references; original-source write authority constrains writes | Authority does not come from the candidate declaring new writes. Option F permits type-level scalar writes for owned types; it is not a per-tenant object isolation proof. Lifetime obligations outside the verifier remain. |
| Other scopes retain their selected implementations | The controller installs an authorized binding rule and checks scope overlap at link time | Code selection does not isolate shared objects, caches, locks, timing or resources. The agent must not be allowed to choose a broader rule. |
| The versions can safely share state | Link-time effects, representation, locking and ownership obligations; the applicable formal coexistence result | Memory safety alone does not establish these. A valid store of the wrong permitted value can corrupt a logical invariant. |
| Switching preserves one configuration per operation | Boundary selection, inherited deferred work, quiescence, code retention, and the corresponding implementation/proof connection | The model theorem does not prove arbitrary Linux code or discharge weak-memory, compiler and JIT assumptions automatically. |
| Rollback leaves a usable predecessor | Retain old code; verify backward compatibility with every reachable shared state; undo link effects safely | Restores code/bindings, not history. Cannot unsend packets, erase peer progress, or always return to an incompatible old representation. |

**Demo if pursued.** Give the agent a narrow proposal interface for a real
Linux path, outside `sched_ext`/`struct_ops` policy hooks. Keep a peer workload
on the same objects. Include negative candidates with an out-of-authority
write, wrong pointer type, incompatible shared-field meaning and overbroad
binding rule. Demonstrate refusal at the appropriate verifier/link stage,
then admit a compatible candidate and detach it while work is outstanding.
A load rejection is a safety result, not evidence the agent found an improvement.

This is not yet a demonstrated safe service for arbitrary hostile kernel code.
Confidentiality, semantic correctness, absence of starvation and freedom from
timing interference do not follow merely from the verified-tier label. A
candidate that cannot meet the required proof obligations must not be accepted
as trusted or native for this particular use case.

## Other bold directions screened and dropped

These are retained to show the counterexample work, not as recommendations.
They do not acquire novelty by being renamed or combined with a model-driven
controller.

| Direction | Counterexample and design test | Demo that would distinguish it; principal risk |
|---|---|---|
| **A kernel continuously recompiles itself for the live workload** | Synthesis/Synthetix and [KernInst's dynamic kernel optimization](https://research.ac.upc.edu/pact01/wbt/tamches.pdf) already generate or install optimized kernel code. Morpheus does live eBPF specialization; PGO/BOLT provide strong fixed-image controls. The remaining distinction is a generic, admitted Linux pipeline with correct invalidation and retirement. **Drop as a new self-optimization use case.** | Run alternating workload phases, generate new versions rather than replaying a prebuilt list, and include compile/verify/publish cost, code growth and time to recover each cost. An application speedup after these costs would be useful evidence. A fixed configuration does not freeze mutable shared state; the no-new-guards rule limits speculative optimization. |
| **Search a population of implementations on live operations over the same objects** | [pMVX](https://os-for-agent.github.io/papers/AgenticOS_2026_paper_17.pdf) evaluates policies in isolated OS instances; sched_ext/cache_ext and native scoped versions give close in-place policy experiments. A bandit or model selecting candidates is established search machinery. Extending it beyond hooks requires generic semantic coexistence evidence. **Keep only as a possible evaluation method for G2, not a separate novel use case.** | Use separate real operations for each candidate cohort, all accessing the same underlying objects; retain a control cohort and admit every candidate first. Promote and detach under queued work. PMU sampling can avoid new ordinary-call counters. Safe memory access does not imply a useful algorithm, fair resource use or interpretable timings. The same objects are not the same starting state; these samples are not counterfactual replay. |
| **Subsystems from several Linux releases serve different containers at once** | DynAMOS/MultiK and private library OS or VM instances cover much of code coexistence. Versions compiled against one layout can coexist only if their meanings, locking and invariants also agree. **Drop the unrestricted mixed-release claim; compatible cases reduce to known scoped versions.** | Pass an open descriptor across views while release-derived implementations operate on one inode/socket, and switch the consumer's view. Preserving identity and deferred work would be the interesting result. Two incompatible shared type representations cannot both become live merely by changing a binding rule; private layouts require actual reachability evidence. |
| **Race several implementations on one request; use the first result** | Pure-function portfolios, speculative execution and redundant/hedged execution already supply the pattern. Candidate examples are a deterministic checksum, hash or bitmap calculation on stable input, after checking the actual implementation has no mutation, accounting, lock, allocation or I/O effects. **Drop: this does not need all of Linux, shared-object evolution or the switching proof.** | Compare against choosing the best implementation once and include total CPU work and cancellation cost. The result must agree for every accepted input. Traversing concurrently mutable kernel state is not a pure function of captured inputs; a reference acquisition or counter increment is already an effect. The design supplies neither a racing executor nor cost-free cancellation of redundant work. |
| **Move the same kernel function between CPU and SmartNIC** | [XDP offload](https://docs.kernel.org/networking/device_drivers/ethernet/netronome/nfp.html), [FlexNIC](https://homes.cs.washington.edu/~arvind/papers/flexnic-full.pdf), [Lynx](https://cris.technion.ac.il/en/publications/lynx-a-smartnic-driven-accelerator-centric-architecture-for-netwo-2/) and [Wave, previously Tide](https://arxiv.org/abs/2408.17351) already move packet work or OS management to NIC-side execution. A common instruction format does not supply a common heap, helper ABI, scheduler or device capability. **Drop the trivial packet case as prior art and the arbitrary Linux-function case as unsupported.** | A genuine test would move a stateful flow implementation to a physical NIC and back without duplicating effects or losing live state. KVM alone cannot establish that hardware claim. Host BTF pointers, kernel locks, RCU, sleeping operations and KOperations do not automatically exist on a NIC. Coherence, DMA ordering, state transfer and the NIC's supported instruction/helper set need mechanisms and proofs absent from the frozen design. A pure packet function is much easier, and already close to XDP. |
| **One kernel binary boots on every CPU** | [JX](https://www.usenix.org/conference/2002-usenix-annual-technical-conference/jx-operating-system), [Inferno/Dis](https://inferno-os.org/inferno/papers/hotchips.pdf), Singularity and JVM/Wasm OS experiments already exploit portable language code; they still need machine-specific support. **Drop as an immediate eBPFOS capability and as a new bytecode-portability idea.** | Boot the same portable payload on x86 and Arm with explicitly separate target support, then compare Linux-visible results. Today's staged x86 assembly can be carried as native x86 bytes; a BPF container does not translate them. KOperations need per-architecture semantics and lowering. Linux configuration, layouts/BTF, ABI, page tables, entry code, atomics and memory ordering also differ. The design boots an AOT image; a mandatory boot-time JIT is not the existing bootstrap protocol. A package containing two machine-specific images would not prove one portable kernel body. |
| **Containers bring their own verified kernel components without a VM** | [Kata](https://github.com/kata-containers/kata-containers/blob/main/docs/design/virtualization.md) supplies a guest kernel; [gVisor](https://gvisor.dev/docs/architecture_guide/intro/), library OSes and unikernels supply separate personalities. vKernel already loads private per-container modules; MultiK supplies shared-data code views. **Drop packaging and container-specific code as novelty.** | Load a source-derived component from an image through the normal privileged controller, use the same host objects as a peer, and retain transferred handles after container exit. Useful evidence would concern admission, authority and lifetime, not the image manifest. A container cannot select arbitrary incompatible layouts or grant its code broader writes. This is a deployment form of G2, not a separate protection boundary. |
| **Each process requires an entirely verified execution path and gets its proof level per operation** | seL4, verified hypervisors, PCC and attestation already distinguish checked implementations from trusted ones. eBPFOS's tier metadata can classify a conservatively known dependency set at link time. **Drop the claim that the current tier label proves every operation or records its actual executed path.** | A static deployment test could reject a selected view whose reachable closure still requires trusted/native code. It must include callbacks, interrupt/deferred contexts and primitives, not just the first function. Returning the actual path or a per-operation proportion needs execution evidence and adds accounting; it is not provided by static tier labels. No new coverage percentage is defined here. Verification also does not imply source functional correctness or full lifetime/noninterference proofs. |
| **Replay a production operation on a snapshot under another version** | VM snapshots, record/replay, [Kernel REPT](https://www.usenix.org/conference/atc20/presentation/ge), Enoki's scheduler replay and pMVX supply substantial prior machinery, with differing fidelity. **Drop: sharing live objects is not snapshotting them, and eBPFOS supplies no general replay substrate.** | Replay captured inputs and scheduling/device events against both versions, validate the original replay first, and suppress real external effects. A result difference is meaningful only within that replay model. Kernel objects contain aliases, locks, references and external device state; copying their bytes is not a valid independent kernel state. A late-bound version is not a snapshot. A VM snapshot plus a compatible native update is already a strong baseline. |

The Lynx comparison uses its primary institutional abstract, not a complete
paper reading. [vKernel](https://ieeexplore.ieee.org/document/10494778/) remains a primary-record and inherited related-work
comparison. These access limits do not support claims that either system lacks
an uninspected mechanism. Older JVM/Wasm-style systems are credited for the
portable-code idea, not asserted to implement arbitrary Linux relocation.

## Evidence a future KVM demonstration would need

No guest configuration, kernel/compiler identity, trace or timing is fabricated
for this desk study. A future experiment must name its actual source revisions,
configured guest and compiler/verifier/JIT versions, and retain raw guest output
under `results/<run>/`. Use the existing compiler, linker and TEST infrastructure;
this review proposes no second pipeline or new verifier.

For any retained test, require actual verified-tier execution, original and
changed source inputs, the BTF-derived binding/user set, peer work on the same
objects, and negative controls for the property being claimed. Record the
successful native differential oracle separately. Report rejected candidates
honestly; a trusted/native fallback does not demonstrate the verified claim.

A KVM run can expose a bad interleaving, invalid migration or measurable cost.
It cannot prove all interleavings, whole-source equivalence or a universal
literature absence claim. Conversely, a formal theorem does not establish that
the compiled guest implements its premises. The complete configured-image
claim remains subject to the existing paper milestones and measurement rules.

## Limits and conclusion

This review gives priority to the maintainer's fine-grained selection and
bounded self-change ideas, compares the requested third group, and supplies
primary-paper restrictions across the five requested venues. It builds and
executes nothing and changes no design or paper source.

The counterexamples eliminate the broad novelty claims. The three ranked tests
are worthwhile **conditional research experiments**, not established exclusive
use cases. The most defensible potential contribution is making the joint
static-admission and switching contract work on existing Linux implementations
at scale. Demonstrating that contribution may change the assessment; adding
another name for a familiar deployment pattern does not.
