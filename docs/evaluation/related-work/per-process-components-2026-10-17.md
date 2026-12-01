# Per-process kernel components: novelty assessment, 2026-10-17

**Scope.** The claim combines persistent per-process selection of different
implementations of arbitrary kernel components, automatic derivation from
unmodified Linux source, eBPF verification, live switching, and shared remaining
code and state. No located work establishes this complete conjunction. Several
establish substantial subsets; per-process kernels and concurrent function
versions themselves are established ideas. This is a literature assessment,
not evidence that eBPFOS implements the capability.

**FACE-CHANGE (DSN 2014).** Profiles applications and dynamically presents
different minimized kernel-code views inside one VM, without modifying the
guest kernel. It changes code reachability and recovers missing code. Close
on application-specific views and live dispatch; it neither substitutes
arbitrary new algorithms nor verifies versions with eBPF.
[Paper](https://saltaformaggio.ece.gatech.edu/publications/gu2014face.pdf).

**MultiK (2019).** Maps separate, automatically debloated kernel-text copies
per application while explicitly sharing kernel data; ordinary context
switches select the text. Very close architecturally. Its demonstrated
specializations remove unused code from one implementation; it provides
neither eBPF admission nor a general protocol for live replacement with
semantically different implementations.
[Paper, §§2.4–3.2](https://arxiv.org/html/1903.06889).

**SHARD (USENIX Security 2021).** Specializes kernel exposure per application
and syscall, adding context-sensitive CFI hardening. Close to fine-grained
automatic views, including differently instrumented executions. Its security
argument concerns reachable code and control flow, rather than arbitrary
algorithm replacement, eBPF verification, or cross-version state compatibility.
[Paper](https://www.usenix.org/conference/usenixsecurity21/presentation/abubakar).

**Kernel debloating.** Kurmus et al. automatically derive workload/hardware
specific build configurations; later specialization work also removes unused
paths. This establishes automatic specialization from existing source, but
normally produces a deployment image, without simultaneous process-specific
implementations, verifier admission, or live state-preserving switching.
[NDSS 2013 paper](https://www.ndss-symposium.org/ndss2013/ndss-2013-programme/attack-surface-metrics-and-automated-compile-time-os-kernel-tailoring/).

**DynAMOS (EuroSys 2007).** Adaptive function cloning redirects calls among
concurrent editions, explicitly motivating different processes using different
subsystem editions. Demonstrations include scheduler changes, adaptive paging,
and pipefs adaptation. This is the closest functional predecessor, not merely
global patching. Updates were manually prepared and assumed correct; shadow
structures and synchronized update phases handle particular state changes.
It lacks automatic unmodified-source derivation and eBPF verification.
[Paper, §§1, 4–5](https://doi.org/10.1145/1272996.1273031),
[author publication record](https://research.ibm.com/publications/dynamic-and-adaptive-updates-of-non-quiescent-subsystems-in-commodity-operating-system-kernels).
The original PDF host failed DNS; indexed primary-text excerpts were available.

**Ksplice (EuroSys 2009).** Automatically converts many ordinary source patches
into native function replacements over preserved live state. Persistent-data
semantic changes require programmer assistance. Close on automatic extraction
and rebootless replacement; its purpose is system-wide upgrading, without
persistent application-selected versions or eBPF verification.
[Paper](https://pdos.csail.mit.edu/6.828/2010/readings/ksplice.pdf).

**Linux livepatch/kGraft.** Per-task patch state already allows old and new
functions to coexist over shared data. Stack checks and kernel-exit boundaries
maintain transition consistency. Very close to dispatch and switching, but
designed to converge tasks to one patch state, without a supported persistent
per-application version-selection interface, automatic arbitrary compilation,
or eBPF admission.
[Consistency model](https://docs.kernel.org/livepatch/livepatch.html#consistency-model).

**kpatch.** Builds livepatch modules by compiling original/patched sources and
extracting changed native functions. Close on automated packaging; neither
verifies arbitrary replacements nor supplies persistent per-process choices.
Its author guide explicitly requires human analysis of data-layout and semantic
changes: successful construction does not establish safe shared-state use.
[Project](https://github.com/dynup/kpatch),
[guide](https://github.com/dynup/kpatch/blob/master/doc/patch-author-guide.md).

**K42.** Supports per-resource object implementations, simultaneous policies,
and hot swapping with quiescence and state transfer. Close on application
customization plus replacement, including different policies per open file or
page cache. Its deliberately object-oriented OS architecture supplies the
boundaries; it does not automatically transform unmodified Linux or use the
eBPF verifier.
[Architecture paper](https://ab.id.au/papers/k42-osr06.pdf).

**PROTEOS (ASPLOS 2013).** Replaces OS service processes transactionally, using
state quiescence, compiler-assisted state transfer/checking, and rollback.
Close on automated migration and update consistency. It restructures MINIX 3
around isolated event-driven services; it does not run arbitrary Linux
implementations concurrently against the same kernel objects or verify them
with eBPF.
[Paper](https://download.vusec.net/papers/asplos-2013.pdf).

**Ginseng (PLDI 2006).** Compiler transformations, update points, and type/state
transformers enable live C-program upgrades with static safety analysis.
Close on automatic update machinery and representation management. Its
evaluated targets were single-threaded servers requiring some source changes;
it does not establish shared-state, per-process Linux component versions or
eBPF admission.
[Paper](https://www.cs.umd.edu/~mwh/papers/ginseng.pdf).

**Per-cgroup struct_ops.** The May 2026 patch series attaches subsystem
operation tables through cgroup links and hierarchy rules. Close on choosing
verified implementations by workload within one kernel. Each subsystem must
explicitly support the attachment type: it is an extension interface, not
automatic compilation of arbitrary kernel functions or their state protocols.
[Author's patch](https://lists.openwall.net/netdev/2026/05/19/427).

**sched_ext.** Loads replaceable eBPF scheduling policies while Linux retains
core mechanisms. By the August 2026 upstream merge, hierarchical sub-schedulers
could own cgroup subtrees with revocable CPU grants. Very close for the
scheduler-policy example; this example alone is not novel. Policies target
dedicated callbacks rather than automatically compiled arbitrary scheduler,
MM, or filesystem implementations.
[Documentation](https://docs.kernel.org/scheduler/sched-ext.html),
[dated merge](https://code.googlesource.com/linux/torvalds/linux/+/11260c335ec6071af5543aef73000b28f041c124).

**cache_ext (SOSP 2025).** Runs different eBPF page-cache policies per cgroup,
preserving cross-process page sharing through framework-controlled lists and
reference validation. Very close for workload-specific MM policy over shared
resources. Developers implement a restricted policy interface; it does not
automatically lift arbitrary existing MM functions or permit arbitrary shared
representation changes.
[Paper](https://www.asafcidon.com/uploads/5/9/7/0/59701649/cache_ext.pdf).

**Syrup (SOSP 2021).** Lets colocated applications express distinct scheduling
policies across threads, networking, and NIC queues, using eBPF and userspace
scheduling. Close to multi-tenant, application-specific policy composition.
Its matching-function abstraction and supplied mechanisms bound customization;
it does not derive arbitrary Linux components automatically or solve general
cross-version shared-state evolution.
[Paper](https://web.stanford.edu/~kkaffes/papers/syrup.pdf).

**Other eBPF policy frameworks.** BPF LSM supplies runtime security policies at
existing hooks. Xkernel (OSDI 2026 artifact) synthesizes BPF interventions to
tune formerly fixed performance constants with transition-consistency modes.
Both are adjacent: customizable hooks or constant-derived computations leave
the native implementation in place, without establishing arbitrary verified
component replacement per process.
[LSM documentation](https://docs.kernel.org/bpf/prog_lsm.html),
[Xkernel artifact](https://github.com/xkernel-org/Xkernel).

**Library OSes / different OS per process.** Drawbridge packages OS services
with an application; Graphene coordinates multiple libOS instances to preserve
POSIX sharing. Close to independent OS personalities on one host. Their
application-side state and mediated coordination differ from two component
versions directly manipulating shared Linux kernel objects; neither provides
the claimed compilation, verification, and switching combination.
[Drawbridge](https://www.microsoft.com/en-us/research/project/drawbridge/),
[Graphene](https://oscarlab.github.io/papers/tsai14graphene.pdf).

**Unikernels.** Unikraft composes specialized micro-libraries, including
schedulers, allocators, and network stacks, into application-specific images.
Close on component choice and specialization; separate instances retain
separate OS state. They do not provide arbitrary live component versions over
one Linux kernel's shared state or eBPF verification.
[Paper/artifact](https://github.com/unikraft/eurosys21-artifacts).

**Exokernel (SOSP 1995).** Securely multiplexes resources while untrusted library
OSes implement application-specific abstractions and policies. A foundational
precedent for different OS implementations per application. It separates
protection from management rather than automatically deriving verified,
replaceable components of an existing shared Linux kernel.
[Paper](https://doi.org/10.1145/224056.224076).

**Barrelfish / multikernels (SOSP 2009).** Organize the machine as communicating
per-core OS nodes with replicated state. Close to heterogeneous implementations
cooperating as one OS, but the partition is principally per core, and explicit
replication replaces implicit shared-state mutation. There is no automatic
Linux-to-eBPF per-process component pipeline.
[Paper](https://timharris.uk/papers/2009-sosp.pdf).

**Kgent (2024).** Synthesizes eBPF extensions from natural-language requests,
using comprehension, symbolic execution, and verifier feedback. Close on
automated creation of admitted kernel extensions; generated hook programs
do not establish semantics-preserving compilation of arbitrary unmodified
Linux or concurrent component versions sharing kernel state.
[Paper](https://escholarship.org/uc/item/3jg1f0jr).

**SchedCP / sched-agent (2025).** Agents analyze workloads, synthesize/select
policies, validate them, and deploy through sched_ext. Close on autonomous live
adaptation. Its scope is scheduler policies and their control plane; it does
not automatically compile arbitrary Linux implementations or establish
cross-version state compatibility.
[Preprint](https://arxiv.org/abs/2509.01245).

**OS-R1 (2025).** Uses LLM agents trained with reinforcement learning to explore
Linux configuration changes. Adjacent on automatic adaptation, distant on
implementation replacement: configuration search does not produce verified,
coexisting per-process component versions.
[Preprint](https://arxiv.org/abs/2508.12551).

**pMVX (AgenticOS 2026).** Evaluates scheduler variants concurrently in isolated
OS instances, learns workload-to-policy mappings, and actuates policies through
sched_ext. Close in motivation and multi-version terminology; its separate
evaluation instances avoid the central shared-state consistency problem.
[Workshop paper](https://os-for-agent.github.io/papers/AgenticOS_2026_paper_17.pdf).

**AKTS (September 2026).** Preverifies an eBPF policy library and switches
scheduler behavior through an index resolved by tail calls. Very close to
verified live policy switching; it does not establish persistent per-process
versions of arbitrary source-derived Linux components. GPU kernel-evolution
systems concern a different meaning of kernel.
[Preprint](https://arxiv.org/abs/2609.12276).

**Verdict.** Potential novelty lies in the complete automatic
Linux-source-to-verified-component pipeline combined with persistent
per-process composition and live switching. DynAMOS is the closest functional
predecessor; MultiK supplies the closest shared-data/text-view architecture;
sched_ext and cache_ext already cover important policy examples. A broad
claim to invent per-process kernels or live concurrent versions is untenable.

**Strongest risk: consistency.** Separate verifier acceptance does not prove
that two implementations preserve common invariants under interleaving.
Identical layouts can conceal incompatible field meanings or lock order.
Contracts must cover representation, synchronization, ownership/lifetimes,
callbacks, interrupts, in-flight calls, migration, and rollback. Passing a
file descriptor across views forces a choice: preserve the object's version,
translate its state, or prove both versions interoperable. Quiescence solves
replacement timing, not indefinite mixed-version compatibility;
[livepatch's consistency model](https://docs.kernel.org/livepatch/livepatch.html#consistency-model)
already exposes this distinction. Thus “arbitrary” must
mean arbitrary component boundaries subject to compatibility obligations,
not arbitrary incompatible algorithms. The repository's
[design](../../design.md#per-process-kernels) likewise defaults shared global
state to one implementation unless interleaving compatibility is proved.
Equivalent specializations alone amount chiefly to verified MultiK-style
execution. Stronger novelty needs demonstrated compatibility of different
algorithms: the [2026 sched_ext merge](https://code.googlesource.com/linux/torvalds/linux/+/11260c335ec6071af5543aef73000b28f041c124)
itself reports migration-ownership and interleaved-selection corruption fixes.
