# New capabilities enabled by eBPFOS

Research assessment, revised 2026-10-07. The reference is the end state in
[design.md](../design.md): automatic compilation of unmodified Linux source,
stock-verifier admission, functions and types as safety units, components as
groups, and replacement with state migration and an effect ledger.
**The capabilities and demonstrations below are proposals, not executed
eBPFOS capability results.** Prior measurements retain their original workload
and scope.

The novelty sought is **stateful, application-specific implementation replacement
inside an automatically compiled, statically admitted Linux kernel**, under one
function/type authority and retirement contract. Individual mechanisms have
precedents below; literature comparison does not establish an unrestricted
“first” claim. This assessment incorporates [RW1](live-update.md) and
[RW2](extensibility-and-specialization.md), citing their underlying sources.

## Constraints that change the claims

- **One logical type version per epoch.** Code variants share the published
  version. The design's lazy option may retain tagged old physical representations
  behind a migration protocol; that temporary coexistence does not permit
  independent incompatible layouts per tenant. Distinct variant-private type
  identities require an extension and a safe boundary for shared objects.
- **Direct calls require a coordinated publication.** Exposing new callees
  before draining old callers permits mixed-version calls; an entry-pointer
  store cannot publish every direct call, callback, and layout atomically.
  The [switching protocol](../idioms/component-switching.md) closes affected
  admission, drains old execution, then publishes the complete graph. Abort
  before commit restores old state; switching back after commit is a new update
  that must preserve work completed since commit.
