# New capabilities enabled by eBPFOS

Research assessment, 2026-10-06. The reference is the end state in
[design.md](../design.md): automatic compilation of unmodified Linux source,
stock-verifier admission, functions and types as safety units, components as
groups, and replacement with state migration and an effect ledger.
**Everything below is a proposed capability or experiment, not an executed
eBPFOS result.** Prior measurements retain their original workload and scope.

The defensible novelty is a combination: make existing Linux implementation
code statically admissible and safely replaceable at function/type granularity,
then use that mechanism for stateful, application-specific kernels at run time.
Live update, specialization, isolation, and tracing individually have precedents,
cited below. A literature comparison cannot establish universal impossibility
or justify an unrestricted “first” claim.

## Constraints that change the claims

- **One layout per type per epoch.** Concurrent code variants may share that
  layout. Incompatible layouts of the same type cannot coexist per tenant under
  the present design. Distinct variant-private type identities would require an
  explicit extension and a safe boundary for shared objects.
- **BTF describes representation, not meaning.** Retaining fields does not prove
  a cross-version semantic migration. Pointer aliases, locks, reference counts,
  and external state also need preservation. Unsupported migrations must be
  rejected; the design's migration-generator theorem is an obligation.
- **Verification is not functional correctness or recovery.** Permitted-field
  corruption, a wrong return value, or repeated bounded steps without global
  progress can still break a service. The ledger reverses registrations and
  resource lifetimes; it cannot undo a packet already sent or arbitrary committed
  filesystem I/O.
- **Per-function authority remains an implementation obligation.** IR write sets
  alone do not enforce access restrictions. See the unresolved writable-object
  representation in [kernel-writes.md](../idioms/kernel-writes.md). Replacement
  must not grant itself new rights merely by declaring a larger write set.

## Ranking: novelty × feasibility

Scores are editorial judgments, not measured probabilities. Novelty (N): 1 is
mostly an existing capability, 5 is a strong distinguishing combination.
Feasibility (F): 1 requires substantial additional mechanisms, 5 fits a small
extension once the first complete subsystem and its switching runtime work.
Scores are conditional on that milestone, not estimates of current readiness.
Ties favor a clearer BusyBox demonstration.

| Rank | Capability | N | F | Product | Main constraint |
|---|---|---:|---:|---:|---|
| 1 | Stateful subsystem upgrade, including layout changes | 5 | 3 | 15 | Semantic migration and complete accessor closure |
| 2 | Application specialization, including data layouts | 4 | 3 | 12 | Valid constants; shared-layout migration |
| 3 | Temporary kernel capabilities with complete teardown (added) | 3 | 4 | 12 | Complete effect discovery and cancellation |
| 4 | Static least write privilege for each function | 5 | 2 | 10 | Verifier-enforced representation is unresolved |
| 5 | Compatible subsystem versions per tenant | 4 | 2 | 8 | Shared types and cross-tenant object transfer |
| 6 | Profile-guided re-optimization while running | 2 | 4 | 8 | Compile/admit cost versus phase duration |
| 7 | Per-application loading/debloating | 2 | 3 | 6 | Sound reachability; enforcement of tenant access |
| 8 | Live regrouping of components without changing authority (added) | 3 | 2 | 6 | Recompilation/inlining expands replacement closure |
| 9 | Instrumented implementation variants on demand | 1 | 5 | 5 | Context safety and observer effects |
| 10 | Function-granular containment and component micro-reboot | 4 | 1 | 4 | Recovery semantics extend beyond static memory safety |
| 11 | Architecture-portable kernel components | 2 | 2 | 4 | Layout, memory model, hardware and KOperations |

## 1. Stateful subsystem upgrade across Linux versions