- **Specialization needs a compiler, not just switchability.** Partial evaluation,
  aggregate relayout, and fused-path generation need generic LLVM transformations
  and semantic validation. The baseline compiler preserves source layouts;
  runtime replacement alone does not generate optimized data layouts.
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
- **Stock admission is part of the claim.** VEP verifies annotated C/bytecode
  with a separate checker ([NSDI 2025](https://www.usenix.org/conference/nsdi25/presentation/wu-xiwei));
  BCF adds proof-guided refinement to Linux's verifier
  ([SOSP 2025](https://haosun.info/assets/pdf/BCF.pdf)). Their approaches are prior
  verification capabilities, not evidence that unchanged stock admission of a
  complete Linux closure works. Neither is a permitted fallback for this design.

## Ranking: novelty × feasibility

Scores are editorial judgments, not measured probabilities. Novelty (N): 1 is
mostly an existing capability, 5 is a strong distinguishing combination.
Feasibility (F): 1 requires substantial additional mechanisms, 5 fits a small
extension once the first complete subsystem and its switching runtime work.
Scores are conditional on that milestone, not estimates of current readiness.
Ties favor a clearer BusyBox demonstration.
Specialization's score concerns live admitted code/data evolution, rather than
offline Kconfig reduction or running an application at kernel privilege.
Code-only application-constant specialization would score N=1: Linux TCP/IP
already supported it dynamically; the N=4 combination requires demonstrated
live layout/accessor evolution and the stated safety/retirement contract
([LCN 2004, §§II–IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
The initial data-layout experiment optimizes the single shared representation
for a target workload; it does not assume concurrent private layouts per
application. Application-specific code can share that published layout.
The detailed comparisons below explain why tracing, PGO and debloating have low
novelty scores, while tenant layout divergence, recovery and replacement of the
safety machinery have low feasibility.
Instrumentation's F=5 covers bounded branch/occupancy recording in admitted
contexts; provenance and race diagnostics require broader mechanisms.

| Rank | Capability | N | F | Product | Main constraint |
|---|---|---:|---:|---:|---|
| 1 | Stateful subsystem upgrade, including layout changes | 5 | 3 | 15 | Semantic migration and complete accessor closure |
| 2 | Application specialization, including shared data layouts | 4 | 3 | 12 | Valid constants; migration of every layout user |
| 3 | Temporary kernel capabilities with complete teardown (added) | 3 | 4 | 12 | Complete effect discovery and cancellation |
| 4 | Static least write privilege for each function | 4 | 2 | 8 | Stock field-policy precedent; general representation unresolved |
| 5 | Per-application loading/debloating | 2 | 3 | 6 | Sound reachability; enforcement of tenant access |
| 6 | Live regrouping of components without changing authority (added) | 3 | 2 | 6 | Recompilation/inlining expands replacement closure |
| 7 | Instrumented implementation variants on demand | 1 | 5 | 5 | Split Kernel/PartiSan precedents; context and diagnostic history |
| 8 | Profile-guided re-optimization while running | 1 | 4 | 4 | KernInst precedent; strong native PGO/BOLT baseline and break-even |
| 9 | Compatible subsystem versions per tenant | 2 | 2 | 4 | vKernel/vBPF precedents; object attribution and shared types |
| 10 | Architecture-portable kernel components | 2 | 2 | 4 | Layout, memory model, hardware and KOperations |
| 11 | Function-granular containment and component micro-reboot | 3 | 1 | 3 | Akeso/Membrane precedents; recovery extends beyond admission/retirement |
| 12 | Replace switching/admission machinery while applications run (added) | 3 | 1 | 3 | Independent handoff; correctness of the safety machinery |
| 13 | Live kernel data-layout diversification (added) | 1 | 2 | 2 | SALADS precedent; generic relayout, fixed ABIs and a residual threat model |

**Paper recommendation:** state-preserving replacement of a complete Linux
subsystem with a supported layout change, and live application specialization
with measured end-to-end benefit. Complete effect teardown is the third
capability only if the closure has substantive version-owned effects; otherwise
it is part of safe replacement. Static field authority is a foundation once
enforcement works. The [evidence plan](#recommended-paper-story-and-evidence)
separates these claims from narrower demonstrations.

## 1. Stateful subsystem upgrade across Linux versions

**Prior work and delta.** Ksplice automatically handled **56/64** significant
x86-32 Linux security patches in its study; its common automatic case excluded
semantic changes to persistent state ([EuroSys 2009, §6](https://ksplice.oracle.com/doc/ksplice.pdf)).
K42 supported manual state transfer and limited interface adaptation, including
lazy object conversion ([USENIX ATC 2007, §§4–6](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)).
LUCOS already applied selected patches to Xen-Linux functions and data: its
IRQ-descriptor change added a pointer and replaced thirteen accessor functions.
Old/new arrays coexisted under VMM write traps with developer-provided state transfer. Patch
generation was manual and safety assumed tested, bug-free replacements
([VEE 2006, §§4.2, 4.4, 5.1](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf)).
Function granularity, Linux data changes and coordinated accessor replacement
therefore have precedents.
Live Update replaced unmodified native Linux drivers through class-specific
shadows, configuration replay and reconnection to kernel resources. It required
dynamically loadable drivers with supported interfaces; evaluated versions had
to compile/run on Linux 2.4.18. This is already automatic driver replacement,
but its API-level reconstruction does not establish general live heap-layout
migration or static admission
([UW CS technical report CS-TR-2008-1634, 2008, §§4–5](https://research.cs.wisc.edu/techreports/2008/TR1634.pdf)).
Ginseng combined static updateability analysis with runtime constraints for
C function/type updates; generated type transformers supported lazy conversion
([PLDI 2006, §§3–4](https://www.cl.cam.ac.uk/~pes20/group_papers/ginseng.pdf)).
TOS inferred semantic object transformers from corresponding old/new Java heap
snapshots, including collection changes and residual memory-leak cleanup
([OOPSLA 2012, §§2–5](https://www.cs.umd.edu/~mwh/papers/tos.pdf)).
PASTA synthesized Java transformers by reusing existing code fragments and
testing candidates ([ICSE 2021, §§IV–V](https://zelinzhao.github.io/pasta/artifact/pasta-icse2021.pdf)).
Static update-point analysis and automatic semantic transformation therefore
also have precedents; neither alone establishes the eBPFOS combination below.
PROTEOS generated type-changing transfers and relocated base/interior pointers
using allocation/type metadata and dynamic points-to analysis. Integer-encoded
pointers and pointer-containing unions required annotations or callbacks
([ASPLOS 2013, §§5.2–5.4](https://download.vusec.net/papers/asplos-2013.pdf)).
Its evaluated event-loop model left no state objects on the stack at update
time; supported local-variable metadata instrumentation was disabled. This
simplifies migration compared with retained kernel waits and continuations
([ASPLOS 2013, §5.1](https://download.vusec.net/papers/asplos-2013.pdf)).
UpStare reconstructed active C application stacks and mapped local state and
continuations. Blocking I/O wrappers used nonblocking calls, an update-notification
pipe and heap buffers; its prototype lacked shared-memory/in-transit-data updates
and automatic semantic safety analysis
([USENIX ATC 2009, §§1, 3–4](https://www.usenix.org/event/usenix09/tech/full_papers/makris/makris.pdf)).
Active-frame migration and update-aware blocking therefore also have precedents;
they do not establish admitted Linux wait continuations or preservation of live
kernel queues and their observers.
DynAMOS already adapted live Linux pipefs capacity while preserving buffered
data through a manual handler. Shadow fields tracked traffic/adaptation;
the handler resized under the pipe semaphore. Its prototype lacked SMP support
([EuroSys 2007, §§4, 5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Bento safely replaced Rust filesystems inside Linux with filesystem-defined
state transfer ([FAST 2021, §3.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
Linux's Live Update Orchestrator (LUO) uses Kexec Handover (KHO) to preserve
selected resources across a whole-kernel kexec, with subsystem handlers saving
and reconstructing file state and versioned serialization formats
([Linux documentation, accessed 2026](https://docs.kernel.org/core-api/liveupdate.html)).
BullFrog activates a new logical database schema while migrating rows on demand,
with concurrency control for exactly-once conversion; incompatible front ends
must switch together
([SIGMOD 2021, §§2–3](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
Logical publication followed by lazy physical migration is therefore a precedent,
not a new mechanism; kernel aliases, execution contexts and code retirement
remain additional obligations.
The distinguishing combination is **automatically compiled unchanged Linux
implementations, stock admission of their complete closures, and coordinated
function/type replacement inside the continuing kernel, with preserved state
and retired effects**. Neither pipe adaptation nor code/data update alone is new.

**Needs.** Complete object/alias and accessor discovery, all relevant caller
contexts, whole-call epochs, restartable waits, coordinated direct-call and
callback rebinding, and a verified migration preserving abstract state. BTF
field correspondence cannot infer changed field meaning, lock/list invariants
or wait registrations. A test-derived transformer is a candidate, not an
abstract-state preservation proof. Specify the supported migration rules and
their semantic preconditions; successful synthesis cannot expand that claim.
A type/accessor census does not enumerate live instances.
Discovery must cover supported allocation/free paths, embedded objects and
roots in globals, per-CPU storage and parked continuations. Close publication
and construction paths consistently with the epoch so new objects cannot
escape migration. Drain or transform live local pointers before their old
storage is retired. Reference discovery must include holders that never
access the changed parent type directly: Linux's `pipe_poll` exports embedded
wait-queue addresses, and epoll stores `eppoll_entry.whead` for later removal
([Linux v6.12 source, 2024: pipe](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/pipe.c),
[eventpoll](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/eventpoll.c)).
Moving that storage requires repairing aliases and linked entries before release;
unchanged BTF for the wait-queue type does not preserve its address. Refuse
unresolved interior/encoded pointers. Account for pointer equality/identity
contracts as well as repaired dereference edges; graph preservation alone is
insufficient ([reference-migration argument](../idioms/component-switching.md#reference-graph-preservation-and-relocated-objects)).
Include **device-held references**: Linux distinguishes CPU virtual, physical
and DMA addresses, and requires DMA completion before streaming unmap
([Linux 6.12 DMA API guide, 2024](https://docs.kernel.org/6.12/core-api/dma-api-howto.html)).
Thus CPU quiescence and repaired CPU pointers do not establish device quiescence.
Discover live DMA mappings, descriptor addresses, queued requests and completion
callbacks. Preserve hardware-facing formats and backing storage, or use a
supported device stop/drain/reprogram protocol before moving or reclaiming them.
Ledger pairing alone cannot make unmap cancel an outstanding transfer.
Device-aware lifetimes have precedent: Nexus's RVM retained DMA storage until
driver exit and device reset; freeing it earlier required establishing no future
device access ([OSDI 2008, §4.4](https://www.usenix.org/legacy/event/osdi08/tech/full_papers/williams/williams_html/)).
The eBPFOS protocol must come from admitted compiled driver/runtime code and
KOperations. Unsupported hardware roots restrict the “any type” claim.
A reverse update must transform current
state, including work since publication; widening may have no inverse when
values exceed the old range. Unsupported changes must be refused. Lazy conversion
additionally needs aliases to agree on one logical type, exactly-once conversion
under contention and eventual old-state reclamation. Every access context must
support its migration work; a sleeping first-access converter cannot run in an
interrupt context. Specify post-publication conversion failure separately from
precommit rollback, preserving work already completed under the new version.
Define whole-call isolation over entry-to-return execution segments as in the
[wait protocol](../idioms/component-switching.md#waits-as-restart-points).
A source operation spanning a wait can execute an old segment and resume a new
segment through preserved typed continuation state. Claiming that the entire
syscall ran one implementation would be stronger. Generate valid continuation
mappings for each supported revision; field migration cannot infer a new control
position or justify replay. Unrepresentable waits must finish before retirement.

**Benefit.** Preserve descriptors, buffered data and progress during maintenance.
PASTA produced correct transformers for **15/25 non-trivial Java object updates**
(**16/26 field tasks**) with a **30-minute per-task limit**, judged using tests
and manual semantic inspection
([ICSE 2021, §VI, Table I](https://zelinzhao.github.io/pasta/artifact/pasta-icse2021.pdf)).
This measures synthesis coverage, not live-update downtime or Linux migration
success. Automatic transformation can reduce developer effort; eBPFOS must
report its own supported/refused changes rather than inherit that success rate.
LUCOS reported **less than 1% degradation versus Xen-Linux**, rather than native
Linux, in its benchmark suite. Its thirteen-function IRQ update's reported apply
time was **215,921 ns (about 0.216 ms)**, the median of five trials during OSDB
OLTP, on a 3 GHz Pentium IV with Linux 2.6.10/Xen 2.0.5
([VEE 2006, §5.2, Table 1](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf)).
This prepared-patch apply timing does not establish end-to-end compilation/load
cost or tail service outage.
DynAMOS's same-size, one-page pipe adaptation incurred **3.23% overhead**;
it reported **no performance benefit** from compiling Linux 2.4 pipefs with
different buffer sizes
([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
This is an adaptation-cost control, not evidence that migrating a live pipe
improves throughput.
Bento measured **about 15 ms** filesystem unavailability when adding provenance
tracking ([FAST 2021, §5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
KUP preserved **32 GB** of memcached state across Linux **3.17-rc7 → 4.1** with
**3 s** total downtime using whole-kernel checkpoint/restart
([USENIX ATC 2016](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)).
These show availability opportunities, not predicted eBPFOS downtime.
Live Update applied **90/91** tested driver-module updates on Linux 2.4.18,
rolling back the failed e1000 initialization. On its **3 GHz Pentium 4/1 GB**
host, e1000 and ide-disk unavailability was **about 5 s**, chiefly probing;
emu10k1 was **about 0.1 s**. Its six workloads averaged **99% of native
performance**, while network-send CPU cost rose **3 → 4 µs/packet**
([UW CS technical report CS-TR-2008-1634, 2008, §5](https://research.cs.wisc.edu/techreports/2008/TR1634.pdf)).
Preserving valid device state could avoid reprobe; neither that improvement nor
zero request disruption follows from code replacement alone.
PROTEOS's metadata instrumentation increased median `malloc` time to **2.30×**
baseline in its repeated allocator microbenchmark, while its SPEC/sdtools
macrobenchmarks showed no noticeable instrumentation degradation
([ASPLOS 2013, §6.2, Table 2](https://download.vusec.net/papers/asplos-2013.pdf)).
Measure live-object tracking on allocation/free paths separately from update
pause; absence of per-call switching counters does not remove this possible cost.
UpStare's PostgreSQL 7.4.16 experiment on a **2.4 GHz Xeon/GCC 4.1** measured
**5.2–8.0% latency overhead** for blocking-call instrumentation alone, versus
**87.7–95.1%** for full instrumentation, across disk/memory configurations and
1,000 connections each running one pgbench transaction. These are steady-state
costs, not update pauses or estimates for kernel continuations
([USENIX ATC 2009, §5.3, Table 4](https://www.usenix.org/event/usenix09/tech/full_papers/makris/makris.pdf)).
Selective replacement could reduce disruption to unrelated services; measure
their stalls rather than infer zero host downtime from replacement granularity.

**Demonstration.** Candidate revisions spanning Linux `0ddad21d3e99` split the
pipe wait queue and change splice/coredump accessors
([Linux commit, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
Inspect their actual BTF changes and relevant follow-up fixes; this migration
is not supported merely because field reorder/default pilots pass. Use generic
compiler/runtime rules, admit every accessor, and compare each revision with
its separate native oracle. Switch with partly filled pipes, an empty-pipe
reader and a capacity-exceeding writer asleep after publishing a prefix. Check
wakeups, aliases, returned progress, byte order and concurrent close. Refuse
publication when a known read-only accessor or persistent reference holder is
omitted. Keep an idle pipe untouched since construction, and race new construction
and last close against the epoch. Check that every retained instance, including
the cold pipe, receives the published representation and that freed objects are
excluded. Inspect restored local pointers and iterator progress in parked calls;
draining executing CPUs alone does not establish their safety.
Keep a reader on a separate empty pipe asleep until old code/storage retirement
completes, then wake it through the new admitted writer. Check that its retained
continuation returns the expected bytes once. Also abort an update while it is
parked and wake it through the old writer. Record source-operation progress and
segment versions separately; immediate wakeup before retirement misses this case.
Include an exported poll registration retained across a supported move
of its embedded wait queue, then trigger notification and unregister it. On the
minimal kernel, when epoll and its full closure are configured/admitted, retain
an epoll watch across the switch and race notification, watch deletion and
descriptor close.
Report this observer closure explicitly; an idle subscriber is not drained
merely because no old function is executing. Inject preparation and
partial-migration failure; preserve already published data. Test reverse update
after new work, including range refusal. Report pause distributions versus live
state volume and total upgrade cost, separating preparation, publication and
the completion of all migration/retirement work. Include a same-capacity
replacement with identical buffered data as a control for replacement overhead;
attribute any capacity-change gain separately to the new implementation/configuration.
On the minimal kernel, also run a workload whose admitted closure shares no changed
functions/types; report its tail
latency and progress during preparation, drain, migration and publication.
Shared runtime resources may still cause stalls. Two pipe workloads do not
provide this control when both use the changed type. A synthetic reorder
supports migration, not a cross-Linux-version claim.

A later minimal-kernel demonstration needs the complete admitted closure of
one configured DMA-capable driver. Switch its private state layout during
BusyBox I/O with requests outstanding, retaining hardware descriptor formats.
Race completion interrupts and close against the supported drain/handoff;
check request identity, data, ordering and exactly-once completion, including
requests accepted during preparation. Refuse moving an active DMA buffer
without a justified handoff, and confirm I/O continues under the old version.
Measure device downtime, delayed requests and mapping/storage reclamation.
The pipe milestone exercises CPU references and waits, not this device contract;
the upgrade feasibility score concerns that first milestone.

Use eager conversion for the first result. A later lazy-conversion experiment
should race two accessors to one object, retain untouched cold objects and aliases,
and inject conversion failure after publication. Report first-access tail latency,
pause, background completion time and peak/residual memory separately. Immediate
publication does not establish completed migration or reclaimed old storage.

Include a representation-compatible semantic change as a separate control:
Linux `f6dd975583bd` moved pipe-buffer mergeability from ops-pointer identity
to `PIPE_BUF_FLAG_CAN_MERGE` without changing the `pipe_buffer` layout
([Linux commit, 2020](https://github.com/torvalds/linux/commit/f6dd975583bd8ce088400648fd9819e4691c8958.patch)).
An unchanged layout hash cannot identify that migration requirement. Preserve
the abstract mergeability of live buffers and update every producer/consumer,
or refuse the transition if no justified semantic transfer is available.
This control needs splice's complete closure when file-backed buffers are used;
it is additional to the supported layout-change experiment.
Record which transfers are generated by generic rules and which changes are
refused. Exercise semantic preconditions on cold/error states absent from the
ordinary workload; stock admission of a converter does not prove its meaning.

A later generality test is Linux's VMA-index transition from an augmented
rbtree, VMA cache and linked list to Maple Tree
([Linux patch series, 2022](https://lists.openwall.net/linux-kernel/2022/07/20/258)).
The committed rbtree removal already had a maintained Maple Tree in its parent
([Linux commit `524e00b36e8c`, 2022](https://git.zx2c4.com/linux-rng/commit/mm?id=524e00b36e8c547f5582eef3fb645a8d9fc5e3df)).
Choose revisions before index introduction and after the complete transition;
switching across removal alone would miss construction of the new representation.
This requires a generic semantic migration rule rebuilding the address-range
index while preserving mappings, VMA identities/aliases, backing references and
protections. Field copying cannot establish index topology or gap-search
semantics. Include every index accessor, retained traversal state and reclamation
context; Maple's advanced API has explicit cursor/locking requirements
([Linux 6.12 Maple Tree documentation, 2024](https://www.kernel.org/doc/html/v6.12/core-api/maple_tree.html)).
Refuse the upgrade without that rule's preservation argument and stock admission
of the complete configured memory-management closure.

On the later minimal BusyBox kernel, a small userspace helper should retain
fragmented mappings through the switch, then exercise lookup/gap allocation,
`mmap`, `munmap`, `mprotect`, `fork`, actual page faults and retained contents.
Compare each revision with its native oracle, including errors; inspect mapping
enumeration only when that interface is configured and admitted. Inject failure
while building the new index and confirm old mappings remain usable. Measure
lookup/allocation latency, index memory, migration peak memory and service pause;
no VMA performance gain follows from the representation change alone. This is
an algorithm/representation upgrade beyond the first pipe milestone, not evidence
provided by successful field-reorder pilots.

## 2. Specialize kernel paths and data for one application

**Prior work and delta.** Synthesis generated object-specific kernel routines at
run time and proposed layer collapse by inline substitution
([Computing Systems 1(1), 1988, §§2–3](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf)).
Generated per-open-object paths and the layer-fusion proposal therefore have
precedents; the prototype's message-passing layer collapse was still being
designed ([Computing Systems 1988, §4.2](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf)).
Synthetix specialized OS paths using guarded invariants
([SOSP 1995](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf));
Tempo partially evaluated OS code ([ACM TOCS 19(2), 2001](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Linux TCP/IP already supported live application-constant specialization, with
manual invariant handling and some option changes rejected
([LCN 2004, §§II–IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
Click generated direct packet-transfer calls and substituted supplied combination
elements, reducing a forwarding path from **ten elements to three**
([ASPLOS 2002, §§6.1–6.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
XRP pushed user-defined eBPF storage functions into NVMe completion handling,
resubmitting reads with filesystem metadata for fixed-layout data within one file
([OSDI 2022, §§3–4](https://www.usenix.org/system/files/osdi22-zhong_1.pdf)).
Userspace Bypass transparently translated application instructions between
syscalls into kernel-executed blocks using binary translation and SFI, without
changing application binaries
([OSDI 2023, §§3–4](https://www.usenix.org/system/files/osdi23-zhou-zhe.pdf)).
Application pushdown and eliminating syscall transitions therefore also have
precedents; these mechanisms do not replace complete Linux implementation closures.
PacketMill's LTO pass reordered FastClick metadata in its Copying model and
repaired dependent accesses. It sorted fields by estimated access counts;
unused-field removal was proposed, not implemented in that pass. It did not
verify the transformation
([ASPLOS 2021, §3.2.2](https://packetmill.github.io/docs/packetmill-asplos21.pdf)).
Morpheus automatically specialized native-hosted eBPF network IR, verified
replacements and invalidated guards before map writes
([ASPLOS 2022, §§4–6](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Xkernel tunes constants in unchanged native Linux using eBPF policies and
synthesized machine-state updates. Its safe spans track transitive
constant-dependent work before transition; the analysis principally tracks data
dependencies, leaving control-flow analysis for extensions
([OSDI 2026, §§3–4](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf)).
Lupine combined Linux configuration specialization with the Kernel Mode Linux
patch to reduce syscall overhead
([EuroSys 2020, §§3–4](https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf)).
Unikraft composes selected micro-libraries and APIs into application images
([EuroSys 2021, §§3–5](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf)).
Application-specific OS images and removing unused paths are therefore existing
capabilities; distinguish live stateful replacement inside the shared kernel.
The stronger delta is **live admitted Linux code/data specialization with all
layout users coordinated and effects retired**. Constants, fusion and adaptive
selection separately have precedents. Against Xkernel, demonstrate complete
implementation replacement and migration of persistent objects, rather than
updates to constant-dependent machine state.

**Needs.** Generic LLVM partial evaluation, feature elimination, fusion and
relayout transformations; justified invariants and invalidation; semantic
validation; fixed authority and complete admission. Guards may preserve variant
semantics but cannot replace static safety admission. Respect mutable options,
shared descriptors and external aliases. One published type version means a shared
relayout includes every application using that type. Variant-private layouts
need distinct type identities and a design extension. Preserve source-function
write provenance through fusion if retaining finer authority than the combined
unit. A valid Linux operation must invalidate specialization rather than become
unsupported just because its value was absent from training.
Removing a persistent field requires that no permitted future operation needs
its discarded state, or a justified reconstruction before changing invariants.
Code invalidation cannot recover a discarded value. Preserve fixed user/device
and persistent-storage representations; cover bulk, byte-offset and assembly
accesses as well as typed GEPs. A smaller structure with repaired GEPs alone
does not establish faithful lowering.
Mapped kernel/user state is an external layout contract, even when its backing
type also has internal BTF. Linux io_uring returns ring-field offsets at setup
and maps ring/SQE pages into userspace
([Linux v6.12 source, 2024: setup](https://raw.githubusercontent.com/torvalds/linux/v6.12/io_uring/io_uring.c),
[mapping](https://raw.githubusercontent.com/torvalds/linux/v6.12/io_uring/memmap.c)).
Consequently, recompiling every kernel accessor does not update an existing
client's saved offsets or mapping. Preserve that client's negotiated layout,
backing and publication protocol while specializing internal state; a kernel-only
epoch cannot justify migrating a mapped producer/consumer in place.
Linux's ring protocol specifies paired memory ordering and stable reads of
user-modifiable SQEs ([Linux v6.12 source, 2024, opening comment and `io_get_sqe`](https://raw.githubusercontent.com/torvalds/linux/v6.12/io_uring/io_uring.c)).
Specialization must preserve those reads and validation; observed workload
constants do not make shared input immutable. Mapped queues and transition
avoidance are existing interface capabilities, not effects of internal fusion.
Internal call fusion does not by itself remove source-required user copies or
syscall crossings. Moving application computation into the kernel needs a
separate interface and safety contract; ordinary replacement supplies neither.
Preserve fault/partial-progress behavior, lock and memory ordering, wakeups and
execution-context restrictions when eliminating internal work.

**Benefit.** Reduce executed work or object footprint while preserving application
behavior. Synthesis's one-byte memory-device read took **about 15 µs** on its
68020 prototype; compared HP-UX/Masscomp RTU calls took hundreds of microseconds
on similar hardware. Table 2 separates prototype measurements from
hand-counted cycle corrections for comparative hardware. This measures a
designed-for-synthesis OS, not live Linux replacement
([Computing Systems 1988, §§4, 6](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf)).
The LCN prototype reported **about 13% higher UDP throughput** for
“1Kb” packets and **up to 20× smaller specialized code** on non-preemptible
Linux 2.4.20/700 MHz Pentium III; UDP preparation took **285 ms warm / 685 ms
cold** ([LCN 2004, §IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
PacketMill's router gained **up to 6.8% throughput** from LTO plus metadata
reordering, with reordering contributing **one third** of the improvement on
its single-core 3 GHz Xeon Gold 6140/FastClick-DPDK campus-trace test
([ASPLOS 2021, §4.1](https://packetmill.github.io/docs/packetmill-asplos21.pdf)).
Neither result measures migration of live objects or predicts eBPFOS gains.
XRP reported **47–94% higher throughput / 20–34% lower p99 latency** than
`read()` for multithreaded random 512 B BPF-KV lookups with three on-disk
index levels, on Linux 5.12/Optane 5800X with Direct I/O and KPTI
([OSDI 2022, §§1, 6.1](https://www.usenix.org/system/files/osdi22-zhong_1.pdf)).
Userspace Bypass improved Redis 6.2.6 GET throughput **4.4–10.8%** for
**1 B–4 KiB** values in a KPTI-enabled VM, but **reduced it 3.7% at 16 KiB**;
with KPTI off, its VM range was **−2.0% to +4.6%**
([OSDI 2023, §6.2](https://www.usenix.org/system/files/osdi23-zhou-zhe.pdf)).
These pushdown/transition-saving results are neither internal-fusion benefits
nor a prediction for eBPFOS; match mitigation and execution settings.
A strong native configuration baseline also matters: Wayfinder reported Nginx **1.24×** and Redis
**1.14×** over a common minimal configuration after **3.5–5.2 h** of runtime
parameter search ([EuroSys 2026, §4.1](https://arxiv.org/pdf/2603.23425)).
Xkernel's RocksDB multiread-random workload on a **32 GB** dataset, using
io_uring-backed MultiGet and Direct I/O on NVMe, gained **1.2× throughput** by
changing `BLK_MAX_REQUEST_COUNT` **32 → 1**
([OSDI 2026, §2.1](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf)).
This is a constant-tuning benefit, not evidence for code elimination or relayout.
Lupine's nginx connection throughput was **1.33× MicroVM** with its application
configuration/KML, versus **1.29×** for both the general configuration and
application configuration without KML
([EuroSys 2020, §4.6, Table 4](https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf)).
Unikraft's ported nginx/Redis tests reported **1.7–2.7×** throughput over Linux
VMs; its native-Linux gap narrowed to **0–50% without KPTI**, with
syscall/allocator differences
([EuroSys 2021, §5.3](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf)).
These whole-system comparisons do not isolate partial evaluation or live relayout.

**Demonstration.** In the complete pipe closure, specialize a justified 4 KiB
request path; mix other sizes, capacity changes, competing writers and valid
option changes. Linux's 4,096-byte `PIPE_BUF` atomicity rule must remain intact
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man7/pipe.7.html)).
Use separate constant-only, feature-removal, fused and relayout variants. Hold
syscall interface/work fixed for fusion; compare equal LTO/inlining settings,
and report executed call edges and copied bytes per operation. Savings from
fewer application syscalls/copies would require a separate comparison and claim.
Exercise supported copy faults, interrupted waits, partial progress and competing
accesses; compare return values, committed bytes and wakeups with the native oracle.
Report original/inlined source functions separately from actual admitted JIT
functions, retaining every compiled owner in the replacement/drain closure.
For relayout compare fixed generic, fixed optimized and live-switched execution
with every accessor updated, reporting object bytes, cache lines and coherence
cost on one/separate vCPUs. Run a second application using the same shared type
with a different access pattern; report its cost under the new global layout.
For field removal, exercise a valid cold operation and invariant change that
would need the old value; reconstruct justified state or refuse that reduction.
Report byte size, allocated footprint and cache-line traffic separately: field
reordering need not shrink an allocation. Compare generic eBPFOS and separately
run native Linux with matched minimal Kconfig, mitigations and privilege, plus native
configuration tuning, the same constants and pooled-profile PGO. A constant-only
gain cannot establish the stronger specialization claim. Record configuration
and execution settings alongside speedups. Charge compile/admit/switch cost over
application lifetime. Revalidate invariants after
changes during preparation; continue the admitted generic version when a
candidate becomes invalid. Sweep stable and rapidly changing phases. Preparation
T and per-operation saving d imply T/d break-even only for fixed cost and d > 0;
invalidation/recompilation costs must also be recovered. Actual BusyBox pipelines
require the minimal kernel.

As a later interface-preservation test on that kernel, configure/admit io_uring's
complete closure and run a small userspace ring client beside BusyBox. Keep an
existing ring mapped while publishing a supported internal-layout variant;
submit through the saved offsets, delay completion consumption and wrap the
queues. Check unchanged request/result identities and source-defined ordering,
without closing/recreating the ring. Refuse a candidate that changes exposed
offsets for the retained ring; ordinary submissions must continue. Exercise
concurrent changes to user-controlled entries against the source validation
behavior. Report mapped bytes separately from internal bytes/cache traffic and
charge any added representation-conversion cost. This needs an additional
client and full asynchronous closure; a BusyBox pipe switch does not establish it.

## 3. Temporary kernel capabilities with complete teardown (added)

**Prior work and delta.** VINO recorded paired accessor/undo calls under
two-phase locking; an outermost commit released locks and freed the undo stack
([OSDI 1996, §3.1](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm)).
Transaction rollback therefore predates the proposed ledger. Persistent
version-lifetime ownership/rebinding after a successful call remains a separate
obligation. Nooks tracked resources for cleanup/recovery
([SOSP 2003](https://nooks.cs.washington.edu/nooks-sosp.pdf)); SafeDrive recorded
compensation actions through manually adapted API wrappers
([OSDI 2006, §§4–5](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Linux devres associates resources with devices/release functions and provides
acquisition-group rollback ([kernel documentation, accessed 2026](https://docs.kernel.org/driver-api/driver-model/devres.html)).
BPF links already own supported attachments; update and final cleanup depend
on the link/subsystem implementation
([Linux v6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c)).
Linux already specifies closing callback producers and using `rcu_barrier()`
before unloading code referenced by queued RCU callbacks. Deferred-callback
teardown itself is therefore a precedent
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/RCU/rcubarrier.html)).
Cordis formalizes revertible effects and reactive dependencies; inverse correctness
and commutativity remain author obligations, and external emissions lie outside
recovery ([arXiv preprint, 2026, §§5–6; no conference venue asserted](https://arxiv.org/pdf/2608.25512)).
The delta is **automatic discovery and version-lifetime handling of persistent
Linux effects across admitted replacement**, rather than undo logging or
managed resources themselves.

**Needs.** Complete registration/reference discovery, version ownership,
dependency-aware cancellation, drain and rebinding. Distinguish an application's
resource lifetime from the version implementing its operations. Existing managed
resources must not gain duplicate releases. Close producers before draining
callbacks, including cyclic timer/work producers. Linux already supplies
`timer_shutdown_sync()` for draining and preventing rearming
([kernel documentation, accessed 2026](https://docs.kernel.org/driver-api/basics.html)).
Replacement must hand off owed work; final-removal suppression cannot silently
lose it. Effects lacking a valid inverse need a specified handoff or must block
removal. An empty ledger does not prove absence of external rearming or raw
code references, and cannot undo transmitted packets or committed filesystem I/O.
Include one-shot deferred effects, not just register/unregister pairs.
`synchronize_rcu()` does not guarantee completion of queued callbacks;
`rcu_barrier()` drains callbacks but need not wait a grace period when none are
queued. SRCU needs its matching barrier and instance, and timer producers must
stop before the callback barrier
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/RCU/rcubarrier.html)).
Thus execution quiescence, reader quiescence and deferred-effect completion are
distinct retirement obligations. Discover payload references to unlinked objects
awaiting reclamation as well as live published objects. Drain old callbacks
before payload relayout, or establish compatible rebinding of both code and
payload; dropping a queued destructor leaks its resource rather than reversing
its effect. If a callback queues further work, include that dependency in the
drain protocol. The runtime and draining closures must themselves be admitted.

**Benefit.** Install and remove short-lived features without stale registrations
or reboot. VINO's four small grafts took **36–50 µs** for full transaction
abort on a 120 MHz Pentium; resource-hoarding timeout added **10–20 ms** before
abort. These are invocation-recovery costs, not version retirement
([OSDI 1996, §§4–4.5, Table 7](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm)).
Devres reports **16 bytes bookkeeping on 32-bit / 24 bytes on 64-bit**
with debugging disabled ([kernel documentation, accessed 2026, §5](https://docs.kernel.org/driver-api/driver-model/devres.html)).
This is a resource-record cost, not an eBPFOS ledger estimate. Rex's spinlock
acquire/release means were **183.1 ns versus eBPF's 130.4 ns**, including resource
cleanup tracking on an EPYC 7551P/Linux 6.11
([USENIX ATC 2025, §§7.2–7.3](https://www.usenix.org/system/files/atc25-jia.pdf)).
Resource-use costs need measurement even when empty entry cost is small.
Report deferred-drain latency and retained memory separately from publication
pause. A system-wide callback barrier can wait for unrelated queued callbacks;
measure this cost rather than infer local update latency from component size
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/RCU/rcubarrier.html)).

**Demonstration.** Pipes' `pipe_fasync` updates reader/writer notification lists;
these preserve application subscriptions, rather than establishing independent
version-owned callback registrations
([Linux v6.12 source, 2024: pipe](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c),
[fcntl](https://github.com/torvalds/linux/blob/v6.12/fs/fcntl.c)).
After full admission, race notifications, disable/close, blocked waits and
application exit against replacement and abort. Preserve subscriptions and
pending work; check reference/allocation balance against native Linux. Exercise
timer/work cycles only where genuinely present in the admitted closure; require
no retired callback after release. Repeat successful/failed removal and compare
source cleanup with generated cleanup. For genuine version-owned registrations,
finish the creating call before replacement; verify that ownership remains
recorded, owed callbacks reach the replacement and final removal drains them.
Undoing only a failed preparation call does not establish this lifetime.
On the minimal kernel with the complete dcache/reclamation closure admitted,
use BusyBox file creation/removal to exercise pending `__d_free` and
`__d_free_external` callbacks, including long names
([Linux v6.12 source, 2024, `dentry_free`](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/dcache.c)).
Confirm the callbacks are actually queued before switching their implementation;
application exit alone is not that evidence. Retire old code only after the
supported drain/handoff, checking exactly-once frees and retained payload/cache
lifetimes. Abort preparation with callbacks pending and verify source cleanup
continues. Compare empty and loaded queues, including unrelated callback traffic.
This is a later asynchronous-lifetime test; do not add synthetic registrations
to the pipe closure to manufacture a ledger headline.
Separate native BPF-link lifetime
controls must include retained references/pins. Use this as a paper headline
only when genuine version-owned effects demonstrate complete automatic handling.

## 4. Static least write privilege per function

**Prior work and delta.** Proof-carrying packet filters restricted writes before
execution without runtime checking ([OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking)).
Linux 6.12 already statically checks TCP congestion-control BPF writes against
an interface-defined field whitelist, not each original function's source writes
([Linux source, 2024](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/bpf_tcp_ca.c)).
WIT inferred writable objects per instruction in unchanged C/C++, inserting
checks for unsafe writes; its implemented analysis was field-insensitive
([IEEE S&P 2008, §§3, 6](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
LXFI enforced in-object write/call capabilities and object-associated principals
using annotations/runtime checks; transfer revoked permissions including delegated
copies. Its API contracts also constrained object arguments and callback targets;
memory safety and legitimate call targets alone did not establish API integrity
([SOSP 2011, §§2.2–5](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
Mondrix isolated Linux 2.4.19 modules with word-granular MMP hardware permissions
checked on memory accesses. Modified Linux explicitly
managed sharing; protection followed domain permissions, rather than statically
derived original-function write sets
([SOSP 2005, §§2–4](https://groups.csail.mit.edu/cag/pub/scale/papers/mmp-sosp2005.pdf)).
CHERI provided byte-granular hardware bounds and permissions, monotonic authority
reduction and controlled capability delegation; its prototype focused on
application compartments, not automatically verifying Linux functions
([IEEE S&P 2015, §§II–IV-A](https://www.ieee-security.org/TC/SP2015/papers-archived/6949a020.pdf)).
KSplit derived Linux shared-field interfaces, with manual treatment of ambiguous
pointers ([OSDI 2022, §§7.1–7.2](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf)).
BULKHEAD isolates native Linux modules using PKS, a runtime monitor and switch
gates; memory protection/ownership transfer operates at page granularity,
generally 4 KiB, with policy-defined interface checks
([NDSS 2025, §§V–VI](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
HAKC combines ARM pointer authentication and memory tagging with annotated
compartment/clique policies and compiler-inserted runtime checks. Tagged regions
are at least **16 bytes**, finer than pages but not arbitrary field boundaries
([NDSS 2022, §§II-A, III–V](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf)).
The delta is **automatically derived, fixed original-source-function field
contracts enforced by stock static admission** across implementation closures.
Static restriction, inferred permissions and field granularity individually exist.
Finer bounds alone do not distinguish the proposal from capability hardware.
Word-granular shared-address-space Linux isolation also predates it.

**Needs.** A stock-verifier-recognizable permission representation for aliased
live objects, valid bounds/lifetimes and delegated exports. IR write sets and
BTF member names alone enforce nothing; [kernel-writes.md](../idioms/kernel-writes.md)
records the unresolved general representation. A replacement cannot authorize
itself by declaring a larger set. Inlining must preserve write provenance for
finer original-function claims; unioning permissions supports only the combined
safety unit. A direct-store policy does not bound all writes requested through
exports. Typed calls alone do not establish which same-type object a caller may
pass, tenant isolation, permitted-value correctness or delegated-effect bounds;
stronger claims need those interface contracts separately enforced.
Report direct field-write confinement separately from authority to request
mutations through callees; the former does not establish least privilege over
all of a function's effects.
Establish contract granularity for packed fields, overlapping union members and
read-modify-write stores; a BTF name cannot restrict a store spanning other fields.

**Benefit.** Reduce unauthorized writes without dynamic permission checks.
“Near-zero” means incremental authority-enforcement cost, not total eBPFOS
cost. PCC reported **1–3 ms proof validation and no runtime checking** for
hand-written DEC Alpha filters ([OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking)).
WIT's nine SPEC CPU2000 programs incurred **10% mean / 25% maximum** overhead
on Windows/Phoenix, three-run means ([IEEE S&P 2008, §7.1](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
LXFI tested Linux 2.6.36/single-core x86-64 on a **3.2 GHz i3-550**, e1000/Gigabit
network. Ten-second netperf **16 KiB TCP STREAM TX** changed **836 → 828 Mbit/s**,
but CPU use rose **13% → 48%**; **64 B UDP STREAM TX** lost **35% throughput**,
with CPU use **54% → 100%**. Single-switch UDP request/response fell
**20 K → 10 K transactions/s**
([SOSP 2011, §§7, 8.3–8.4, Figure 12](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
These include capability/API enforcement and cannot predict static field-check
cost. Measure CPU use alongside throughput.
Mondrix's four workloads incurred **3.3–14.8% modeled cycle overhead** and
**1.1–10.2% less free kernel memory** on modified SimICS/Bochs, with modeled
MMP hardware and 256 MB memory. The thttpd comparison normalized web-server
work because simulator timing differed. These are simulation results, not
commodity-hardware measurements or static field-enforcement costs
([SOSP 2005, §5.2, Tables 5, 7](https://groups.csail.mit.edu/cag/pub/scale/papers/mmp-sosp2005.pdf)).
BULKHEAD reported **2.44% average** Phoronix overhead with **160** modules
compartmentalized on Linux 6.1/Core i7-12700H; those benchmarks traversed
**18.46 compartments on average**, not all 160
([NDSS 2025, §VII-B, Table V](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
Low-cost compartment isolation is already demonstrated. These different scopes
provide no eBPFOS cost prediction or per-function field-enforcement result.
HAKC's single-compartment IPv6 experiment reported a worst-case **20% reduction
in requests/sec and transfer rate**. Its Raspberry Pi 4/Linux 5.10.24 performance
tests used instruction analogs; functionality used emulation, so these are not
measurements with real PAC/MTE enforcement
([NDSS 2022, §VI-A–B, Figure 7](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf)).

**Demonstration.** Keep an original pipe function's contract fixed; change a store
to a neighboring valid field in the same object/component and through an alias.
Require actual stock rejection; out-of-bounds rejection or compiler refusal is
insufficient. Keep the unauthorized field within the same physical page and
allocation, so the test distinguishes function/field rights from page ownership.
Where the source layout permits, also select fields within one aligned 16-byte
region to distinguish field authority from memory-tag ownership without padding
or separate allocations.
On the minimal BusyBox kernel, if claiming finer than word-granular protection,
also select separately authorized sub-word fields sharing one word in an original
admitted type. Verify that permitted updates preserve neighboring fields, and
that stock admission rejects writes to them. Report the actual IR/BTF contract
granularity; whole-word authority does not establish separate sub-word rights.
Admit valid delegated writes that the caller cannot perform directly;
repeat with/without inlining and after regrouping/replacement. If object-specific
rights are claimed, pass another retained pipe of the correct type to a mutating
export and test retained aliases. Record whether the interface rejects the call;
direct-store rejection does not establish this property.
For stronger delegated-effect claims, test unauthorized but bounded bulk copies
and same-signature callbacks the supplier cannot invoke directly. Require stock
static rejection of violating calls/registrations and admission of legitimate
delegation; an authorized callee's stores do not establish the caller's interface
rights ([LXFI, SOSP 2011, §§2.2, 4.1](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
A permitted-destination mutation producing a wrong byte stream is a functional
failure, not authority failure. Use separate native TCP-BPF whitelist controls.
Include recycled-buffer state in semantic testing: Dirty Pipe arose when missing
flag initialization combined with the new mergeability flag, allowing writes
through pipe buffers into file-backed pages
([Kellermann's disclosure, 2022](https://dirtypipe.cm4all.com/)).
In-bounds writes to authorized fields alone do not prove the backing page's
ownership or valid flag state; do not infer prevention from a field-write set.
Measure allowed function/field pairs versus component unions, unresolved aliases,
added JIT instructions/cycles, admission time and memory with matched code.
Attribute permission-representation costs separately from ordinary BPF lowering,
spills, calls and epoch machinery. If attribution is unavailable, report total
cost and leave “near-zero” unestablished. Absence of runtime permission checks
alone does not establish unchanged code quality or workload performance.

## 5. Per-application debloating: load only needed functions

**Prior work and delta.** Piece-wise compilation/loading already extracted
function dependencies and removed unused library code
([USENIX Security 2018, §§3, 5](https://www.usenix.org/system/files/conference/usenixsecurity18/sec18-quach.pdf)).
Automated kernel tailoring derived smaller Kconfig selections from workload
traces and feature dependencies, then rebuilt Linux
([NDSS 2013, §III](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
KRAZOR restricted individual kernel functions per process security context using
learned sets and Kprobes. Frequently called functions remained unrestricted;
violations were logged or triggered an oops, potentially crashing the kernel
([DIMVA 2014, §4](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-dimva14.pdf)).
Function-level application restriction is therefore already a runtime capability;
it does not establish safe handling of legitimate untrained requests, static
safety of retained implementations or reclamation of their text.
BlankIt predicted library function sets per call and unloaded them on return
([PLDI 2020, author abstract](https://compilerlab.cc.gatech.edu/publications/)).
K-Polarizer loaded needed shared-library functions into page-cache contents while
sharing code between processes ([ICSE 2026, conference abstract](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/110/One-Size-Does-Fit-All-Kernel-Assisted-Fine-Grained-Debloating-and-Layout-Randomizati)).
MultiK already reduced kernel text at function/basic-block granularity
([arXiv preprint, 2019](https://arxiv.org/pdf/1903.06889)). SHARD specialized
kernel views per application and syscall, switching to a resident CFI-hardened
view when execution reached statically possible paths absent from profiling
([USENIX Security 2021, §§4, 7](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
KASR profiled native kernel code and changed executable-page permissions by
execution phase through a trusted hypervisor. Incomplete profiles can cause EPT
faults; the paper discusses stopping the guest or logging the violation
([RAID 2018, §§4, 7](https://arxiv.org/pdf/1802.07062)).
Hacksaw used device inventory and dependency analysis to delete unused module
files and patch built-in functions with returns/NOPs; it conservatively retained
address-taken functions
([CCS 2023, §§1, 5.4](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
Temporal specialization already restricted syscall availability after server
initialization using static application analysis and Seccomp BPF
([USENIX Security 2020, §§1–2](https://www.usenix.org/system/files/sec20-ghavamnia.pdf)).
The delta is **runtime loading/retirement of complete statically admitted Linux
implementation closures with state/effect lifetimes**. Demand loading, kernel
subsetting and sharing are not new; a training trace is not complete reachability.

**Needs.** Conservative closure over indirect calls, interrupts, cleanup, cold
errors and shared services, under explicit supported applets, options, inputs,
devices and future operations. Admission proves the retained kernel programs'
safety, not that an application's trace exhausts its possible requests. Every
published entry retains all reachable admitted callees. Prepare a new
entry/variant's entire closure before publication; evicting
arbitrary callees from an admitted program needs an additional mechanism.
Interrupt paths cannot rely on a sleeping loader. Drain/rebind callers and all
asynchronous references before freeing text. Distinguish global physical removal
from application-specific reachability restrictions: globally callable text for
another tenant defeats a claimed private attack-surface reduction.

**Benefit.** Less resident text or exposed code, measured separately. BlankIt
reported **97.2% average exposed-library-code reduction**, **97.9% fewer ROP
gadgets** and **18% runtime overhead** across SPEC CPU2006
([PLDI 2020, author abstract](https://compilerlab.cc.gatech.edu/publications/)).
K-Polarizer's abstract reports **76.1% gadget reduction on musl-libc**
([ICSE 2026, conference abstract](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/110/One-Size-Does-Fit-All-Kernel-Assisted-Fine-Grained-Debloating-and-Layout-Randomizati)).
Kernel tailoring reduced the `vmlinux` file size **56% for LAMP / 52% for NFS**
on Ubuntu 12.04/Linux 3.2.0-26, with similar HTTPERF/BONNIE++ performance.
These file-size reductions are neither resident-page savings nor speedups
([NDSS 2013, §IV, Table I, Figures 7–8](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
KRAZOR's four server-process cases on RHEL 6.1/Linux 2.6.32-131 produced roughly
**30–80% attack-surface reduction**, depending on grouping and metric. On its
Xeon E5440 host, five-run-average LMBENCH overhead included **0.8% open/close**,
**14% fork/exec** and **75% empty-file creation**. Its mysqlslap test measured
**0.4% overhead with pre-learning / 103% without it**
([DIMVA 2014, §§5.1–5.4, Tables 3, 5–6](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-dimva14.pdf)).
Restriction cost can be workload-sensitive; none of these measurements predicts
eBPFOS loading, admission or retirement cost.
SHARD's **181× average exposed-code reduction** excludes potentially reachable
CFI-hardened code; single-thread Linux 4.14 tests measured **6.83% average Redis
cost and 22.21% average NGINX latency increase**
([USENIX Security 2021, §§9–10](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
Its code views and CFI tables required **78.4–82.0 MB**, including **8 MB** of
unrestricted text; this is their footprint, not total kernel RAM or reclaimed
storage ([USENIX Security 2021, §10.2, Table 8](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
KASR reported **61–66% fewer executable kernel pages** across SPECint, httperf,
bonnie++, LAMP and NFS on Xen 4.8.2/Linux 4.4.0-87. Average overhead was
**0.23% / 0.90% / 0.49%** for the first three benchmarks, respectively;
SPECint's maximum was **1.47%**, and httperf's range reached **1.94%**
([RAID 2018, §§6.1, 6.3, Table 1](https://arxiv.org/pdf/1802.07062)).
This is execution restriction over trained workloads, not physical text reclamation
or static safety of retained code.
Hacksaw reported **45% fewer module files and 30% fewer built-in functions on
average** across twelve distribution images and seven VM device inventories;
function-body patching does not establish freed resident text pages
([CCS 2023, §§1, 5.4, 6.1–6.2](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
Temporal specialization disabled **51% more security-critical syscalls** than its
library-specialization baselines across six servers; this is a relative syscall
restriction result, not kernel-code-size reduction
([USENIX Security 2020, §1](https://www.usenix.org/system/files/sec20-ghavamnia.pdf)).
These exposure/gadget counts establish neither freed pages nor eBPFOS savings.

**Demonstration.** On the minimal BusyBox kernel, load the conservative union for
selected applets plus boot/system services, then add an entry absent from training.
BusyBox provides several applets in one executable
([project manual, accessed 2026](https://busybox.net/BusyBox.html)); changing an
applet or its supported options must not silently invalidate that union.
Delay/fail preparation: existing pipelines continue, and the unpublished entry
cannot run. Publish only after full admission/linking. Remove one application's
variant while another retains shared callees. Exercise cold errors/interrupts.
Trigger an untrained allocation failure within an already published pipe entry;
its reachable original error/cleanup callees must already be admitted and retained.
That case must work without on-demand callee loading or stopping the kernel.
Report exercised versus retained functions, reachable versus resident text,
bytecode/JIT/BTF/ledger memory, physical pages freed and peak old/new overlap.
Include every statically retained cold/error path in the size denominator;
report exposed, retained hardened and resident code separately.
Removing execute permission or an entry does not demonstrate reclaimed storage.
Compare a matched native kernel trimmed for the same devices and supported
workload, and fixed full/admitted closures; include load time and page
fragmentation. The first subsystem milestone can
exercise closure publication/retirement but cannot establish whole-kernel savings.

## 6. Different subsystem versions per container or tenant

**Prior work and delta.** K42 supported concurrent `ProcessReplicated` and
`ProcessShared` implementations and hot-swapped individual objects through
translation-table references. Factories redirected new instance creation
([USENIX ATC 2005, §§3.1–3.3](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)).
Per-resource implementation selection and replacement therefore predate eBPFOS.
FACE-CHANGE already switched profiled views of existing
kernel code per application through a hypervisor
([DSN 2014, §§II–III](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
MultiK shared unmodified original kernel data and mapped customized text at the
original virtual addresses to preserve shared function pointers
([arXiv preprint, 2019, §3.2](https://arxiv.org/pdf/1903.06889)).
vKernel used private container code/data in Rust modules, rebinding replacements
without restarting containers ([IEEE Transactions on Computers 73(7), 2024, §§III–IV](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF provides tenant-specific native-hosted eBPF dispatch/state views, compiler
auditing and safety annotations. Its resource-based event attribution propagates
namespace sets through block-request splits/merges; it does not select complete
Linux implementation closures
([OSDI 2026, §§4–5](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
The delta is **independently admitted unchanged-Linux implementation closures
with fixed function/type contracts and state/effect retirement**. Private code/data
and tenant-specific extensions already exist. Incompatible layouts of the same
type per tenant are outside the present one-logical-version-per-epoch design.

**Needs.** Bind versions to retained objects/resources and their callbacks/direct
callees, not only the executing task. Shared layouts need shared field meanings
across versions; equal BTF does not prove that. Coordinate every caller of a
replaced shared callee. Preserve source ops-table identity and aggregate accounting:
Linux pipe lookup tests `file->f_op == &pipefifo_fops`
([Linux v6.12 source, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/pipe.c)).
A transferred object does not acquire the recipient's version automatically.
Transferred references can also reside outside every process descriptor table:
Linux's SCM code acquires file references, attaches the list to a UNIX-socket
message and releases it on receive/destruction; `MSG_PEEK` duplicates references
without consuming the queued list
([Linux v6.12 source, 2024: SCM](https://raw.githubusercontent.com/torvalds/linux/v6.12/net/core/scm.c),
[UNIX sockets](https://raw.githubusercontent.com/torvalds/linux/v6.12/net/unix/af_unix.c)).
Thus creator exit and a census of installed descriptors cannot establish the
end of an object's lifetime. Retain queued roots and their destruction paths;
version teardown must not cancel a still-valid application-owned transfer.
Linux pipe-to-pipe `splice` and `tee` copy buffer records including `ops`;
partial splice/tee obtain additional buffer references
([Linux v6.12 source, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/splice.c)).
Release invokes the retained buffer's `ops->release`
([Linux v6.12 header, 2024](https://github.com/torvalds/linux/blob/v6.12/include/linux/pipe_fs_i.h)).
Consequently, source-pipe closure alone cannot justify callback retirement.
Operations spanning differently bound objects need a compatible common closure
that preserves whole-call consistency. If unavailable, refuse the unsupported
update; rejecting previously valid transfers changes source semantics.
Retirement follows remaining references or compatible callback rebinding.
Confidentiality, resource isolation and object-specific authority require
separate evidence.

**Benefit.** Canary a compatible update while another cohort retains the old
implementation. K42's initial experiment took **20 ms to update 100 live dummy
objects** on four 1.2 GHz POWER4+ processors; this is total update time for
synthetic objects
([USENIX ATC 2005, §5.1](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)).
FACE-CHANGE reported **5–7% whole-system UnixBench overhead**;
the degradation occurred in its pipe context-switch subtest, with extra traps
per context switch ([DSN 2014, §IV-B.1](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
MultiK required **about 8 MB additional memory per customized kernel** in its
prototype ([arXiv preprint, 2019, §§3.2, 6.4.1](https://arxiv.org/pdf/1903.06889)).
These are baselines for routing cost and memory, not eBPFOS predictions.
vKernel reported **about 2.5 s** offline instance construction
for its default security profile; startup excludes that preparation
([IEEE Transactions on Computers 2024, §V-A](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF reported **up to 3.9× lower lmbench latency / 29% higher PostgreSQL
throughput** when bypassing another tenant's sysdig monitoring; these measure
interference reduction, not Linux implementation optimization
([OSDI 2026, §§6.1, 6.4](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
Neither supplies eBPFOS version-routing or density estimates.

**Demonstration.** The first milestone constructs two pipe-object cohorts through
admitted exports; bind compatible variants and update one under load. Create
objects before and after publication, checking that each cohort's
creation route selects the intended revision while retained objects keep their
defined binding. Include one pipe shared across cohorts, creator close,
waits/callbacks in another context,
capacity/splice lookup and buffer accounting. Check which implementation handles
each retained object's operations after cross-cohort calls and creator exit.
With complete admitted transfer closures, exercise whole/partial `splice` and
`tee` between differently bound pipes. Close the source pipe and creator before
draining the destination, racing version retirement. Check FIFO progress, release
of each buffer reference, page-reference balance and callback compatibility with
the destination pipe; a source pipe's binding alone cannot determine that call.
Measure unaffected-cohort tail latency, text/state memory, pause and dispatch
cost separately from ordinary context switching. On the minimal kernel use two
BusyBox pipeline groups with admitted `dup`/`fork`, namespace changes and creator
exit. For `SCM_RIGHTS`, add a small userspace helper and admit the complete
configured UNIX-socket/SCM closure. Queue a pipe descriptor, close every sender
alias and exit the sender before receiving it; attempt version retirement while
the reference is queued. Receive in the other cohort and check the object's
binding, buffered bytes and final release. Repeat with `MSG_PEEK`, retaining
the peeked alias while consuming/closing the ordinary received descriptor;
neither receive nor closing that descriptor ends the peeked alias's lifetime.
Also close the receiving socket with the message still queued and verify cleanup
without a delivered descriptor. Compare native reference/EOF behavior and report
retained-version memory and retirement delay separately from publication pause.
Include io_uring retained-file roots when configured/admitted.
Compare each variant with its separate native oracle. Two variants of one
revision do not demonstrate two Linux versions; use actual revisions with their
shared representation/semantic contracts established. Object cohorts alone are
not complete container isolation.

## 7. Live component regrouping without changing authority (added)

**Prior work and delta.** Knit flattened selected existing C component groups for
cross-component optimization at configuration time
([OSDI 2000, §§4, 6](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
SPIN's dynamic linker combined domains into aggregate namespaces
([SOSP 1995, §3.1](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
Click hot-swapped router graphs, preserving supported state and leaving the old
configuration running after initialization failure
([ACM TOCS 18(3), 2000, §2.6](https://read.seas.harvard.edu/~kohler/pubs/click-tocs00.pdf)).
FlexOS selected compartment mappings/protection mechanisms at build/deployment
([ASPLOS 2022, §§1–4](https://owl.eu.com/papers/flexos-asplos22.pdf)).
The tentative delta is **live performance/update regrouping of automatically
admitted Linux while function authority and type epochs remain fixed**. Groups
are not isolation boundaries; the claim concerns neither first runtime composition
nor switching protection strength.

**Needs.** Ordinary LLVM rebuild/link passes and replacement of the complete
invalidation closure. Inlining carries constituent authority and dependencies;
merging must not authorize every member to write their union. Splitting a
caller-specific static subprogram into an independently admitted entry requires
proving its actual context. Changed code needs admission; previous results cannot
be blindly reused. Regrouping must preserve layouts, interface meaning and effects.

**Benefit.** Recover hot-edge inlining or reduce future cold-path update size.
Knit's Clack flattening reduced packet traversal **2,411 → 1,574 cycles** on
200 MHz Pentium Pro machines; this was static router composition
([OSDI 2000, §6](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
Click installed a **50-element configuration in <0.1 s** on a 700 MHz Pentium III,
an installation result rather than packet-pause bound
([ACM TOCS 18(3), 2000, §2.8](https://read.seas.harvard.edu/~kohler/pubs/click-tocs00.pdf)).
Its three later local optimizations together reduced forwarding-path time
**1,657 → 1,101 ns (34%)**, excluding device interactions and not isolating fusion
([ASPLOS 2002, §§8.1–8.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
There is no cited speedup for live Linux regrouping under fixed function authority.

**Demonstration.** Build the complete pipe closure in hot-edge merged and
cold-update split groupings; switch between them with unchanged state/layouts.
Compare fixed merged, fixed split and live regrouping under equal optimization
settings. Report cycles, rebuilt functions, verification time, text bytes and
amortized preparation cost. Require rejection of a store that another member may
perform but the selected function may not, before/after inlining. Abort preparation
and check original bindings/data; repeat success/abort without accumulating code
or registrations. Faster fixed merged code establishes inlining, while live
regrouping must repay its additional preparation. Keep this optional after the
main stateful switch experiment.

## 8. Instrumented variants of any function on demand

**Prior work and delta.** KernInst instrumented almost any instruction in an
unmodified running Solaris kernel with trusted/privileged instrumentation
([OSDI 1999, §5](https://www.usenix.org/legacy/events/osdi99/full_papers/tamches/tamches_html/tamches.html)).
DTrace provided dynamic instrumentation and zero disabled-probe cost
([USENIX ATC 2004](https://www.usenix.org/conference/2004-usenix-annual-technical-conference/dynamic-instrumentation-production-systems)).
Split Kernel selected hardened/unhardened Linux functions by process partition
([CCS 2014, author abstract](https://research.ibm.com/publications/a-tale-of-two-kernels-towards-ending-kernel-hardening-wars-with-split-kernel)).
PartiSan generated instrumented/uninstrumented function variants and selected
between invocations ([RAID 2018, §§3, 8](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
Linux KCSAN already offers runtime on/off, report filtering and sampling controls
for compiler-instrumented kernel code
([Linux v6.12 documentation, 2024](https://www.kernel.org/doc/html/v6.12/dev-tools/kcsan.html)).
KFENCE already samples heap allocations into guarded pages with runtime sampling
controls; KMSAN uses compiler instrumentation to propagate initializedness and
value origins across kernel operations
([Linux v6.12 documentation, 2024: KFENCE](https://www.kernel.org/doc/html/v6.12/dev-tools/kfence.html),
[KMSAN](https://www.kernel.org/doc/html/v6.12/dev-tools/kmsan.html)).
The increment is **admission under fixed source-function authority and complete
code/effect retirement of instrumented Linux implementations**. On-demand
observability and instrumented variants themselves are not new. Removing
diagnostic code/state must be demonstrated separately from toggling checks.

**Needs.** Generic instrumentation, admitted context-correct diagnostic exports,
bounded telemetry and observer retirement. Helpers own their buffers; instrumentation
cannot grant the source function additional direct write rights. Establish
metadata for already-live objects or limit coverage to activation onward.
KMSAN documents incorrect parameter and stack metadata, including false positives,
when instrumentation is omitted
([Linux v6.12 documentation, 2024, Disabling the instrumentation](https://www.kernel.org/doc/html/v6.12/dev-tools/kmsan.html)).
For provenance diagnostics, include value producers, copies and parameter/return
boundaries in the diagnostic closure; call-graph admission alone does not supply
that history. Mark unavailable preactivation history as unknown. Preserve shared
diagnostic metadata until its remaining consumers finish or accept a handoff.
A ThreadSanitizer-like diagnostic can miss a race when one conflicting access
remains uninstrumented, as PartiSan notes
([RAID 2018, §8](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
KCSAN can infer unknown-origin races from changing values, but sampling and
partial memory-order coverage still miss races
([Linux v6.12 documentation, 2024, Implementation Details/Key Properties](https://www.kernel.org/doc/html/v6.12/dev-tools/kcsan.html)).
“Any function” must be scoped to admitted units/contexts, including inlined code;
NMI, hardware entry and runtime/verifier instrumentation need separate evidence.
Diagnostic checks supplement safety admission, not replace it.

**Benefit.** Diagnose permitted-write logic faults/internal behavior without
permanent whole-kernel instrumentation. PartiSan's SPEC integer geometric-mean
ASan overhead fell **103% → 33%**, UBSan **59% → 14%** using matched PGO and a
**1% estimated sanitization budget**; partitioning alone cost **2%**, and ASan
bookkeeping without checks **27%**. These sampled user-program measurements do
not establish complete detection or eBPFOS cost
([RAID 2018, §6](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
KCSAN documents **5.0× kernel-boot slowdown** with its default configuration on
eight CPUs and **2.8×** from runtime fast-path overhead alone. These are boot
measurements, not BusyBox steady-state estimates
([Linux v6.12 documentation, 2024, Key Properties](https://www.kernel.org/doc/html/v6.12/dev-tools/kcsan.html)).
KFENCE's default pool is **2 MiB for 255 guarded objects with 4 KiB pages**;
exhaustion prevents further guarded allocations. This fixed pool size is not
whole-kernel diagnostic memory, and sampled coverage is not static admission
([Linux v6.12 documentation, 2024, Tuning performance](https://www.kernel.org/doc/html/v6.12/dev-tools/kfence.html)).

**Demonstration.** Switch a complete pipe closure to variants recording branch
and occupancy events, then retire under load. Test new and already-live partly
filled pipes, concurrent metadata setup and event counts against the driver.
Compare ordinary, recording-disabled, enabled and fully retired execution;
report drops, semantic differences, cycles and reclaimed state. Both ordinary
and instrumented variants must reject the same unauthorized write under fixed
rights. For an admitted permitted-write logical mutation, report detection,
misses and false alarms under valid concurrency. Scope the result to this closure
and recorded history. Trigger a history-dependent diagnostic condition with known
postactivation history and unavailable earlier history; report the latter's
coverage limit. Retire with a telemetry consumer still holding buffered events;
check their delivery or documented loss and the eventual release of metadata.
For race diagnostics include conflicting accessors and ordering events outside
the nominal subsystem in the admitted test closure;
report instrumented access sites, sampling settings and observed reproductions.
No report does not establish race freedom.
Stopping telemetry alone does not demonstrate retirement.

## 9. Profile-guided re-optimization while code runs

**Prior work and delta.** KernInst profiled, repositioned and replaced running
Solaris 7 TCP code, including already optimized versions
([Workshop on Binary Translation 2001, §§2–3, 6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus optimized running eBPF network IR with admission
([ASPLOS 2022](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Shadow Kernels implemented per-process kernel-text remapping over shared data
through Xen and proposed per-process PGO with unchanged data sections. Its
evaluation measured creation/remapping costs, not PGO gains
([APSys 2015, §§2.1, 4–5](https://api.repository.cam.ac.uk/server/api/core/bitstreams/e809b028-293b-4820-a11f-ecca4990d6c4/content)).
Linux AutoFDO documents profiling/merging/rebuilding
([kernel documentation, accessed 2026](https://docs.kernel.org/dev-tools/autofdo.html));
BOLT optimizes linked `vmlinux` and requires boot-image repackaging
([LLVM documentation, accessed 2026](https://github.com/llvm/llvm-project/blob/main/bolt/docs/OptimizingLinux.md)).
The delta is **complete automatically compiled Linux closures, fixed authority
and safe live publication/retirement**. Neither online kernel optimization nor
native offline optimization is new; PGO should not define the paper.

**Needs.** Profiles, retained IR, standard LLVM passes and stock codegen/verifier/JIT.
No project-specific JIT or code cache. Attribute native-PC samples to the correct
version's IR and inline sites before retired addresses can be reused. Establish
that hardware sampling works in the KVM setup, or use an admitted counter variant
and measure its cost. Profile likelihood cannot justify unsafe assumptions.
Inspect emitted native code: metadata alone does not prove that the stock JIT
retains the intended layout improvement. Discard stale or unprofitable variants.
Charge profiling, compilation, admission, publication, interference and coexistence.

**Benefit.** Adapt to workload phases without restarting applications. KernInst
reported **36.0 → 33.6 s** for a Web-client benchmark and **6.6 → 5.44 μs** for
`tcp_rput_data` plus callees ([WBT 2001, §6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus's Katran preparation took **569 ms** analysis/optimization/map work plus
**151 ms** bytecode generation and **6.1 ms** injection
([ASPLOS 2022, §6.3](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Its NAT case lost **about 6% throughput** under low-locality traffic as new flows
repeatedly invalidated specialization; manually disabling that table's
optimization removed the degradation
([ASPLOS 2022, §6.5](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
*One Profile Fits All* reported **8.02% pooled-profile versus 10.03% application-specific
average end-to-end speedup** over eight applications on Linux 5.11/LLVM 13,
without live publication ([ACM SIGOPS OSR 56(1), 2022, §4](https://meugur.github.io/files/one-profile-fits-all-osr-22.pdf)).
This motivates a strong shared PGO baseline, not a predicted online gain.
Shadow Kernels measured **1.4 ± 0.1 ms** creation and **about 4.2 μs** extra
switching cost for ten modified pages on Linux 3.19/Xen, Xeon E3-1230 V2 at
3.3 GHz; these are text-view costs, not optimization benefit or upgrade downtime
([APSys 2015, §§5.2–5.3](https://api.repository.cam.ac.uk/server/api/core/bitstreams/e809b028-293b-4820-a11f-ecca4990d6c4/content)).

**Demonstration.** Alternate small-message/bulk pipe phases; profile, rebuild
and switch the complete closure without changing layouts. Compare generic,
pooled-profile offline PGO, application-specific offline PGO and online PGO.
Include profiling without optimization, and replacement with unchanged code,
to expose collection and switching costs. Test fixed phase-trained variants on
matched/opposite phases and a second pipeline retaining generic code. Report total
workload time, tail latency, cycles, native instruction layout, text size,
compile/admit/pause cost and break-even above/below different phase lengths.
Charge preparation CPU even on separate cores. Repeat through BusyBox on the
minimal kernel and separately boot native PGO/BOLT controls where supported.
Include phase changes faster than preparation; report discarded variants,
repeated preparation and negative net gains. Record total wall-clock time and
background CPU separately when compilation overlaps application execution.
A faster hot loop or excluded preparation cost does not establish net benefit.

## 10. Live kernel data-layout diversification (added)

**Prior work and delta.** A MINIX-based system permuted fields and migrated live
OS-process state between type-uniform randomized variants
([USENIX Security 2012, §§5–6](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
SALADS gave selected Linux objects independent self-randomizing field layouts,
with offset records, access instrumentation and synchronization
([ESORICS 2015, §§3–4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
SALADSPlus changed the instrumented protected-type whitelist at runtime
([Cybersecurity 1(3), 2018](https://link.springer.com/article/10.1186/s42400-018-0003-x)).
The delta is **stock admission of every regenerated Linux accessor with coordinated
state-preserving type epochs and effect retirement**. Live Linux relayout is
already possible; eBPFOS's one-layout-per-type model offers less instance diversity
than SALADS. This is a use of migration, not a new security primitive.

**Needs.** Generic relayout, matching BTF, complete aliases/accessors and migration.
Preserve semantic field identity and authority; exclude fixed hardware/wire/user
ABIs and unsupported raw-offset/cross-field dependencies. A source-layout
assumption must be preserved or the transformation declined. Static bounds
admission does not prove new offsets preserve abstract behavior. Shared types
change for all tenants. State a residual threat model: permitted-field logical
corruption is not repaired by moving the field.

**Benefit.** Refresh representations without reboot or lost buffered state.
SALADS selected **23 Linux 2.6.23.1 structures** and reported **6.7–28.8% lmbench
overhead (16.7% average)** at access threshold 5, including **6.7% for pipes**;
boot-time memory averaged **8.6% extra over three boots**
([ESORICS 2015, §§4.2–4.4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
These measure dynamic-offset randomization cost, not eBPFOS migration costs or
an attack-prevention rate. Fixed offsets within an epoch might reduce access
cost, but must be verified in the emitted code and amortized against replacement.

**Demonstration.** After the complete pipe switch works, generate supported
internal reorderings and cycle layouts under live data, poll and sleeping callers.
Compare abstract contents/retained fields with native Linux, rather than bytes
across layouts. Compare unchanged layout, one-time and periodic eager relayout
at several frequencies. Report offsets, alias coverage, steady-state access
cost, compilation/admission, pause and peak memory. Refuse an unsupported
layout-dependent access without publishing anything. This demonstrates a mechanism,
not universal type relocation or measured security effectiveness.

## 11. Function-granular fault containment and micro-reboot

**Prior work and delta.** Nooks/shadow drivers isolated Linux extensions and
reconstructed class-specific state ([SOSP 2003](https://nooks.cs.washington.edu/nooks-sosp.pdf),
[OSDI 2004](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html)).
Microreboot required important state in surviving stores and no direct pointers
across application-component boundaries; non-idempotent retries needed rollback
or compensation
([OSDI 2004, §2](https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html)).
CuriOS refactored C++ OS services around persistent client-state regions,
granting server write access during requests and using service-specific
reconstruction. Its multithreaded implementation could expose several clients'
regions simultaneously
([OSDI 2008, §§4.2–4.3](https://www.usenix.org/legacy/events/osdi08/tech/full_papers/david/david_html/index.html)).
Akeso added Linux-core request rollback with compiler logging/dependency tracking
but excluded device interaction and did not guarantee user-state consistency;
some rolled-back syscalls that had already returned required killing the process
([ASPLOS 2009, §§3, 5–7](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
Membrane restarted Linux ext2/ext3/VFAT with preserved sessions through checkpoint,
replay and stack unwinding; transient fail-stop faults were favored, wild writes
could defeat recovery, and repeated deterministic failure returned `-EIO`
([FAST 2010, §§3–4](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
RedLeaf used safe Rust domains/private heaps, tracked shared-reference ownership,
proxy continuations and driver-specific reconstruction
([OSDI 2020, §§3–4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
MOAT isolated BPF extensions from native Linux using page-granular supervisor
protection keys and helper defenses, including protection against studied verifier
bypasses ([USENIX Security 2024, §§4–6](https://www.usenix.org/system/files/usenixsecurity24-lu-hongyi.pdf)).
SafeBPF sandboxed extensions using SFI or ARM MTE, instrumenting JIT output
and copying accessed context fields. Its MTE design handles tag violations by
kernel panic; spatial isolation does not establish service availability or recovery
([ACM CCSW 2024, §§3–5](https://tfjmp.org/publications/2024-ccsw.pdf)).
kSFS's four faulty-filesystem mount tests terminated WebAssembly sandboxes without
kernel crash/stall; they did not demonstrate state-preserving restart
([USENIX Security 2026, §§3.2, 7.5](https://www.usenix.org/system/files/usenixsecurity26-peng-dinglan.pdf)).
The delta would combine **fixed per-function static authority across unchanged
Linux closures with retirement and an actual recovery protocol**. Fine-grained
Linux recovery is not new; rejection before execution is a separate capability.

**Needs.** Detection, recoverable state, a dependency/commit protocol and
lock/reference repair beyond static admission. Valid writes may violate abstract
invariants; a ledger cannot undo consumed data or committed I/O. Recovery follows
shared-state dependencies, not component names. Keep recovery code outside the
failed set. Surviving references prevent reclaiming an allocating component's
whole heap. Unchanged Linux's shared typed objects do not provide Microreboot's
separation of restartable logic from surviving state; identify which fields and
operations can be reconstructed before choosing a restart unit.
Field authority alone does not isolate client objects: bound which instances
a failing request can reach before claiming unaffected-client containment.
A failed call that cannot finish cannot simply drain; per-call
continuations/proxies would extend the present direct-call contract. Same-version
restart does not cure deterministic bugs. Bounded steps do not prove total
progress or bounded lock/RCU lifetimes across re-entries.
Static containment assumes sound verifier analyses, faithful lowering/JIT and
KOperation contracts. Compiling the verifier itself establishes neither the
soundness of its analysis nor protection against failures in that trusted machinery.

**Benefit.** Limit disruption when state/dependencies permit reconstruction.
Microreboot's stateless session EJBs recovered in **411–601 ms**, versus
**19,083 ms** for JVM/JBoss restart (ten trials per component, 500 concurrent
clients); these are application-server results
([OSDI 2004, Table 3](https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html)).
CuriOS recovered the system after **95% of manifested networking register-bit-flip
faults**, but **45% of those recoveries terminated one client's TCP connection**.
System usability meant scheduling new processes and accessing disk; it did not
require every client's state to survive
([OSDI 2008, §6.1](https://www.usenix.org/legacy/events/osdi08/tech/full_papers/david/david_html/index.html)).
Akeso reported fault-free benchmark runtime **1.08–5.6×**
over its SVA-ported Linux 2.4.22 baseline; the Postmark case was **178 → 1,004 s**
([ASPLOS 2009, §6.3, Table 4](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
Membrane's controlled recovery costs were **8.6 ms** with empty tracked state,
**22.0 ms** with 800 sessions and **25.2 ms** with 100,000 log records. Its VFAT
sequential writes took **18.5 → 20.2 s (9.2%, calculated)** in the failure-free
comparison; the table does not support a blanket ≤2% overhead claim
([FAST 2010, §5, Tables 4, 6](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
RedLeaf crashed an in-memory block driver every second during 4K file I/O;
writes fell **423 → 356 MB/s (reported 16%)**, including repeated recovery
([OSDI 2020, §5.4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
These state/fault-specific measurements do not predict eBPFOS recovery latency.
MOAT's Linux 6.1.38/Intel 8505 socket-filter test with five simultaneous filters,
16-byte UDP packets and 1 GbE measured **587.22 → 575.33 thousand packets/s**
(reported about **2%** loss) versus unsandboxed BPF
([USENIX Security 2024, §6.2, Table 4](https://www.usenix.org/system/files/usenixsecurity24-lu-hongyi.pdf)).
SafeBPF reported **up to 4% Apache request-rate loss**, but **7% TCP sendfile
throughput loss** with `sockfilter` in Netperf. Its Linux 6.3.8/M2 Pro performance
tests used MTE instruction analogs; actual MTE functionality used QEMU
([ACM CCSW 2024, §§6.1–6.2, Tables 2–3](https://tfjmp.org/publications/2024-ccsw.pdf)).
These measure extension-sandbox overhead, not static function authority,
Linux implementation replacement or micro-reboot cost.

**Demonstration.** Separately report unsafe variants rejected, ordinary service
errors handled and actual post-failure reconstruction. For the last, inject a
specified transient fault leaving permitted pipe state inconsistent; detect and
restore the service invariant while another pipe runs. Keep valid shared-object
references and buffered data in both pipes across failure, and include a second
consumer that already acted on the affected write. Report injected, manifested,
detected and system-recovered faults separately from recoveries preserving the
affected client's state. A pipe read that returned bytes before the fault must not
silently deliver them again on retry; check byte identities/order as well as
service resumption. Report the dependent recovery set, lock/reference balance,
descriptor continuity, lost/duplicated bytes and unsupported failures. Compare
same-version restart with corrected replacement for a deterministic bug. Measure
failure-free recovery-support overhead separately from outage/replay. Discarded
buffered bytes count as lost state; successful retirement alone is not recovery.
Until reconstruction works, headline prevention/error handling/replacement only.

## 12. Architecture-portable kernel components

**Prior work and delta.** LLVA-OS ported Linux 2.4.22 to a virtual ISA/abstract
kernel operations by manually replacing assembly; its x86 prototype booted to
multi-user mode, without memory-safety claims
([WIOSCA 2006, §§IV–V](https://llvm.org/pubs/2006-06-18-WIOSCA-LLVAOS.pdf)).
SVA ported Linux into a typed virtual architecture, combining static checking
with dynamic bounds/call checks. Its port changed **288 architecture-independent
lines and 4,778 architecture-dependent lines**, including allocator/analysis
changes; the small independent count is not the complete porting effort
([SOSP 2007, §§3–6, Table 4](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
Transkernel's ARK executed unmodified stateful Linux suspend/resume binaries
across ARMv7-A/M through DBT/emulation with native cold-path fallback; its
prototype shifted kernel addressing and excluded unrouted devices
([USENIX ATC 2019, §§3, 6, 7.5](https://www.usenix.org/system/files/atc19-guo_0.pdf)).
Popcorn migrated application threads across ISAs with per-ISA native binaries
and stack/register transformation; migration during kernel services and migration
of kernel threads were excluded
([ASPLOS 2017, §§5.1–5.3](https://popcornlinux.org/publications/asplos2017.pdf)).
UNIFICO imposed common stack/ABI/address layouts for x86-64/ARMv8 binaries,
validating process migration through modified CRIU checkpoint/restore. Its
prototype left multithreaded execution as future work
([CC 2024, §§3–5](https://www.pure.ed.ac.uk/ws/portalfiles/portal/416254222/UNIFICO_MAVROGEORGIS_DOA23122023_AFV_CC_BY.pdf)).
BPF's ISA is standardized but has optional conformance groups/endian-dependent
encoding ([IETF RFC 9669, 2024, §§2–3](https://datatracker.ietf.org/doc/html/rfc9669)).
CO-RE relocates accesses across layouts, not live kernel state
([libbpf documentation, accessed 2026](https://libbpf.readthedocs.io/en/latest/libbpf_overview.html)).
The delta is **automatic unchanged-source Linux lowering, stock static admission
and compatible stateful replacement contracts**; virtual-ISA/cross-ISA execution
already exists.

**Needs.** Target-supported stock JIT/context/instruction groups, compatible
layouts/ABI or target recompilation, endian/word-size and source memory-model
preservation, and target-specific KOperations/assembly proofs. Admission and
layout compatibility do not establish compatibility of compiled constants:
arm64 Linux supports 4/16/64 KiB page configurations
([Linux v6.12 Kconfig, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/arch/arm64/Kconfig)).
Recompile target-dependent paths when their assumptions differ. Admission and
native-code correctness are separate: Jitterbug's modeled checks found **16
previously unknown bugs in five JITs**, not a proof of every current JIT
([OSDI 2020](https://www.usenix.org/system/files/osdi20-nelson.pdf)).
Cross-ISA offloading also requires memory/coherence/interrupt facilities and
execution-state handoff; bytecode reuse supplies none of these automatically.

**Benefit.** Reuse lowerings/component logic; quantify effort rather than promise
a speedup. UNIFICO reported **<6% average execution-time overhead / about 10%
binary-size overhead** on compute-intensive NAS benchmarks. These are compiler
representation costs, not end-to-end migration latency or kernel-component costs
([CC 2024, §§1, 6](https://www.pure.ed.ac.uk/ws/portalfiles/portal/416254222/UNIFICO_MAVROGEORGIS_DOA23122023_AFV_CC_BY.pdf)).
SVA-Safe's 64k pipe benchmark reduced bandwidth **66.5%** from
**574 MB/s native**, while its raw pipe syscall latency increased **280%**
from **7.25 µs**, on an 800 MHz Pentium III/Linux 2.4.22. These are total costs
against native, not isolated safety-check overhead. The tested kernel omitted
safety instrumentation for memory management, utility libraries and character
drivers because of boot errors; the paper's complete-kernel analysis was a
separate static result
([SOSP 2007, §§7.1, 7.3, Tables 7–9](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
LLVA-OS's GCC-built interface comparison reduced 4 MB/4 KB-buffer pipe
throughput **264.17 → 200.84 MB/s (23.97%)** on a 550 MHz Pentium III; it did
not benchmark the LLVM virtual-ISA build
([WIOSCA 2006, §V](https://llvm.org/pubs/2006-06-18-WIOSCA-LLVAOS.pdf)).
ARK's warm-cache **2.7× busy cycle-count ratio** compares M3/A9 cycles, with M3
cycles **6× longer**; its **34% lower suspend/resume energy** combines measured
core and modeled DRAM/IO energy on OMAP4460
([USENIX ATC 2019, §§7.1–7.4](https://www.usenix.org/system/files/atc19-guo_0.pdf)).
These measurements do not predict eBPFOS deployment cost, whole-kernel latency
or energy.

**Demonstration.** Run the same pipe-source closure under real x86-64 and arm64
KVM with separate same-target native oracles; repeat switching and ordering tests.
Report source reuse, target recompilation and byte-identical object reuse as
separate results. The latter requires compatible actual representations/context
contracts and execution of that object on both targets. Include cold/reused
load/admission and stock-JIT preparation cost, target-specific dependencies and
per-target native performance ratios. On supported arm64 KVM configurations,
vary page size and exercise transfers crossing page boundaries and capacity
changes against each configuration's native oracle. Report page and byte units;
equal BTF alone cannot justify reusing code with a different compiled page size.
Separate generic compiler/lowering work
from architecture-dependent assembly/KOperation work; record excluded or
unadmitted closures rather than treating a bootable subset as complete coverage.
Host cross-build/software-emulated boot is diagnostic. Two separate kernels do
not establish live cross-ISA migration,
peripheral-core offloading or portability of hardware entry/the complete kernel.

## 13. Replace the switching and admission machinery itself (added)

**Prior work and delta.** DynAMOS replaced its own trampoline-installing function
with an instrumented duplicate
([EuroSys 2007, §6](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Theseus jointly replaced its Ethernet driver and
evolution client, using the client's own evolution features while preserving
downloads ([OSDI 2020, §7.1](https://www.usenix.org/system/files/osdi20-boos.pdf)).
Self-update, including an update mechanism's own function, therefore predates
eBPFOS. The proposed delta is **replacement of
automatically compiled switching machinery and stock verifier/JIT components
under the same function/type, authority and retirement contracts**, inside a
Linux-derived kernel. Updating a client application establishes a narrower scope.
An instrumented duplicate installer likewise does not establish complete
runtime-state migration or replacement of the verifier/JIT.

**Needs.** Admit replacements using the running admission machinery; prepare an
eBPF handoff closure that does not depend on the component being replaced.
Stop new update transactions, finish or abort existing ones, and preserve epoch,
ledger, object and code-reference state. Resolve dependencies on the allocator
and scheduler rather than making a permanent native updater an exception.
Admission establishes code safety, not correctness of a replacement verifier or
JIT. Preserve stock verifier semantics and separately establish faithful lowering
and native-code correctness; the replacement cannot certify its own correctness.

**Benefit.** Repair or optimize maintenance machinery without discarding live
application state or leaving an unreplaceable runtime. Theseus's joint network
update took **65.6 ms total** across loading, dependency/relocation handling,
state transfer and cleanup; total time is not downtime
([OSDI 2020, Figure 2(c)](https://www.usenix.org/system/files/osdi20-boos.pdf)).
This supplies no latency estimate for eBPFOS verifier/JIT replacement.

**Demonstration.** After a complete pipe switch works, replace one admitted
layout-compatible runtime bookkeeping function, then perform another pipe
switch with retained objects and waits. Fail preparation and verify that updates
still work through the old runtime. On the minimal kernel, replace the complete
runtime closure while BusyBox pipelines run, then exercise admission and another
subsystem update. Verifier/JIT replacement requires its own complete closure and
correctness evidence. Report pause, lost progress, pending-transaction handling
and retired references; a changed host driver establishes none of these results.

## Recommended paper story and evidence

The two recommended experiments require an unchanged-source **complete
implementation closure** to be admitted, with live objects/callers surviving
publication and retirement. Compare generic eBPFOS and separate native Linux;
a gain over generic eBPFOS alone does not establish a gain over Linux.
Replacing switching/admission machinery is a later generality test.

| Proposed headline | Required comparison | What the result would establish |
|---|---|---|
| Stateful Linux-version upgrade | Separate native runs of each source revision; admitted eBPF revisions with and without a switch; affected and unrelated workload latency | Preserved live state/operation progress, measured switch cost and disruption beyond the changed closure; the new revision's own speedup is separate |
| Application specialization | Generic/specialized admitted closures; matched minimal native configuration/privilege; constant-only, pooled-PGO and code/layout controls; another application's shared-layout cost | Net application benefit, including preparation, reconstruction and invalidation; coordinated shared relayout, with each transformation's contribution isolated |
| Complete effect teardown | Matched registration workload and repeated replacement/removal with live subscriptions; separate native BPF-link lifetime control | Correct retained subscriptions, drained retired registrations, cleanup cost, and coverage beyond a supported attachment |

A generated field reorder alone supports layout migration, not a real
cross-Linux-version upgrade. Code-only specialization supports that narrower
claim; it does not demonstrate optimized live data layouts. If specialization
does not repay preparation within the measured application lifetime, report the
mechanism and cost rather than headline a net speedup. These distinctions matter
because the close live-update and specialization precedents above already
establish the individual mechanisms.
LUCOS's Linux data/accessor updates already precede a cross-version layout
demonstration ([VEE 2006, §5.1](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf));
that headline must establish the full compilation/admission/state/effect contract.
In particular, DynAMOS's pipefs adaptation predates the proposed pipe milestone
([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf));
the subsystem choice alone supplies no novelty. Show the automatic compilation,
admission, type/accessor coordination and effect retirement that distinguish it.

Scope conclusions to admitted, executed closures. Milestone one is a KVM closure
test using an eBPF driver and objects constructed through admitted exports;
actual BusyBox syscall execution requires the minimal all-eBPF kernel. A pipe
result establishes one subsystem, not a whole verified kernel or arbitrary
migration/recovery.

Current evidence is prerequisite work. The [census at `b9c45460`](../../experiments/m2-busybox-set/STATUS.md)
reports **59/21,462 configured-image functions closure-complete** in private
caller contexts, **zero complete subsystems and no KVM switch**, using saved
matching IR/BTF and the recorded
ELF denominator rather than the changed persistent `vmlinux`. The joined
[VMA pilot](../../experiments/u-imports/VMA-PROTECTION-CLOSURES.md) and
[global-load pilot at `29770186`](../../experiments/u-imports/GLOBAL-LOAD-CLOSURES.md)
each report **1,024 paired KVM cases / zero differences**. These private-storage
results do not establish field-authority enforcement, shared lifetimes,
interrupt/SMP contexts or switching. Both pilots are joined in the census.
The joined [original load-tick closure](../../experiments/u-imports/LOAD-TICK-CLOSURES.md)
adds `calc_global_load_tick` in private run-queue/global storage; its recorded
**1,024 paired cases** and fresh four-vCPU admission establish neither scheduler
ownership nor shared-object/SMP correctness.
The joined [load-export closure](../../experiments/u-imports/LOAD-EXPORT-CLOSURES.md)
adds three original functions in that private-storage context; it establishes
neither a complete subsystem nor switching.
The [inlined tree audit](../../experiments/m2-busybox-set/INLINE-ROOTS.md)
adds **512 recorded diagnostic pairs** with matching states and fresh admission,
but excludes both roots from the unchanged census; rebuilt objects were not
executed. Inlining requires draining every containing compiled owner.
The new [pointer-observation inventory](../../experiments/m2-busybox-set/POINTER-OBSERVATIONS.md)
records potential equality/ordering and encoded-address flows; it does not
attribute them to live objects of a changed type or grant relocation permission.

[Migration pilots](../idioms/component-switching.md) test private generated
algorithms, not Linux subsystem oracles; reverse widening may refuse out-of-range
values. The new [migration-value argument](../idioms/migration-values.md) states
conditional retained-byte/frame lemmas with symbolic checks, assuming stable
source memory and disjoint unpublished destination storage. It does not establish
compiler conformance, abstract-state preservation or concurrent switching.
The host switching model assumes quiescence. The
[3,066-name pipe envelope](../../experiments/m2-busybox-set/MILESTONE.md) remains
incomplete: missing bodies, indirect targets, assembly, caller contexts and
layout/reference holders must be resolved. Declaration/ledger counts do not prove
retirement coverage; live-root discovery and the compiled switching runtime
remain obligations.

Preserve raw KVM output, compiler/verifier identities and failures under
`results/<run>/`. Measure steady-state cost separately from compilation,
admission, quiescence, migration and retirement; check retained data/progress,
cross-version calls, stale effects and abort under concurrent load.
**This research lane ran no KVM experiment.**