**Prior work and delta.** Ksplice automatically handled 56 of 64 significant
x86-32 Linux security patches from May 2005–May 2008 without new programmer
code; its common automatic case excludes semantic changes to persistent state
([EuroSys 2009, abstract and §6](https://ksplice.oracle.com/doc/ksplice.pdf)).
Code-and-data updates already exist in K42
([USENIX ATC 2005](https://www.usenix.org/legacy/event/usenix05/tech/general/full_papers/baumann/baumann_html/)),
automatic type-changing state transfer in PROTEOS
([ASPLOS 2013, §5](https://download.vusec.net/papers/asplos-2013.pdf)), and core
component evolution in Theseus
([OSDI 2020, §7.1](https://www.usenix.org/system/files/osdi20-boos.pdf)).
The proposed advance is their combination with automatic componentization of
unmodified Linux and statically admitted replacements/migrations, rather than
live update itself. Do not claim arbitrary Linux-version upgrades.

**Needs.** Discover every function accessing a changed type, including inlined
accesses; quiesce calls and restart waits; migrate all live objects and aliases;
publish the accessor closure atomically; rebind ledger entries. Layout-compatible
interfaces to the rest of the kernel are required, or the update closure grows.
A semantic change needs a refinement argument or explicitly specified migration.

**Benefit.** Preserve open descriptors, buffered data, and application progress
during maintenance. Theseus's synchronous-to-asynchronous channel evolution had
**385 μs median downtime**; that is an availability precedent, not a Linux or
eBPFOS latency prediction ([OSDI 2020, §7.1](https://www.usenix.org/system/files/osdi20-boos.pdf)).

**Demonstration.** Choose two actual upstream Linux revisions with a supported
pipe-state layout change after inspecting their diffs. Switch the complete pipe
closure with buffered bytes, blocked readers/writers, poll users, and concurrent
close. Compare each revision separately with its native oracle; check retained
stream contents, wakeups, rollback, and pause distribution. A compiler-generated
field reorder is a useful migration pilot but does **not** demonstrate a
cross-Linux-version upgrade.

## 2. Specialize kernel paths and data for one application

**Prior work and delta.** Synthesis already generated specialized routines by
factoring invariants, collapsing layers, and using executable data structures
([Computing Systems 1988](https://www.seltzer.com/margo/teaching/CS508.19/papers/pu88.pdf)).
The Tempo toolkit specialized Linux signal delivery and supported replacement
of specialized code ([ACM TOCS 2001, §§3.5, 4.3](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Application-requested specialized protocol code loaded into the kernel also
predates eBPFOS ([IEEE LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
The proposed delta is a generic, verified transformation/replacement path over
unchanged Linux input, including coordinated live data-layout changes and clean
variant retirement. Partial evaluation and path fusion themselves are not new.

**Needs.** An LLVM specialization pass and justified application constants;
invalidation on changes to those constants; object-associated entry binding;
verified resulting closure. Removing a feature must preserve the application's
contract and handle previously created objects. Fusion must preserve locking,
fault handling, and observable ordering. A shared type's optimized layout switches
for all its users; per-application layouts require private types or an extension.

**Benefit.** Fewer instructions, calls, and bytes per object. Tempo reported
**2× application-level improvement** for its signal-heavy experiment, and **7×
static / 2× dynamic packet-filter interpretation speedups**; the latter included
generation cost. These old experiments establish opportunity, not expected
BusyBox speedups ([TOCS 2001, §§4–5](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
The Linux protocol-specialization paper's abstract reports **about 25% faster
code, up to 20× smaller code, and up to 21% higher throughput** in its three-platform
experiments ([LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).

**Demonstration.** Specialize the pipe closure first for immutable creation-time
properties supported by Linux, then for an explicit application contract.
Attempt feature removal and fusion separately from a hot/cold field-layout
transformation; keep capacity, poll, blocking, and error semantics unless the
contract explicitly changes. Run BusyBox producer/consumer pipelines in the
minimal kernel; report throughput, cycles/byte, object bytes, verification time,
and compile/load/switch amortization against both native Linux and generic
eBPFOS. Unsupported assumptions must prevent publication or invalidate the
variant before they change.

## 3. Temporary kernel capabilities with complete teardown (added)

**Prior work and delta.** Nooks already tracked kernel resources for cleanup and
recovery ([SOSP 2003, §§3–4](https://nooks.cs.washington.edu/nooks-sosp.pdf)).
Linux livepatch already provides state compatibility/restoration APIs, with
callbacks responsible for cleanup ([kernel documentation, accessed 2026](https://docs.kernel.org/livepatch/system-state.html)).
Cordis formalizes revertible effects and reactive dependencies for dynamic
composition ([arXiv preprint, 2026; no conference venue asserted](https://arxiv.org/abs/2608.25512)).
The candidate advance is **automatic lifetime management of implementation
effects discovered from unchanged Linux register/unregister idioms**, integrated
with concurrent calls and verified stateful replacement. Crediting Cordis is
essential; an effect ledger is not itself a new invention.

**Needs.** Sound discovery of registrations, object references, and asynchronous
effects; ownership by code version; cancellation/drain before retirement;
dependency-aware removal and atomic rebinding. Effects without a valid inverse
must block removal or require a specified handoff. Teardown must preserve shared
objects and resources belonging to other versions.

**Benefit.** Install a short-lived feature or diagnostic variant, then remove it
without stale callbacks, leaked timers, or reboot. Measure cleanup completeness
and pause time; the cited sources supply no transferable eBPFOS speedup.

**Demonstration.** Use actual pipe-closure effects found by analysis: for example,
ops entries and asynchronous notification registrations if present in the chosen
closure. Switch/remove during callback activity, blocked waits, and application
exit. Force failure at preparation/migration/publication stages and confirm the
old service remains usable. Repeated cycles must return live registration and
allocation counts to the appropriate baseline. A timer/notifier absent from the
pipe closure belongs in a separate closure test, not a fabricated pipe result.

## 4. Static least write privilege per function

**Prior work and delta.** SVA compiled Linux to a typed virtual instruction set
and combined analysis with runtime checks
([SOSP 2007, §§3–4](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
KSplit analyzed field sharing and synchronization for driver isolation
([OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe)).
PerspicuOS mediated privileged writes in a nested kernel
([ASPLOS 2015](https://nathandautenhahn.com/downloads/publications/asplos200-dautenhahn.pdf)).
The proposed distinguishing property is an enforced, source-derived field write
set **for every function**, independent of its component grouping, with static
admission instead of dynamic write mediation.

**Needs.** Sound alias/effect analysis and immutable authority contracts; actual
stock-verifier enforcement of field bounds, lifetime, access kind, and call
authority; no rights widening through casts, helpers, inlining, or regrouping.
Computing permissions from trusted source limits accidental code behavior; it
does not establish that the source has semantically minimal privilege.

**Benefit.** Restrict memory corruption's reach without a check on each write.
“Near-zero overhead” is a hypothesis about incremental authority enforcement,
not total eBPFOS cost. PerspicuOS reported **<1% average Apache overhead and
2.7% kernel-compile overhead** for its different enforcement architecture
([ASPLOS 2015, abstract](https://nathandautenhahn.com/downloads/publications/asplos200-dautenhahn.pdf)).

**Demonstration.** Within a complete pipe closure, grant a selected function its
original field set and try mutations that write a neighboring valid field,
reach it through an alias/callee, or publish an unauthorized pointer. Show actual
verifier rejection under the fixed contract and unchanged valid output in KVM.
Measure added instructions and cycles relative to the same admitted closure
without that authority restriction. A compiler diagnostic alone cannot support
a verifier-enforced claim.

## 5. Different subsystem versions per container or tenant

**Prior work and delta.** MultiK ran multiple application-specialized Linux text
images without virtualization and shared the original kernel data; it also
evaluated Docker deployments ([arXiv preprint 2019, §3.2 and appendix A.1; no conference
venue asserted](https://arxiv.org/pdf/1903.06889)). Thus “different kernels for
applications on one host” is already possible. The proposed advance is
independently verified **implementation versions of selected subsystems**, with
stateful replacement and effect retirement, instead of reduced views of one
implementation's text.

**Needs.** Bind versions to kernel objects rather than just the current task;
retain common shared layouts/contracts; account for IRQ/workqueue execution and
descriptor inheritance/transfer. Keep the version association with a transferred
object. Tenant-specific incompatible versions of a shared type are outside the
current one-layout design.

**Benefit.** Roll out a compatible subsystem update to one tenant while keeping
others on the old implementation; avoid separate whole-kernel instances. MultiK
reported **0.19% Apache overhead** in its specialization example, which sets a
strong overhead comparison, not an eBPFOS estimate
([2019 preprint, abstract](https://arxiv.org/pdf/1903.06889)).

**Demonstration.** Run two BusyBox pipeline groups using distinct compatible pipe
implementations on one minimal kernel. Update one group's objects, transfer or
inherit a descriptor between groups, and exercise deferred work. Compare both
groups with their own native implementation oracles. Measure interference and
variant text/state footprint. Namespace labels alone do not prove isolation.

## 6. Profile-guided re-optimization while code runs

**Prior work and delta.** Tempo's replugging already supported replacing
specialized code concurrently ([TOCS 2001, §3.5](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Kernel profile-guided optimization is established: a Meta developer reported
**2% improvement for one production application** after applying BOLT to a
kernel ([LLVM developer report, 2024; not a peer-reviewed kernel result](https://discourse.llvm.org/t/optimizing-the-linux-kernel-with-autofdo-including-thinlto-and-propeller/79108)).
The proposed delta is publishing a newly optimized, statically admitted Linux
closure into the running kernel with its existing state and registrations.

**Needs.** Profiling, preserved LLVM IR, standard LLVM optimization, stock BPF
codegen/verifier/JIT, and epoch publication. No project-specific JIT or code cache.
Preserve function contracts; profile likelihood is not a valid correctness
assumption. Discard stale profiles or unprofitable variants.

**Benefit.** Adapt to workload phases without restarting the application. The
2% report is evidence that kernel code layout matters, not evidence for online
optimization or an eBPFOS gain.

**Demonstration.** Alternate small-message and bulk BusyBox pipe phases; collect
profiles, rebuild the closure, and switch under load without a layout change.
Compare generic, offline PGO, and online PGO. Report end-to-end cycles, pause,
compiler/admission cost, and break-even phase length; a faster hot loop alone is
insufficient.

## 7. Per-application debloating: load only needed functions

**Prior work and delta.** MultiK already supported function/basic-block kernel
reduction. Its Apache example removed **93.68% of code and 19 of 23 evaluated
known vulnerabilities** ([2019 preprint, abstract and §4](https://arxiv.org/pdf/1903.06889)).
The candidate delta is loading and retiring dependency-complete verified
functions with their state/effects as an application's needs change. “Only what
the application uses” is not new, and a training trace is not a completeness proof.

**Needs.** Conservative reachability including indirect calls, interrupts,
cleanup, uncommon error paths, and shared system services; generic safe loading
on legitimate new demand. Global removal and restricting one application's
reachable code are different properties. If another tenant's code remains
globally callable, per-application attack-surface reduction is unproven.

**Benefit.** Less resident text and fewer reachable unused implementations.
MultiK's counts apply to its profiles/kernel, not to verified BusyBox or present
Linux vulnerability coverage. eBPFOS must measure reachable code and resource
cost, not simply count unloaded functions.

**Demonstration.** On the minimal kernel, contrast kernel closures for BusyBox
`cat`, pipe pipelines, and a broader applet suite. Include error/cleanup tests
and interrupt/system closures. Remove a now-unneeded closure, then add a workload
needing it. Report text bytes, admission/first-use delay, remaining executable
entry reachability, and behavior on paths not observed during training.

## 8. Live component regrouping without changing authority (added)

**Prior work and delta.** FlexOS decouples OS protection choices from its
implementation and explores configurable compartmentalization
([ASPLOS 2022, §§3–4](https://owl.eu.com/papers/flexos-asplos22.pdf)).
The eBPFOS-specific opportunity is to change **performance/update grouping** at
run time while keeping function write contracts and type epochs authoritative.
This is not changing isolation strength: groups are not safety boundaries.
Novelty is tentative and rests on demonstrating live regrouping of automatically
compiled Linux, rather than selectable OS modularity generally.

**Needs.** Rebuild/link groups through ordinary LLVM passes, retain authority
and type contracts, and switch the resulting replacement closure. Inlining must
carry constituent authority and expand invalidation dependencies; previous
verification results cannot blindly be reused after code changes.

**Benefit.** Put frequently interacting functions in one optimization unit to
recover inlining, or split cold functions for smaller future updates. There is
no cited speedup for this exact capability; optimization may instead increase
load cost or text size.

**Demonstration.** Build the complete pipe closure in two legal groupings, one
favoring a measured hot edge and one allowing a smaller cold-path update.
Switch under load with unchanged layouts. Report instructions/cycles, rebuilt
functions, verification time, text bytes, and repeated unauthorized-write
rejections. This is an optional extension after the main switch demonstration.

## 9. Instrumented variants of any function on demand

**Prior work and delta.** DTrace already provided dynamic kernel/user
instrumentation with **zero probe effect when disabled** and about **30,000
kernel instrumentation points** even on small systems
([USENIX ATC 2004](https://www.usenix.org/conference/2004-usenix-annual-technical-conference/dynamic-instrumentation-production-systems)).
Linux Kprobes probes most kernel code but excludes blacklisted locations
([kernel documentation, accessed 2026](https://docs.kernel.org/trace/kprobes.html)).
The incremental opportunity is to replace a compiled implementation with a
verified variant exposing internal state or branch/value instrumentation, then
fully retire it; on-demand observability itself is not new.

**Needs.** Compiler insertion, bounded telemetry, context-correct instrumentation,
and epoch retirement. “Any function” requires solutions for entry/NMI paths and
the verifier/runtime's own instrumentation; it is not established by a pipe demo.

**Benefit.** Diagnostics without permanently instrumenting every function.
Disabled and enabled costs must both be measured; DTrace prevents claiming
zero-disabled-overhead tracing as a new capability.

**Demonstration.** Switch pipe read/write variants with counters for internal
branches and ring occupancy, then remove them during workload execution.
Compare stream semantics and poll/block behavior, count dropped telemetry, and
measure enabled overhead plus performance after retirement. Claim the measured
closure's coverage, not universal instrumentation.

## 10. Function-granular fault containment and micro-reboot

**Prior work and delta.** Nooks isolated/recovered existing Linux extensions;
in **2,000 fault-injection tests** it automatically recovered **99% of faults
that otherwise crashed Linux** ([SOSP 2003, abstract and §5](https://nooks.cs.washington.edu/nooks-sosp.pdf)).
Theseus recovered core-component faults in a system designed for state control
([OSDI 2020, §7.2](https://www.usenix.org/system/files/osdi20-boos.pdf)).
KFlex separates verified kernel-resource safety from runtime-isolated extension
heaps ([SOSP 2024, §3](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf));
heap isolation is not static verification of heap accesses. The proposed delta
is source-derived per-function protection throughout Linux plus replacement of
the affected closure, not the invention of kernel fault recovery.

**Needs.** Static rejection of unsafe code, and separately a fault detector,
recoverable state, lock/reference repair, and defined client-visible recovery.
Valid writes can corrupt abstract state. Restarting code without recovering that
state is not a micro-reboot; hardware faults are not prevented by verification.

**Benefit.** Avoid system-wide disruption when a locally recoverable component
fails. Theseus recovered **69% of manifested faults** among **800,000 injected
faults**, of which **0.083% manifested**; it also reported recovery failures
([OSDI 2020, §7.2](https://www.usenix.org/system/files/osdi20-boos.pdf)).
These conditional recovery percentages are not eBPFOS protection rates.

**Demonstration.** First show unsafe function variants rejected before execution.
Then test allocation failure and an explicit recoverable service error while
another pipe remains active; switch/reinitialize only state whose contract
permits it. Check open descriptors, locks, references, and client errors. Losing
buffered bytes must be reported. Treat broader micro-reboot as future work until
the recovery mechanism exists.

## 11. Architecture-portable kernel components

**Prior work and delta.** SVA already proposed a typed virtual ISA for kernel
and application execution with abstract privileged operations
([SOSP 2007](https://llvm.org/pubs/2007-SOSP-SVA.html)).
libbpf CO-RE already relocates BPF accesses across kernel layouts/configurations
([official documentation, accessed 2026](https://libbpf.readthedocs.io/en/latest/libbpf_overview.html)).
Neither concept is novel here. The candidate advance is reusable automatically
compiled, verified Linux implementation components together with compatible
replacement contracts. CO-RE access relocation does not migrate live kernel state.

**Needs.** Host JIT support, identical compatible type representations or
target-specific recompilation, endian/word-size handling, source memory-model
preservation, and target implementations/proofs for KOperations. Architecture
assembly and hardware entry remain target-dependent. Do not promise one
unchanged binary for every Linux architecture.

**Benefit.** Reuse compiler lowerings and hardware-independent component logic;
reduce repeated implementation work. SVA's Linux port required **fewer than 300
changed lines in machine-independent kernel/driver code**, alongside treating
SVA as a new architecture ([SOSP 2007, abstract](https://llvm.org/pubs/2007-SOSP-SVA.html)).
That demonstrates a prior virtual-ISA port, not cross-architecture binary reuse
or an eBPFOS engineering-effort estimate.

**Demonstration.** Admit and exercise the same pipe-source closure under real
x86-64 and arm64 KVM with the corresponding native oracles. Publish byte-identical
objects only when layout/ABI/operations allow it; otherwise report both target
builds. Repeat switching and atomics/ordering tests on each. A host cross-build
or software-emulated boot is only a diagnostic, not execution evidence.

## Recommended paper story and evidence

Use **two central capabilities**: (1) state-preserving replacement of a complete
Linux subsystem, including a supported type-layout change, and (2) verified
application specialization of that subsystem with measured end-to-end benefit.
Use **complete effect teardown** as the third capability if the first closure
has enough genuine asynchronous/registration effects to make it substantive;
otherwise present it as a required part of safe replacement. Static write
authority is a foundational safety contribution once enforcement is demonstrated.

The distinguishing claim should be scoped to **automatically compiled Linux
closures that have actually been admitted and run**. A pipe result supports one
complete subsystem; it does not establish a verified whole kernel, arbitrary
cross-version migration, incompatible tenant layouts, or general fault recovery.

At milestone one, use an eBPF driver that constructs objects through the
closure's exports and reproduces BusyBox-relevant operations. Report this as a
closure test. Actual BusyBox syscall execution through the eBPF kernel requires
the minimal-kernel milestone; it must not be demonstrated by silently routing
calls through native Linux. Native Linux runs separately as the semantic oracle.

For each executed experiment preserve real KVM output under `results/<run>/`,
compiler/verifier identities, raw rejections, source revisions, and the full
admitted call closure. Measure steady-state cost separately from compilation,
verification, quiescence, migration, and retirement. Check data preservation,
cross-version calls, stale effects, and failed-switch rollback under concurrent
load. These are proposed measurements; this research lane ran no KVM experiment.

## Related-work lane integration

Checked `docs/related-work/live-update.md` (RW1) and
`docs/related-work/extensibility-and-specialization.md` (RW2); neither had landed
at delivery. The comparisons above use directly searched primary sources.
Reconcile these notes with those lanes when available, especially the scope of
live update, field authority enforcement, and prior Linux specialization.
