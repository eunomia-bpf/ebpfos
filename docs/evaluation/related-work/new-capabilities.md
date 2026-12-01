# New capabilities enabled by eBPFOS

Research assessment, revised 2026-10-07. The reference is the end state in
[design.md](../../design.md): automatic compilation of unmodified Linux source,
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

- **Shared types have one logical version per epoch; private types have one per
  view.** The design's three levels distinguish same-source specialization,
  different implementations/layouts reached through a view's object operations,
  and interleaved implementations over shared global state. Private-layout
  divergence requires ownership/reachability evidence for every direct accessor.
  Shared global variants additionally need an interleaving proof preserving layout,
  lock protocol and invariants. Tagged lazy migration is a separate mechanism.
- **Task, object and callback binding differ.** Task entries use the task's view;
  retained objects use their own implementation even after transfer to another
  view. Registered callbacks retain their registering version; unbound interrupt/
  kernel-thread work uses the default view. Creator exit or a task-view change
  alone cannot retire objects, callbacks or their implementation.
- **Calls and target sets require coordinated publication.** Exposing new callees
  before draining old callers permits mixed-version calls; an entry-pointer
  store cannot publish every direct call, callback, and layout atomically.
  The [switching protocol](../../../archive/history/idioms/component-switching.md) closes affected
  admission, drains old execution, then publishes the complete graph. Abort
  before commit restores old state; switching back after commit is a new update
  that must preserve work completed since commit.
  Function-pointer calls compile to closed, BTF-typed target sets derived from
  initializers, IR stores and ledger registrations. Adding an ops-table/callback
  target republishes affected dispatchers; one member permits a bound direct call.
  Unresolved target sets are not admitted. Retained objects/callbacks can keep old
  targets live even when future task entries use the new implementation.
  Ordinary calls must remain within one implementation; a sleeping call instead
  needs the defined restart contract, preserving its completed prefix and resuming
  from captured continuation state. That exception is not permission to replay I/O
  or mix old offsets with a new layout.
- **Specialization needs a compiler, not just switchability.** Partial evaluation,
  aggregate relayout, and fused-path generation need generic LLVM transformations
  and semantic validation. The baseline compiler preserves source layouts;
  runtime replacement alone does not generate optimized data layouts.
- **BTF describes representation, not meaning.** Retaining fields does not prove
  a cross-version semantic migration. Pointer aliases, locks, reference counts,
  and external state also need preservation. Unsupported migrations must be
  rejected; the design's migration-generator theorem is an obligation. The
  update set includes transitive containing layouts and allocation/stride/copy
  constants, even where a function never names a changed field; a direct
  read/write census is insufficient ([switching analysis](../../../archive/history/idioms/component-switching.md)).
- **Verification is not functional correctness or recovery.** Permitted-field
  corruption, a wrong return value, or repeated bounded steps without global
  progress can still break a service. The ledger reverses registrations and
  resource lifetimes; it cannot undo a packet already sent or arbitrary committed
  filesystem I/O.
- **Per-function authority remains an implementation obligation.** IR write sets
  alone do not enforce access restrictions. See the unresolved writable-object
  representation in [kernel-writes.md](../../../archive/history/idioms/kernel-writes.md). Replacement
  must not grant itself new rights merely by declaring a larger write set.
  A release/security patch adding field writes must satisfy the fixed original
  authority contract; report unsupported authority changes separately from
  compilation, migration and admission failures.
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
Upgrade's N=5 concerns the combined admitted-Linux contract; automatic semantic
conversion alone has the synthesis precedents in [§1](#1-stateful-subsystem-upgrade-across-linux-versions).
Immediate logical cutover with concurrent lazy physical migration is also established
in databases; the score requires the Linux code, alias, authority and retirement contract.
Active-stack/local-state reconstruction also has the UpStare precedent in §1;
the upgrade score requires supported Linux continuation/effect preservation.
Specialization's score concerns live admitted code/data evolution, rather than
offline Kconfig reduction or running an application at kernel privilege.
Code-only application-constant specialization would score N=1: Linux TCP/IP
already supported it dynamically, and Synthetix guarded per-process/file
specializations; the N=4 combination requires demonstrated
live layout/accessor evolution and the stated safety/retirement contract
([LCN 2004, §§II–IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf),
[SOSP 1995, §3](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
Adaptive layout optimization alone also scores N=1: runtime structure splitting and
online object-placement selection already exist;
[§2](#2-specialize-kernel-paths-and-data-for-one-application) distinguishes their mechanisms.
Region-local packing also has LLVM-analysis precedents; the specialization score
requires persistent layout/accessor evolution across calls, not a temporary copy
that restores the original representation at region exit.
The first layout experiment can change a shared representation globally or a
view-private representation with proven access boundaries. Tenant variants score
N=3/F=3 for per-process implementations/private layouts; shared-global interleaving
remains F=1 without its additional proof. A container claim additionally needs the
configured namespace, credential and accounting semantics; a two-view pipe driver
does not demonstrate those closures. View selection has strong precedents below.
Per-container module replacement alone scores N=1: vKernel already rebinds a
running container to a newly loaded private instance. The tenant score requires
the admitted unchanged-Linux, live-state/layout and retirement combination in §6.
Instrumentation's F=5 covers bounded branch/occupancy recording in admitted contexts
with telemetry authority and entry-ordering obligations satisfied; it does not cover
every function or diagnostic.
Temporary effects score N=3 only for discovered subsystem-wide effects tied to
version retirement. Reference-counted BPF attachment/removal and supported
`struct_ops` replacement alone score N=1; [§3](#3-temporary-kernel-capabilities-with-complete-teardown-added)
distinguishes their existing lifetime guarantees.
Recovery's N=3 requires reconstruction and preserved client progress beyond a
controlled error exit. BPF stack unwinding alone is already supported; its stock
resource restrictions do not establish recovery of damaged Linux state
([§11](#11-function-granular-fault-containment-and-micro-reboot)).

| Rank | Capability | N | F | Product | Main constraint |
|---|---|---:|---:|---:|---|
| 1 | Stateful subsystem upgrade, including layout changes | 5 | 3 | 15 | Semantic migration and complete accessor closure |
| 2 | Application specialization, including data layouts | 4 | 3 | 12 | Valid constants; shared/private accessor closure |
| 3 | Temporary kernel capabilities with complete teardown (added) | 3 | 4 | 12 | Complete effect discovery and cancellation |
| 4 | Per-process implementation versions and private layouts | 3 | 3 | 9 | DynAMOS/K42 precedents; private access and coherent dispatch |
| 5 | Static least write privilege for each function | 4 | 2 | 8 | Stock field-policy precedent; general representation unresolved |
| 6 | Per-application loading/debloating | 2 | 3 | 6 | Sound reachability; enforcement of tenant access |
| 7 | Live regrouping of components without changing authority (added) | 3 | 2 | 6 | Fixed function rights; actual rebuild/drain closure |
| 8 | Instrumented implementation variants on demand | 1 | 5 | 5 | Split Kernel/PartiSan precedents; context and diagnostic history |
| 9 | Profile-guided re-optimization while running | 1 | 4 | 4 | KernInst precedent; strong native PGO/BOLT baseline and break-even |
| 10 | Architecture-portable kernel components | 2 | 2 | 4 | LLVA/CO-RE precedents; target ABI, ordering and KOperations |
| 11 | Function-granular containment and component micro-reboot | 3 | 1 | 3 | Recovery precedents; surviving state and actual instance/client isolation |
| 12 | Replace switching/admission machinery while applications run (added) | 3 | 1 | 3 | Independent handoff; correctness of the safety machinery |
| 13 | Live kernel data-layout diversification (added) | 1 | 2 | 2 | MINIX/SALADS precedents; complete aliases and marginal security benefit |

**Paper recommendation:** state-preserving replacement of a complete Linux
subsystem with a supported layout change, and live application specialization
with measured end-to-end benefit, both exercised in concurrent kernel views.
Per-view implementation/layout evolution must accompany automatic compilation,
stock admission and retirement; a task-entry table alone does not. Complete effect
teardown is the third capability only if the closure has substantive version-owned
effects; otherwise it is part of safe replacement. Static field authority is a foundation once
enforcement works. The [evidence plan](#recommended-paper-story-and-evidence)
separates these claims from narrower demonstrations.

## 1. Stateful subsystem upgrade across Linux versions

**Prior work and delta.** Linux function/data replacement is established:
LUCOS synchronized coexisting old/new IRQ layouts and thirteen accessors through
manual patches/converters and VMM write traps
([VEE 2006, §§4.2, 5.1](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf));
DynAMOS adapted live pipefs with a manual handler and no SMP support
([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Ksplice already generated rebootless Linux security updates from ordinary patches;
persistent-state semantic changes required programmer-supplied update code
([EuroSys 2009, §2](https://pdos.csail.mit.edu/papers/ksplice%3Aeurosys.pdf)).
PROTEOS relocated typed allocations/interior pointers with ambiguity annotations and
an event-loop update model. Its unchanged-caller example shows that moving an operation
between callees can execute it twice despite changed-function quiescence
([ASPLOS 2013, §2.1, Figure 1](https://download.vusec.net/papers/asplos-2013.pdf));
POLUS generated C server patches from changed types/globals/functions, warning about
aliases/void casts requiring source edits or annotations
([ICSE 2007, §4.2](https://ipads.se.sjtu.edu.cn/_media/publications/chen-polus.pdf)).
UpStare reconstructed active C stacks and local data at mapped continuations,
coordinating threads/processes so only new code ran afterward. Its compiler inserted
update points and wrapped blocking I/O. Developers could adjust generated mappings;
the implementation lacked automatic semantic safety analysis, automatic pointer
transformation, and shared-memory/in-transit-data updates
([USENIX ATC 2009, §§1, 3–4](https://www.usenix.org/legacy/event/usenix09/tech/full_papers/makris/makris.pdf));
see [RW1's comparison](live-update.md#upstare--reconstructing-active-stacks).
Active-call transformation and preserving resumable application execution are therefore
established. The proposed extension must preserve the kernel's own waits, queued input
and committed effects within an admitted Linux closure.
K42 supported lazy layout conversion and interface adapters with explicit state transfer
([USENIX ATC 2007](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/));
Bento replaced Rust filesystems using filesystem-defined state transfer
([FAST 2021](https://www.usenix.org/system/files/fast21-miller.pdf)).
BullFrog immediately activates a new logical database schema while migrating records
concurrently and exactly once. Incompatible changes reject subsequent old-schema
queries; stale physical copies are not concurrently usable replicas. This establishes
logical cutover with lazy representation changes, without raw kernel aliases or
running-code retirement
([SIGMOD 2021, §§2–3](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf));
see [RW1's comparison](live-update.md#bullfrog--one-logical-schema-switch-lazy-physical-migration).
Plugsched extracts and live-replaces the complete native Linux scheduler, rebuilding
state and inspecting stacks ([ASPLOS 2023, paper abstract](https://www.sigplan.org/OpenTOC/asplos23-3.html)).
The README describes manually adjusted global boundaries, cautions against arbitrary
changes to structure sizes and field meanings, and recommends reserved fields for additions
([project README, accessed 2026](https://github.com/aliyun/plugsched)).
Whole-subsystem extraction/replacement is therefore established; the proposed delta
requires stock admission and supported migration of changed representations and meanings.
Linux livepatch adds shadow state while retaining parent layouts, and blocking frames
can prevent transition indefinitely ([Linux 6.12, 2024: shadows](https://docs.kernel.org/6.12/livepatch/shadow-vars.html),
[consistency](https://docs.kernel.org/6.12/livepatch/livepatch.html)).
Its pre-patch callbacks can reject an unsafe request; paired cleanup depends on
completed patch stages. An object whose pre-patch callback fails receives no later
patch/unpatch callback, while another successfully prepared object can receive
post-unpatch cleanup if the transition never starts
([Linux 6.12 callback contract](https://docs.kernel.org/6.12/livepatch/callbacks.html)).
Failure refusal and staged cleanup are established mechanisms; they do not by
themselves establish atomic restoration of arbitrary changed subsystem state.
LUO preserves selected resources across kexec through explicit handlers; KHO uses
versioned serialization contracts, not automatic arbitrary-object migration
([Linux documentation, accessed 2026: LUO](https://docs.kernel.org/core-api/liveupdate.html),
[KHO ABI](https://docs.kernel.org/core-api/kho/abi.html)).
The proposed delta is **automatic unchanged-Linux compilation and stock admission
combined with coordinated function/type evolution, live-state preservation and effect
retirement inside the continuing kernel**. Layout coexistence, compiler-discovered
update dependencies and lazy conversion individually have these precedents.
Automatic semantic-transformer generation also has precedents. Targeted Object
Synthesis (TOS) matched old/new Java test-run heap snapshots and synthesized
transformers consistent with those examples; matching required corresponding
objects and update points, not merely changed field types
([OOPSLA 2012, §§2.3–2.5, 4](https://www.cs.umd.edu/~mwh/papers/tos.pdf)).
AOTES synthesized an equivalent object-method history from Java bytecode and live
state, replaying matched new-version methods under assumptions about unchanged
object roles and supported native calls
([ECOOP 2018, §§2, 6](https://drops.dagstuhl.de/storage/00lipics/lipics-vol109-ecoop2018/LIPIcs.ECOOP.2018.19/LIPIcs.ECOOP.2018.19.pdf)).
The proposed contribution therefore requires a supported Linux migration domain and
its correctness argument, beyond producing conversion code automatically.

**Needs.** Semantic migration preconditions, complete live-object/alias discovery and
all accessors, inlined owners, callbacks, continuations and containing/stride/copy
dependencies. BTF field matching cannot preserve changed meanings. Preserve locks,
references, identity and committed operation progress. Include unchanged callers spanning
changed callees; preserve source operation order and multiplicity, not just callee stacks.
Reaching a certified transferable boundary is a separate progress obligation from
correctly migrating its saved state. An active segment may await work that closing
affected entry prevents; bounded verifier execution of individual steps supplies no
bound on that dependency or on scheduling. Keep the old graph valid during drain,
and support pre-commit cancellation that restores admission and preserves accepted
input/progress when transfer cannot complete. State any claimed latency bound's
scheduling, lock-holder and external-event assumptions
([switching preservation](../../../archive/history/idioms/switching-preservation.md#transition-system)).
Elapsed-time-aware syscall restart is already a Linux capability: `restart_syscall`
adjusts supported waits after stop/continue, including stopped time
([Linux man-pages 6.19](https://man7.org/linux/man-pages/man2/restart_syscall.2.html)).
Linux 6.12 poll converts a finite interval to an absolute end time, sleeps in
absolute mode and stores that end time in its restart block
([poll implementation](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/select.c)).
The replacement obligation is to preserve the source wait's clock, expiry,
restart state and signal disposition across code/layout transfer. Recreating the
original relative interval after every transfer would extend an existing request.
Update parking must not manufacture a user-visible signal or `EINTR`. Conversely,
a real signal must retain its source-defined effect: `clock_nanosleep` returns
`EINTR` for a signal handler even with `SA_RESTART`; an absolute sleep can be retried
with the same target time
([sleep contract](https://man7.org/linux/man-pages/man2/clock_nanosleep.2.html)).
These contracts are comparison evidence, not permission to use native restart
machinery as the compiled runtime's handoff implementation. Transfer must preserve
the source continuation; it must not impose one generic restart rule on every wait.
Frame absence needs complete accounting of runnable/suspended continuations and
interrupt execution. Linux's livepatch stack contract reports all relevant return
targets or rejects the trace; dynamic eBPF code and interrupt/trampoline states can
require special handling
([Linux 6.12 reliable stacktrace, §§2–4](https://docs.kernel.org/6.12/livepatch/reliable-stacktrace.html)).
A best-effort empty trace cannot justify retirement. This comparison does not make
native livepatch or a new unwinder a product mechanism; the compiled runtime must
establish its own complete execution-state accounting within the allowed substrate.
AOTES's constructor/setter example gives identical old state but different required
new state
([ECOOP 2018, §7.1.1](https://drops.dagstuhl.de/storage/00lipics/lipics-vol109-ecoop2018/LIPIcs.ECOOP.2018.19/LIPIcs.ECOOP.2018.19.pdf)).
eBPFOS must prove its chosen abstract-state migration valid for every history
consistent with available state, or reject.
Example fitting cannot establish it; the ledger need not retain distinguishing
history. Inferred method replay must not repeat kernel I/O or registrations.
Include allocation/free sites,
cache sizes, alignment, constructors and usercopy regions in the layout dependency set.
Internal export/signature changes need coordinated caller/ops-table updates or rejection;
BTF prototype matching supplies no semantic adapter. Preserve application-visible ABIs.
Include accessors outside compiled kernel C. io_uring exposes mmap-backed SQ/CQ
storage and setup-time offsets that userspace retains; applications publish/consume
entries through shared-memory ordering. SQPOLL can service submissions without a
submission syscall while active, with a syscall needed to wake an idle thread
([liburing interface](https://man7.org/linux/man-pages/man7/io_uring.7.html),
[SQPOLL lifecycle](https://man7.org/linux/man-pages/man7/io_uring_sqpoll.7.html),
[Linux 6.12 UAPI offsets](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/uapi/linux/io_uring.h)).
Consequently, closing syscall entries does not freeze that memory, and rebuilding
all kernel accessors does not rebuild the application's cached accesses. Preserve
existing mappings' observable representation, offsets and protocol while evolving
private implementation state; an incompatible public relayout requires an explicit
application-cooperation/versioned-interface contract. It cannot substantiate the
unchanged-application claim. Stable-source migration premises must exclude external
writers or cover their allowed concurrent mutations. These are inferences from the
interface, not a proposal for a new runtime interposition mechanism.
Mappings survive descriptor close and retain their attributes across `fork`
([mmap contract](https://man7.org/linux/man-pages/man2/mmap.2.html)); therefore a
descriptor/task census alone cannot establish mapped backing retirement. This
memory-lifetime fact does not guarantee service continuation after an io_uring close.
Slab frees use the originating cache; constructors run at page population, not each reuse
([Linux 6.12 memory API, 2024](https://docs.kernel.org/6.12/core-api/mm-api.html)).
`SLAB_TYPESAFE_BY_RCU` protects backing pages while allowing immediate object reuse:
preserve reference/identity validation and lock initialization
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/include/linux/slab.h)).
Pipe writers retain advanced iterators/positive byte counts across waits; readers can
clean empty buffers and wake writers before returning bytes
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c)).
Preserve this committed prefix at restart, including work beyond byte delivery.
Lazy conversion requires exactly-once alias handling and resources compatible with
non-sleepable/infallible access; untouched objects retain conversion code.
Any later tagged lazy representation must still expose one logical version to admitted
accessors. Migration units must cover related objects needed to preserve invariants;
one object per conversion is not automatically sufficient. A failed first-access
conversion must preserve a valid published state or use a defined failure contract.
Cornucopia Reloaded quarantines freed addresses and explicitly handles kernel-hoarded
user pointers/saved registers
([ASPLOS 2024, §§2.2, 4.4](https://www.cl.cam.ac.uk/research/security/ctsrd/pdfs/202404asplos-cornucopia-reloaded.pdf)).
eBPFOS likewise needs complete escaped-alias and storage-reuse reasoning; frame
drain alone does not retire data references.
Specify failure atomicity across the complete update set. The current migration
argument checks reverse representability before any target write, but covers one
disjoint, unpublished destination under stable-source premises
([migration values](../../../archive/history/idioms/migration-values.md#integer-widening-and-reverse-representability)).
A later object's failure must not expose earlier conversions or leave foreign
registrations bound to discarded storage. Keep prepared destinations unpublished
and old state valid, or justify restoration of each actual mutation and acquisition;
a successful object-local check supplies neither cross-object publication atomicity
nor an infallible cleanup path. Restore the quiescent old state after drain, preserving
old work completed during close/drain and queued arrivals, rather than an earlier
snapshot. If an effect cannot be undone or handed off, reject that update before
performing it; §3's acquisition/release census alone does not establish this property.
The proposed pipe revision replaces `wait` with `rd_wait`/`wr_wait`, uses exclusive
reader/writer waits, and changes pipe, splice and coredump accessors; poll registration
selects queues by file mode ([Linux patch, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
The one-to-two migration must preserve wait/poll intent and restart continuations;
reject a split whose routing generic lowering cannot establish.
In Linux 5.5, both pipe read and write use the common `wait_event_interruptible`
path. Its entry initializer stores the task pointer and `autoremove_wake_function`;
`wait_queue_entry` contains flags, a private pointer, a callback and list links,
without an explicit read/write role
([pipe source](https://github.com/torvalds/linux/blob/v5.5/fs/pipe.c),
[wait initializer](https://github.com/torvalds/linux/blob/v5.5/kernel/sched/wait.c),
[entry and wait macros](https://github.com/torvalds/linux/blob/v5.5/include/linux/wait.h)).
Thus callback/type matching alone cannot establish the routing relation. Recover
intent from the supported captured continuation and registration owner, including
file mode for poll; reject an unsupported owner rather than guess from queue occupancy.
The new `pipe_wait` registers two distinct entries, one on each queue
([Linux patch, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
One old registration can therefore require two new ones with corresponding cleanup.
Reconstruct registrations under the new source protocol, including exclusive-wait
flags and wake-next obligations; copying old list links/flags is not that conversion.

**Benefit.** Maintenance without losing descriptors, queued data or client progress.
Ksplice applied **56/64** significant x86-32 security patches from May 2005–May 2008
without new programmer code; the remaining eight needed custom code, averaging
**17 lines per patch**. This historical set establishes rebootless repair as prior work
([EuroSys 2009](https://pdos.csail.mit.edu/papers/ksplice%3Aeurosys.pdf)).
Bento reported **about 15 ms** filesystem unavailability when adding provenance
([FAST 2021, §5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
KUP preserved **32 GB** memcached state across Linux **3.17-rc7→4.1** with **3 s**
whole-kernel checkpoint/restart downtime
([USENIX ATC 2016](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)).
DynAMOS's same-capacity pipe adaptation cost **3.23%**
([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
UpStare's best instrumented KissFFT configuration cost **38.2%** runtime and
**260 KB / 53.7%** resident-memory overhead on a **1.3 GHz Pentium M**. This compared
instrumented GCC 3.4 with the best native compiler configuration, GCC 4.1;
the workload performed no update. It measures update-readiness cost, not migration
pause or expected eBPFOS overhead
([USENIX ATC 2009, §5.1/Figure 7](https://www.usenix.org/legacy/event/usenix09/tech/full_papers/makris/makris.pdf)).
K42's queue-restructuring file-sync update used **53 lines of state-transfer code**:
**241 ms module loading**, **7 ms factory conversion**, then **487 µs** to mark
instances for lazy conversion. **170 objects** converted during the subsequent ReAIM
run; these phases are not a single pause bound. Tests used dual 2 GHz G5/512 MB
([USENIX ATC 2007, §§5–5.2](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)).
PROTEOS added **10 bytes per allocation**, averaging **18%** metadata/state and **35%**
overall footprint overhead across its MINIX-derived OS processes. Instrumented allocator
microbenchmarks reported **2.30× median malloc time** and **1.06× maximum munmap time**
over tested sizes, using 10,000 repeated operations on a 12-core 1.3 GHz Opteron/4 GB.
Update time grew approximately linearly with state bytes, dominated by transfer/checking
([ASPLOS 2013, §§6–6.4, Table 2/Figure 7](https://download.vusec.net/papers/asplos-2013.pdf)).
These workloads predict no eBPFOS latency or slab cost.
Report failed-attempt preparation, cleanup latency, retained storage and subsequent
old-version progress as well as successful pauses. Linux's callback contract gives
no numeric bound on compensation or state restoration; fast failure detection alone
does not establish fast service recovery.
For externally mapped interfaces, separately charge any representation adapter,
copying or supported coordination needed to preserve the public protocol. The cited
io_uring contracts provide no live-migration overhead or pause bound.
Likewise, preserved expiry is a correctness property, not a real-time guarantee.
Report deadline overrun separately from migration pause and admission latency.
BullFrog's PostgreSQL 11/TPC-C table split migrated **1.5 million customer records**:
the eager comparator blocked affected requests for **about 80 s**, while lazy migration
maintained throughput at **450 transactions/s** using spare capacity. At the maximum
**700 transactions/s**, lazy migration also fell behind. Tests used eight-core
2.5 GHz Core i7/16 GB, with ten-run throughput means
([SIGMOD 2021, §§4–4.1](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
These are database measurements, not kernel pause estimates; low-load throughput
alone cannot establish negligible migration work or tail latency.
AOTES passed **51/61 tests across 21 changed classes** in four Apache projects,
measuring test cases, not patches. Selection excluded unsupported native calls and
known information-deficient updates; tests were augmented. The setup was 3.4 GHz
Core i7/20 GB, Windows 10, JDK 1.8.0_65/Javelus
([ECOOP 2018, §7.1, Table 3](https://drops.dagstuhl.de/storage/00lipics/lipics-vol109-ecoop2018/LIPIcs.ECOOP.2018.19/LIPIcs.ECOOP.2018.19.pdf)).
This supports feasibility of some inferred conversions, not a kernel safety or
latency guarantee.
The proposed pipe patch reported **14.62→1.70 s** elapsed time and **11.25→1.21 million
context switches** for a 64-process, million-token test; hardware was unspecified
([Linux commit report, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
This motivates an update; it measures neither BusyBox throughput nor live switching.

**Demonstration.** Admit actual revisions spanning the pipe wait-queue split
`0ddad21d3e99` ([Linux commit, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
Start eager: retain wrapped/partial/cold pipes, aliases, mode-specific poll registrations,
an empty-pipe reader, a writer blocked after a positive prefix, and an admitted FIFO-open
wait spanning both queues. Exercise exclusive handoff with multiple waiters and every
configured changed accessor, including enabled splice/coredump. Retire old code before
supplying data/space; compare bytes, wakeups, errors and progress with separate native
oracles. Run the native token benchmark separately from switching.
Compare ordinary return-based draining with transferable-wait capture while keeping
the peer silent; returning early or discarding the blocked request is not equivalent.
Request an update between transferable boundaries and, where the admitted source
permits it, while progress needs a peer entry that would be closed. If that state cannot
be transferred, exercise pre-commit cancellation and verify subsequent old-version
progress without duplicated bytes, missing wakeups or changed errors. Report request
to boundary/drain time separately from migration/publication pause and reclamation;
stalled/cancelled attempts belong in the result, rather than only successful switches.
Prepare multiple populated pipes and their retained observers, then fail a late
allocation or registration preparation after an earlier destination is initialized.
Before reopening entries, verify that no candidate accessor/foreign queue link became
visible and that cleanup preserved each object's current old bytes, references and
owed notifications. Separately let old segments finish during close/drain and deliver
queued input while entries are closed; both must survive abort after preparation.
Resume ordinary calls through the old graph, then retry successfully. Report the
failure stage and cleanup work.
Once the timed-poll caller, timekeeping and relevant signal/restart closure are
admitted, retain an empty pipe with a live writer and a finite poll expiry. Switch
before expiry, let expiry pass during parking/preparation, and abort after that
expiry in a separate run. Verify that resumed processing uses the saved end time;
repeat several switches to expose renewed-relative-timeout errors. Include zero
and infinite waits, readiness delivered during parking, and separate genuine signal
delivery. Compare source-permitted results and progress with matched native runs,
recording submission, original expiry, publication/abort and return times. Poll's
clock rounding and scheduling delays permit overrun
([poll contract](https://man7.org/linux/man-pages/man2/poll.2.html)); exact timestamp
equality is not the oracle. On the minimal kernel, test stop/continue separately from
internal replacement and test the supported sleep API's actual signal disposition.
This expands the pipe integration closure; an untimed pipe-read switch or a harness
timer does not establish preservation of a Linux timed syscall.
Keep a migration-generator diagnostic with a later unrepresentable reverse field
separate from this actual-revision experiment: object-local guard ordering is not
evidence of the runtime's domain-wide abort behavior.
Abort partway through migration, verify restored aliases/layouts, then reverse-update
after committed new work. Exercise admitted signals, final-reader close and epoll
relocation, including [§6's persistent foreign observers](#6-different-subsystem-versions-and-private-layouts-per-process-or-tenant);
allocation/free/address reuse must preserve cache ownership and native
lifetime accounting. RCU identity tests apply only to closures using that idiom.
Vary object count, retained bytes and alias count independently, including cold objects;
report discovery, preparation, pause, wait/retirement, peak memory and unrelated stalls.
Measure allocation/free cost with tracking enabled and no update running. Repeat
updates after all obsolete holders are released to measure residual growth; legitimate
retained-view memory is a separate result.
Use §6's controls for per-view upgrades; retain BusyBox processes/descriptors on the
minimal kernel. Identify actual revision differences and unsupported authority,
semantic-migration or export changes; one supported pair does not establish arbitrary
release compatibility. Field reordering alone is not a release upgrade. Later lazy tests add
cold-object conversion and allocation failure, separating pause from completion.
Sweep offered work from spare capacity through saturation, measuring latency from
request submission and backlog recovery after the switch. In later lazy experiments,
vary the hot-object fraction and concurrent accesses to the same object; verify one
logical conversion despite aliases and retries. Retain cold pipes untouched, then
compare demand-only conversion with supported background completion and final close.
Record logical publication, physical conversion and code/data reclamation as separate
events. Cold objects may legitimately retain migration code; do not report publication
as complete retirement or background conversion as free work.
Document changed containing sizes/offsets and allocation dependencies; consuming
reserved fields alone does not demonstrate that representation change.
State the wait-queue relation and waiter-routing information. Cover an empty reader,
a full-pipe writer and a FIFO-partner wait on separate objects with the same generic
wake callback. Preserve the operation identity and completed prefix while rebuilding
their different registration sets. Include read-only, write-only and read/write poll
owners; report the rebuilt registrations and cleanup after signal, close and abort.
Deliberately omit the continuation/owner information in a compiler diagnostic with
nonempty registrations whose roles remain unresolved; require unsupported migration
rather than callback-based routing. A supported mapping
must also preserve a wakeup arriving during detachment/re-registration and the new
exclusive handoff's progress; a migration with no blocked registrations is a separate,
weaker control.
Add a compiler diagnostic rejecting two indistinguishable histories requiring
different new state. Keep it separate from the actual Linux-revision KVM switch;
test-corpus success is not the migration argument.
Optional repair: Dirty Pipe fix `9d2231c5d74e` adds `pipe_buffer.flags` initialization
in `copy_page_to_iter_pipe`/`push_pipe`
([Linux patch, 2022](https://github.com/torvalds/linux/commit/9d2231c5d74e13b2a0546fee6737ee4446017903.patch)).
Admit both complete closures under fixed rights or report unsupported repair. Test
retained buffers and every affected view against native file/pipe bytes/permissions;
future initialization or task-view switching alone does not establish remediation.
Pre-fix rejection is prevention; prior read-only file corruption needs separate recovery
([discoverer's report, 2022](https://dirtypipe.cm4all.com/)).
The first pipe descriptor/wait-queue experiment does not establish mmap-compatible
replacement. After admitting the io_uring/MM/SQPOLL closure, add a separate interface
test: retain setup-time mappings and cached offsets, exchange ordinary NOP requests
with unique `user_data` values, and replace private implementation code/state while
preserving the ring format. Compare results and one completion per ordinary NOP with
the separate native oracle; do not require completion order
([request/completion contract](https://man7.org/linux/man-pages/man7/io_uring.7.html)).
Cover active polling and idle/wakeup phases, and continue publishing submissions
while affected kernel execution is parked, respecting ring capacity. Accepted work
and userspace-consumed completions must survive publication and pre-commit abort;
the updater cannot infer a stable ring from absence of syscall frames. Where the
admitted process/MM closure supports it, retain a fork-inherited mapping with one
coordinated producer/consumer and test backing lifetime after descriptor close,
without assuming the closed ring continues processing. Reject an incompatible
public-ring layout before publication. This later test establishes preservation
of an existing shared ABI; it does not demonstrate transparent relayout of that ABI.

## 2. Specialize kernel paths and data for one application

**Prior work and delta.** Synthesis generated object-specific routines and proposed layer fusion
([Computing Systems 1988](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf));
Tempo partially evaluated OS code
([ACM TOCS 2001](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Its analyses already propagated aliases, side effects and partially static structures;
compile-time templates supported runtime specialization
([ACM Computing Surveys 1998](https://imagine.enpc.fr/~marletr/LaBRI/papers/SOPE98-Consel-et-al-2.pdf)).
Sun RPC specialization eliminated encoding dispatch, statically determined buffer-space
checks and known return-status tests while retaining dynamic data copying and reply
validation. These reductions are prior capabilities, beyond scalar constant folding
([ICDCS 1998, §§3–4](https://faculty.cc.gatech.edu/~calton/publications/dcs-98.pdf));
see [RW2's comparison](extensibility-and-specialization.md#tempo-and-partial-evaluation-of-os-code).
Synthetix manually specialized HP-UX 9.04 reads per process/file. Guards on
`dup`, `fork`, descriptor passing and other invalidators restored generic code,
draining the active reader before rebinding. Its protocol assumed non-aborting
kernel calls, one thread per process and at most one specialized activation;
blocked I/O could delay replugging, with resumable replacement unimplemented
([SOSP 1995, §§3–4.4](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
Linux TCP/IP already supported live constants through specialized token-based calls,
rejecting certain socket-option changes
([LCN 2004, §§II–III](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
Pistachio reordered kernel fields offline ([MIKES 2007](https://os.itec.kit.edu/729.php));
PacketMill reordered FastClick metadata ([ASPLOS 2021](https://packetmill.github.io/docs/packetmill-asplos21.pdf)).
On-the-fly structure splitting already optimized heap layouts at runtime,
using page-protection address checks; its study focused on single-threaded programs
([ACM TACO 2012, authors' institutional abstract](https://experts.umn.edu/en/publications/on-the-fly-structure-splitting-for-heap-objects/)).
Layout auditing selected object-placement orders online in IBM J9 through copying
garbage collection, adapting to workload phases. That changes placement rather than
Linux structure field layouts ([ECOOP 2008, §§2, 5](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)).
RebaseDL's LLVM analysis identifies region-local splitting, reordering and packing
opportunities using data reuse. Its transformation copies selected data into a new
representation before the region and copies modified fields back on exit.
Transformation generation remained future work; the evaluation manually transformed
selected candidates. Candidate discovery and local layout optimization are therefore
precedents, distinct from automatic generation and persistent Linux object evolution
([CC 2024, reproduced in the author's 2025 thesis, §§3.2–3.4](https://webdocs.cs.ualberta.ca/~amaral/thesis/CaioRohwedderPhD.pdf)).
Morpheus reverified specialized eBPF IR and selected table representations; mutable-map
guards did not protect downstream constant propagation/dead-code elimination, so those
passes were suppressed ([ASPLOS 2022, §4.3](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Unikraft composes application-specific images
([EuroSys 2021](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf)).
Wayfinder automatically searches compile-, boot- and run-time OS configurations using
benchmark feedback; configuration search alone does not establish live generated
layout/accessor evolution ([EuroSys 2026](https://arxiv.org/pdf/2603.23425)).
Xkernel tunes unchanged native Linux constants over dependent-work spans
([OSDI 2026](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf)).
AnyCall aggregates syscalls and intervening application logic in eBPF; automatic
application transformation was future work. It introduces a program type, invocation
syscall and helpers for pinned user regions; this is not evidence of unchanged-stock
admission of complete Linux implementations
([PLOS 2021, §§3–4, 6](https://arxiv.org/pdf/2201.13160)).
FlexSC batches independent calls through shared request pages and an interposed
M-on-N threading library, preserving application binaries
([OSDI 2010, §4.2](https://www.usenix.org/events/osdi10/tech/full_papers/Soares.pdf)).
The proposed delta is **live admitted Linux implementation specialization with persistent
layout/accessor evolution and retirement**, preserving ordinary application calls and
valid future operations. Constants, fusion and runtime data-structure specialization
individually have precedents.
The stronger claim must preserve the configured Linux interface: rejecting an
otherwise supported option to keep a specialization valid is a restricted-interface
result, as in the TCP/IP precedent, rather than transparent application specialization.

**Needs.** Generic LLVM partial evaluation, elimination, fusion and relayout plus
semantic validation. Profiles are not invariants. Cover every invalidating mutator/alias,
preserve synchronization, and revalidate unguarded dependencies before publication.
Dependent specialized execution must quiesce before the invalidator's visible effect;
merely scheduling recompilation leaves an unsafe interval. View privacy does not
establish single-reader/writer execution or justify removing locks.
Classify each constant as an invocation argument, a protected object invariant or
a mutable dependency with a coordinated invalidation path. A fixed argument length
or pointer address does not fix pointed-to contents, accessibility or fault outcomes.
Constant propagation through user memory needs a source-valid captured value or
actual exclusion of all writers for its use interval, including aliases outside the
specialized task. An extra whole-buffer snapshot can change the source's observation
timing; it is not a free correctness repair. Pinning uses page lifetime/reference
tracking and explicitly supports writing the pinned data; it does not establish
immutable contents
([Linux 6.12 pin_user_pages, basic description and case 5](https://docs.kernel.org/6.12/core-api/pin_user_pages.html)).
This is an inference from the API contract, not a new protection mechanism.
Known bounds alone cannot remove user-access faults: raw user copies return uncopied
bytes; `copy_from_user` zero-pads a short copy's tail, whereas the `__copy_from_user`
variants do not. Preserve the actual source helper's checks, return and padding
semantics, including faulting paths
([Linux 6.12 uaccess source](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/linux/uaccess.h)).
Retain generic accesses when an application constant has no sufficient validity
argument; neither profiles nor stock memory-safety admission supply that argument.
Apply §1's external-accessor boundary to relayout: a view-private kernel object can
still expose shared memory to native application code. Keep that public representation
compatible and specialize supported private fields/accessors behind it; view binding
does not turn mapped ring contents into immutable application constants.
For example, packet
mode is not fixed by pipe creation: Linux permits changing `O_DIRECT` with `fcntl`
since 4.5. Packet reads with undersized buffers discard the unread remainder
([Linux man-pages 6.19, pipe(2)](https://man7.org/linux/man-pages/man2/pipe.2.html)).
Existing buffers retain packet flags independently of the file's current mode
([Linux 6.12 pipe source](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c)).
Thus a new generic implementation must recover the meaning of retained data;
changing a mode constant alone does not justify dropping historical buffer state.
Capacity is mutable too: `F_SETPIPE_SZ` may round the requested size upward,
returns the actual capacity, and can fail with `EBUSY` or `EPERM`. Nominal capacity
does not guarantee the same writable byte count for every write pattern
([Linux man-pages 6.19, F_SETPIPE_SZ](https://man7.org/linux/man-pages/man2/F_SETPIPE_SZ.2const.html)).
Preserve successful changes and ordinary errors through fallback; report any
operation restriction as a limitation of the specialization domain.
Cover mutable initializer/update/registration targets in rebinding. Linux static calls
use mutable direct branches; NULL/return-zero targets still evaluate arguments
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/include/linux/static_call.h)).
Preserve those side effects/returns. Fallback must be admitted compiled code; removed
fields must be unnecessary for every permitted operation or reconstructable.
Reconstruction must also preserve resource and effect semantics. A pipe descriptor
contains a page, offset/length, operations, flags and operations-owned private data;
its hooks govern confirmation, release, reference acquisition and ownership transfer
([Linux 6.12 pipe types](https://github.com/torvalds/linux/blob/v6.12/include/linux/pipe_fs_i.h)).
Whole-buffer pipe-to-pipe splice moves the descriptor and clears the source's ops;
partial splice and `tee(2)` acquire another reference and clear gift/merge flags on
the destination. Page-cache confirmation can return `ENODATA` or `EIO`
([Linux 6.12 splice source](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/splice.c)).
Consequently, equal unread bytes do not establish interchangeable buffer states.
Relayout must preserve these relations across every retained buffer and shared page;
flattening payload bytes cannot silently discard ownership, validation or release
behavior. Reconstructable metadata alone is insufficient if fallback needs a new
fallible allocation or a sleep forbidden in the calling context. Establish a
source-valid relation for the added failure, blocking and visible-effect behavior;
otherwise retain the generic resources/representation. Inline payload storage or
page elimination is a further compiler transformation requiring that argument,
not a demonstrated consequence of reordering structure fields.
Apply the shared/private access and interleaving rules above; exclude fixed
user/device/storage formats. Intra-invocation fusion removes internal overhead;
cross-syscall aggregation additionally needs application/interposition support preserving
intermediate returns, errors, signals, user-memory observations and required copies.
Internal fusion alone cannot eliminate ordinary application syscall entries. For pipes,
preserve each original write's atomicity and nonblocking result: Linux's `PIPE_BUF` is
**4,096 bytes**, and nonblocking writes at or below it succeed completely or return
`EAGAIN` when insufficient space remains. Combining two small writes into one larger
write can change this contract and permit interleaving
([Linux man-pages 6.19, 2026, pipe(7)](https://man7.org/linux/man-pages/man7/pipe.7.html)).
Fusion must retain each original function's write authority, including after inlining;
component membership does not enlarge it.
Optimize alignment/sharing too: padding can increase memory/TLB cost
([Linux 6.12 false-sharing guide, 2024](https://docs.kernel.org/6.12/kernel-hacking/false-sharing.html)).
Measure allocation buckets as well as `sizeof`: Linux rounds general-purpose allocations
to size classes, so fewer logical bytes need not reduce resident memory
([Linux 6.12 memory API, 2024](https://docs.kernel.org/6.12/core-api/mm-api.html)).
Distinguish an optimizer finding a candidate from generating and validating its
replacement. For temporary packing, establish that copying into/out of scratch
preserves synchronization and observations by other accessors throughout the region;
end-state equality alone is insufficient. For persistent relayout, additionally
preserve aliases, effects and future operations after return. Neither a local alias
analysis nor a manually rewritten benchmark supplies that migration argument.

**Benefit.** Less work or footprint, if savings amortize preparation. Synthetix's
warm-buffer/hot-data-cache, page-aligned read test reduced **1-byte cost
3,540→979 cycles (3.61×)** and **8 KiB cost 7,039→5,220 cycles (26%)**.
Open without inode traversal increased **5,227→5,582 cycles**; tests used dual 96 MHz PA7100/128 MB
in single-user mode. These read-path costs do not include open/close or predict
BusyBox performance
([SOSP 1995, §§4.1–4.2, Table 3](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
Tempo's integer-array RPC experiment reported client marshaling **3.75×** faster
on Sun IPX/SunOS and **3.3×** on PC/Linux, versus round-trip RPC gains of
**1.55×/1.35×**, respectively. Means used **10,000 iterations**, GCC 2.7.2 `-O2`,
SunOS 4.1.4/32 MB/100 Mbit/s ATM or 166 MHz Pentium/Linux/96 MB/Fast Ethernet.
Copying remained; fully unrolled SunOS client binaries grew **20,004→111,348 bytes**
at a 2,000-integer array. This illustrates both end-to-end dilution and code expansion,
rather than predicting BusyBox gains or smaller kernels
([ICDCS 1998, §5, Figure 7/Table 1](https://faculty.cc.gatech.edu/~calton/publications/dcs-98.pdf)).
The TCP/IP prototype reported **about 13% UDP throughput improvement** for “1Kb” packets,
**up to 20× smaller code**, and **285 ms warm/685 ms cold preparation** on
Linux 2.4.20/700 MHz Pentium III
([LCN 2004, §IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
Pistachio cut IPC cost **21–25 cycles**, reducing destination-object cache lines
**3→2** on a 450 MHz Pentium III/32-byte-line test that flushed caches at IPC entry;
this was neither warm-cache speedup nor live migration
([MIKES 2007, §V](https://os.itec.kit.edu/729.php)).
PacketMill gained **up to 6.8%** from LTO plus reordering, one third from reordering,
on a single-core 3 GHz Xeon Gold 6140/DPDK campus-trace test
([ASPLOS 2021, §4.1](https://packetmill.github.io/docs/packetmill-asplos21.pdf)).
J9 layout auditing reported **0–0.5% average slowdown versus the best fixed layout**
across 20 Java benchmarks on each of four Linux platforms; its worst case was **4.3%**.
Runs used nine JVM invocations, heaps four times minimum, 3.2 GHz Pentium 4 or
2 GHz Opteron 270 processors; insignificant differences were reported as zero.
A separate `db→mtrt→db` experiment on the two-processor AMD platform/44.8 MB heap
took **15–125 s** to settle with decay 0.9/0.95
([ECOOP 2008, §§6–7.3, Table 3/Figure 4](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)).
RebaseDL improved SPEC 2000 `179.art`'s `match`/`trainmatch` regions **1.24×/1.34×**,
but the entire benchmark only **1.04×**. Tests used locked 2.6 GHz AMD Opteron
6308/64 GiB, Ubuntu 20.04.6/Linux 5.4, LLVM 16 `-O3 -march=native -flto`
with loop unrolling disabled and 20-run region means. Many other transformed
regions slowed down when actual reuse was low; `502.gcc_r`'s short `ira_init`
region reached **0.926×**. These are manually transformed userspace-region results,
not live-layout or BusyBox gains
([CC 2024, author's thesis §§3.4.1–3.4.4, Tables 3.1/3.4](https://webdocs.cs.ualberta.ca/~amaral/thesis/CaioRohwedderPhD.pdf)).
Wayfinder's configuration search raised Nginx **15,731→19,593 req/s (1.24×)** over
default Lupine Linux, using wrk on Linux 4.19/dual 2.7 GHz Xeon E5-2697 v2/128 GB,
16-core Nginx restricted to one NUMA node, hyperthreading/ASLR disabled.
SQLite saw no gain. The 250-iteration
searches took **3.5–5.2 h** across applications
([EuroSys 2026, §§4–4.1, Table 2](https://arxiv.org/pdf/2603.23425)).
Xkernel gained **1.2×** on RocksDB multiread-random by tuning request count 32→1,
with a 32 GB dataset/io_uring Direct I/O/NVMe
([OSDI 2026, §2.1](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf)).
AnyCall's magic-value file-search tool, with checking logic moved into eBPF, was
**24% faster** than its fastest
traditional-syscall variant on Linux 5.11/1.8 GHz Core i5-6260U with KPTI enabled,
including userspace directory traversal/input processing. That is an application-logic
aggregation result, not unchanged-BusyBox kernel specialization
([PLOS 2021, §5.3](https://arxiv.org/pdf/2201.13160)).
In the same setup, AnyCall's getpid microbenchmark needed **about 25,500 calls** to
amortize **22.34 ms preparation/loading**
([PLOS 2021, §5.1](https://arxiv.org/pdf/2201.13160)).
FlexSC's unchanged Apache 2.2.15 binary gained **up to 86% throughput on one core**
and **up to 116% with multicore execution**, versus Linux 2.6.33/NPTL. Maximum
server threads differed: **200 baseline/1,000 FlexSC**. Five-run means used a
four-core 2.3 GHz Nehalem Core i7 with hyperthreading/TurboBoost disabled and remote
ApacheBench clients. These are batching/thread-interposition gains, not generated
kernel-body or live-layout gains
([OSDI 2010, §5, §5.2, Table 3](https://www.usenix.org/events/osdi10/tech/full_papers/Soares.pdf)).
No live-layout gain is established for eBPFOS.
Report gains over the admitted application's full supported operation set, including
invalidation and reconstructed-state costs. A smaller interface or a fixed capacity
is a separate control, not evidence of savings from transparent live specialization.
Separate descriptor allocation from unique payload pages and owned/shared references.
Charge retained generic resources, fallback materialization and extra copies; smaller
metadata alone does not establish fewer payload pages or lower total memory use.

**Demonstration.** Separate constant-only, feature-removal, fusion and relayout variants
of the admitted pipe closure. Mix sizes/options, competing writers, faults and waits;
compare fixed generic/optimized/live-switched eBPF with matched native minimal
Kconfig, privilege, LTO/PGO and each layout. Include native boot/run-parameter search
with matched search/preparation budgets and required semantics/security settings fixed
([EuroSys 2026, §3.5](https://arxiv.org/pdf/2603.23425)). Include native capacity tuning:
`F_SETPIPE_SZ` already relocates occupied ring descriptors without changing their type
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c)).
Change assumptions during preparation; discard/rebuild invalid unguarded candidates.
At the first closure milestone, distinguish specializing a scalar length from any
claim about pointed-to data or faults; kernel-resident driver buffers cannot establish
userspace-access preservation. On the minimal kernel, add an admitted syscall
exerciser with stable lengths but changed payloads, a separately writable mapping
alias, and buffers crossing from accessible into inaccessible pages. Exercise faults
before progress and after earlier successful work, including a switch across a wait.
Compare source-permitted return values, queued bytes and user-buffer modifications
with the separate native oracle; do not impose an atomic snapshot on racing copies.
Report the added user-access/MM closure and unsupported fault/alias cases. Compare
code-only length specialization with any supported copy-elimination variant, charging
snapshot/protection/pinning costs and retained generic error paths. Record generated
code size and actual copy bytes as well as elapsed time; changing the copy contract
is a separate interface experiment.
Use admitted flag/size mutators through a duplicated descriptor in the default view.
Queue a packet, coordinate fallback before clearing packet mode, then read with a
smaller buffer; also enable packet mode while stream data remains buffered. Compare retained bytes,
discard behavior and per-call returns with native Linux rather than inferring them
from the current file flag. Grow and shrink a wrapped occupied ring during preparation,
including rounded sizes and unsuccessful requests. Check that a failed mutator leaves
valid semantics, without requiring the optimizer to retain the same representation.
On the minimal kernel, a syscall exerciser can cover these cold paths alongside the
unchanged BusyBox pipeline; label that exerciser separately from BusyBox coverage.
Report the expanded flag/size mutator and accessor closure needed for this evidence.
Measure fallback pause, reconstruction bytes, retained generic code and repeated
invalidation cost. If the closure cannot support these operations, retain the generic
representation or narrow the claim explicitly.
For exclusive-access specialization, add `dup`/`fork` aliases while reads/writes
block and while publication runs. Linux pipe reader/writer counts do not count
tasks or duplicated descriptors: fd duplication retains the same file object
([Linux 6.12 source, 2024: pipes](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c),
[fd duplication](https://github.com/torvalds/linux/blob/v6.12/fs/file.c)).
Confirm retirement before newly permitted concurrent access, with no wait on an
old call that needs the invalidator to make progress. If this dependency cannot
be resolved, retain generic synchronization and report unsupported specialization.
Test cold operations needing removed state, wrapped arrays and size/stride-only users.
For the first relayout, reorder or split descriptor fields while preserving page/ops
semantics, with a matched native relayout; this demonstrates live metadata evolution,
without establishing payload compaction. Once the complete configured splice/tee
closure is admitted, exercise whole-buffer movement, partial sharing and `tee(2)`;
retain a destination while migrating its source, then vary close order. Compare
returns, byte progress, reference acquisition/release and surviving buffer operations
with native Linux. Test equal unread byte counts represented by packed anonymous
buffers versus multiple short shared/nonmergeable buffers, including wraparound.
Measure occupied slots, descriptor bytes, unique backing pages and shared references
separately. Inject preparation/materialization allocation failure after earlier accepted
bytes: an aborted optional update must leave a valid old representation and preserve
that progress and its references. If fallback cannot preserve permitted operations,
retain generic state and record the unsupported transformation; adding splice errors
or silent payload copies is not evidence of transparent savings. Report additional
file/page-cache admission needed for confirmation/error tests separately from the
initial pipe closure; ordinary BusyBox `tee` does not cover `tee(2)`.
Measure net lifetime cost, other-app impact, cache traffic, actual allocation, phases
and negative gains. Separate field relayout from object placement. Alternate workload
phases with dwell times above/below measured adaptation break-even; report decisions,
migrations and exploration losses against each phase's best fixed variant.
Runtime page-fault checking and JVM garbage collection are prior mechanisms; this
experiment must preserve the stock-admission and Linux lifetime contracts.
Where a legal reuse region exists, compare temporary metadata packing within one
invocation with persistent descriptor relayout, using matched native variants.
Charge scratch allocation, copies and cleanup on each invocation; sweep actual reuse
and include zero/short-work paths. If no legal or profitable region exists in the
complete pipe closure, report that result. Keep candidate counts, automatically
generated/admitted variants and manually supplied rewrites distinct. A control that
copies back at return cannot establish persistent evolution: retain a populated pipe
between calls, then use generic-view object operations and cold paths after switching.
Report per-region time and total BusyBox CPU/completion time separately; fewer cache
misses or a faster metadata loop can coexist with slower application completion.
Run specialized/default views concurrently; change task view while
retaining old objects and transfer a specialized object to the default caller. Retain
its originating operations; reject unproven raw access. Separate task-entry,
object-dispatch and retained-view costs.
On the minimal kernel use the same BusyBox binary for `cat input | cat | wc -c`
and, with file support, `cat input | tee copy | wc -c`. BusyBox 1.36.1 `cat` may
try sendfile before read/write; its `tee` uses userspace copying rather than `tee(2)`
([BusyBox source, 2023: copy loop](https://github.com/mirror/busybox/blob/1_36_1/libbb/copyfd.c),
[tee](https://github.com/mirror/busybox/blob/1_36_1/coreutils/tee.c)).
Record APIs/sizes/short returns, transitions, copied bytes and application time/CPU.
Rewritten/interposed aggregation is a separate control from unchanged BusyBox fusion.
Use an admitted syscall exerciser for sizes **4,095/4,096/4,097 bytes**, competing
writers and nearly full nonblocking pipes; verify per-call byte counts and intact
small-write records. Include two small writes whose combined size exceeds `PIPE_BUF`,
and last-reader close between operations. Compare allowed results and progress with
native oracles, rather than requiring identical nondeterministic interleavings.
For internal fusion, verify ordinary entries/observable intermediate returns remain;
attribute savings to internal calls, instructions or copies actually removed. An
application aggregation control must charge its interposition, pinned buffers,
preparation and any changed concurrency resources.

## 3. Temporary kernel capabilities with complete teardown (added)

**Prior work and delta.** VINO paired accessor/undo calls per transaction
([OSDI 1996](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm));
Nooks tracked resources ([SOSP 2003](https://nooks.cs.washington.edu/nooks-sosp.pdf));
SafeDrive tracked API updates with stored compensation functions/data and separate
driver-lifetime versus CPU/control-path pools
([OSDI 2006, §4.1](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf));
devres provides device-bound release functions and grouped rollback;
resource synchronization remains the caller's responsibility
([Linux 6.12 documentation, 2024, §§2–4](https://docs.kernel.org/6.12/driver-api/driver-model/devres.html)).
Hector inferred missing releases from same-function error-handling exemplars
([DSN 2013](https://who.paris.inria.fr/Julia.Lawall/dsn2013.pdf)).
AutoRR mined acquisition/release pairs, tracked resource states and dependencies,
and automatically reclaimed omitted driver resources
([Journal of Systems and Software 137, 2018; online 2017](https://www.sciencedirect.com/science/article/pii/S0164121217301073)).
Linux tracepoints pair registration/removal with explicit synchronization before probe
code can unload ([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/trace/tracepoints.html)).
Linux BPF links already give attachments reference-counted lifetimes with
type-specific release/deallocation
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c)).
Pins hold references independently of the creating process, so loader exit does
not necessarily remove an attachment
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/inode.c)).
Supported `struct_ops` links can replace their map: Linux requires the same ops
type and a subsystem-supplied update method before publishing the new pointer.
This is explicit subsystem integration, not inferred nested-effect discovery or
arbitrary layout migration
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/bpf_struct_ops.c));
see [RW2's interface comparison](extensibility-and-specialization.md#struct_ops).
Cordis formalizes revertible effects/dependencies with inverse/commutativity obligations
([arXiv preprint 2026](https://arxiv.org/pdf/2608.25512)).
The proposed delta is **automatically discovered version-lifetime rebinding/removal of
persistent Linux effects after successful calls**, integrated with function/type epochs.
Resource-pair inference, compensation records and automatic reclamation are established.
Linux also already supplies terminal timer shutdown and reversible work-item
disable counts. Safe asynchronous cancellation itself is not the novelty; the
claim needs discovered version ownership and preserved obligations across abort,
handoff and retirement
([Linux 6.12 workqueue API](https://docs.kernel.org/6.12/core-api/workqueue.html),
[timer source](https://github.com/torvalds/linux/blob/v6.12/kernel/time/timer.c)).

**Needs.** Complete registrations, code/payload references, inverses/handoffs and
dependency-aware producer shutdown/drain. Preserve app resources/owed work without
double-release or undoing committed I/O. Include ops-pointer stores/list links;
the [BusyBox effect catalog](../../../archive/history/idioms/effect-ledger-catalog.md) identifies candidates,
not proved inverses. Record nested acquisitions despite outer failure:
`tracepoint_add_func` can invoke `regfunc` before probe-array allocation fails
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/tracepoint.c)).
RCU grace periods do not imply callback completion; conversely, `rcu_barrier()`
need not wait for a grace period when no callbacks are queued. Stop callback
producers first, then drain the applicable RCU flavors and each used SRCU domain
([Linux 6.12 RCU guide, 2024](https://docs.kernel.org/6.12/RCU/rcubarrier.html)).
Distinguish detachment, final reference release and reclamation. Even BPF link
cleanup can schedule work; deferred deallocation of sleepable links waits for
RCU Tasks Trace and, when necessary, a subsequent classic RCU grace period
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c)).
Include unlinked objects and callbacks that enqueue more work. Timer shutdown prevents
rearming; work disabling prevents queueing while disabled, whereas ordinary deletion/
cancellation needs additional producer discipline
([Linux 6.12 source, 2024: timers](https://github.com/torvalds/linux/blob/v6.12/kernel/time/timer.c),
[workqueues](https://github.com/torvalds/linux/blob/v6.12/kernel/workqueue.c)).
Break producer cycles; terminal teardown differs from reversible replacement/abort.
In particular, `timer_shutdown_sync()` clears the callback and ignores subsequent
rearm attempts; Linux's timer/work-cycle teardown orders shutdown before destroying
the queue, assuming later cleanup no longer needs that timer. Synchronous deletion/
shutdown also requires a legal context and no locks preventing callback completion
([Linux 6.12 timer shutdown contract](https://github.com/torvalds/linux/blob/v6.12/kernel/time/timer.c)).
An abort needs an explicit restoration/handoff relation for canceled deadlines and
work, including events arriving while producers are stopped; an acquisition/release
pair alone does not supply it. Work disabling increments a count even when its
return is false, which reports absence of pending work rather than failure to disable.
Enabling decrements that count and does not restore a canceled request
([Linux 6.12 work-item source](https://github.com/torvalds/linux/blob/v6.12/kernel/workqueue.c)).
Linux documents that queueing only for events received while disabled needs separate
event tracking; unconditional enable-and-queue instead schedules work whenever the
count reaches zero
([Linux 6.12 workqueue API](https://docs.kernel.org/6.12/core-api/workqueue.html)).
Therefore record semantic obligations and the actual state transition, not a generic
truthy-return acquisition rule. Completing a callback's registration lifetime does
not establish completion of the request it represented.
Bind callback code/payload together. Linux tracepoint transitions synchronize
single and multiple probes, keeping callback code and data consistent
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/tracepoint.c)).
Preserve payload identity, lifetime and authority beyond prototype compatibility.

**Benefit.** Temporary features without stale callbacks/leaks. VINO's four small grafts
aborted in **36–50 µs** on 120 MHz Pentium, with **10–20 ms** resource-hoarding timeout:
invocation recovery, not version retirement
([OSDI 1996, Table 7](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm)).
Devres bookkeeping costs **16/24 bytes on 32/64-bit**, debugging disabled
([Linux documentation, accessed 2026, §5](https://docs.kernel.org/driver-api/driver-model/devres.html)).
Manual inspection confirmed **371 of Hector's 484 reports (23% false positives)** across
six projects; **285** were in Linux 2.6.34's driver/sound/network/filesystem code
([DSN 2013, Table III](https://who.paris.inria.fr/Julia.Lawall/dsn2013.pdf)).
AutoRR's publisher abstract reports tolerating **40 detected bugs in 12 Linux
drivers** ([JSS 2018](https://www.sciencedirect.com/science/article/pii/S0164121217301073)).
Detection/reclamation counts establish neither exhaustive discovery nor retirement
cost; no eBPFOS ledger estimate follows.
The timer/work API contracts give no automatic inverse, deadline-preservation rate
or completion-latency bound. Charge event/deadline tracking, restored or handed-off
work and preparation failures when evaluating the proposed generic teardown capability.
The BPF/RCU sources establish existing lifetime mechanisms, without a teardown
latency bound. Report entry pause, producer shutdown, reader drain, callback
drain and final reclamation separately; resource-detach return time alone does
not measure complete retirement.

**Demonstration.** Preserve app-owned pipe fasync subscriptions through switch/close/abort;
this alone does not demonstrate version-owned teardown. Use a registration that
persists after its creating call returns; hand off owed work, remove its version
and check references/retired targets.
Fail preparation after each acquisition, including nested effects before outer failure.
For an admitted tracepoint closure,
test duplicate callback/payload registration (`-EEXIST`) and failed allocation
without inventing a new subscription; retain another owner's probe through abort
and version removal
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/tracepoint.c)).
Compare callback/payload, references and owed work with native state. On the minimal
kernel, admitted dcache callbacks from BusyBox
create/remove can test deferred destruction
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/fs/dcache.c)).
A later admitted timer/work cycle should race rearming/removal and abort after producer
disabling. Hold a reader while no callbacks are queued, separately delay a queued
callback, and permit callbacks to enqueue successors until producer shutdown;
exercise each admitted RCU flavor/domain. Confirm that the version remains live
until all relevant readers and callbacks finish, while unrelated owners' work
survives. Repeat replacement/removal cycles and check retained resources reach
the baseline. Measure pause, deferred drain and retained memory against native cleanup.
For that expanded closure, abort with initially idle, pending and executing work;
also start with an independently disabled item, then apply/remove the update's own
disable contribution. Deliver a new event and let a deadline pass during preparation.
Check owed request/completion counts, disable depth, callback/payload binding and
deadline semantics after abort or handoff; successful draining with lost work is a
failure. Compare the inferred protocol with explicit native shutdown/restore code,
reporting manually supplied semantic relations and unsupported cycles separately.
Any timer/work demonstration expands the admitted subsystem closure; attaching a
harness-owned cycle to a pipe does not establish inferred Linux version ownership.
Without substantive version effects, this belongs within the update protocol.

## 4. Static least write privilege per function

**Prior work and delta.** PCC admitted hand-written filters without runtime checks
([OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking)).
SPIN's trusted Modula-3 compiler and dynamic linker enforced exported interfaces in
one kernel address space, with protected calls between logical domains. Its protection
policy followed language interfaces, rather than each original Linux function's inferred
field writes ([SOSP 1995, §3.1](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
Static protection with cheap communication is therefore established; eliminating
permission checks alone is not the proposed novelty.
TCP BPF enforces an interface field whitelist, not independently inferred authority
for each original Linux function ([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/bpf_tcp_ca.c)).
Its access callback selects permitted member offsets and rejects writes extending
beyond the selected member. This is existing static field-range enforcement, not
merely a whole-object bound; it does not derive different policies for original
Linux functions or distinguish bits within an allowed byte
([Linux 6.12 access callback](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/bpf_tcp_ca.c)).
WIT inferred writable objects with field-insensitive analysis/runtime checks
([IEEE S&P 2008](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf));
its policy was per instruction, not just per compartment. Conservative points-to
sets could include extra objects, and objects sharing a color were not distinguished
by write checks. Thus inference at finer-than-function granularity is already prior
work; the proposed difference requires field precision and static admission
([IEEE S&P 2008, §§2–3, 6](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
BGI enforced byte/field permissions in a shared heap through instrumented stores
and trusted wrappers that grant/revoke/check rights
([SOSP 2009, §§4, 6.3](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/BGI-SOSP.pdf)).
LXFI enforced annotated object/call capabilities. Its e1000 driver wrote **5 of
51 `sk_buff` fields** but received whole-object write rights; narrower APIs were
recommended. Annotation mistakes preserved the mistaken policy
([SOSP 2011, §§2.2, 6](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf));
CheriSH uses compiler-created CHERI subobject bounds and hardware enforcement;
`container_of` needs opt-outs retaining enclosing bounds. Subobject protection is
therefore established, but those bounds do not infer each original function's field
authority ([Cambridge technical report 949, 2020, §§5.3–5.4](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-949.pdf)).
Cornucopia Reloaded adds heap use-after-reallocation protection through quarantine,
capability-load barriers and revocation. That is a lifetime mechanism, not a static
per-function write policy
([ASPLOS 2024, §§2–4](https://www.cl.cam.ac.uk/research/security/ctsrd/pdfs/202404asplos-cornucopia-reloaded.pdf)).
KSplit derived field-sensitive sharing/synchronization interfaces for legacy drivers,
then generated marshaling between isolated copies. Its analysis uses unoptimized
LLVM IR, and unresolved pointer/union/extent ambiguities need developer resolution.
Four of ixgbe's seven misclassified boundary pointers involved `memcpy`; inferred
sharing is therefore a relevant precedent with concrete low-level limitations,
not stock admission of each function's stores in one shared object
([OSDI 2022, §§3–6, 7.1](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf)).
HAKC enforces annotated clique/compartment policies with runtime PAC/MTE checks
([NDSS 2022, §§IV–V](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf)).
O2C already installs eBPF enforcement around native kernel instructions at runtime:
private heap/stack regions, object-type checks and mediated interfaces. Its prototype
adds register-setting and allocator helpers; untracked pre-transition objects undergo
ML audition at free sites for asynchronous postmortem analysis
([2024 preprint, §§5–7](https://arxiv.org/pdf/2401.05641)).
Admitting these checking programs does not statically admit the native implementation
they monitor; audition is not a proof of field authority.
ePass lifts eBPF bytecode into SSA, adds runtime guards or repairs, then re-verifies
the generated bytecode. Its author-reported June/July 2026 design includes checks
against memory/range-inference failures and a map-backed software heap with range
checks ([project research update](https://ebpf.foundation/research-update-verifier-cooperative-runtime-enforcement-for-ebpf/)).
This is a prior verifier-cooperative enforcement capability; successful re-verification
of guarded code does not establish static original-function field authority. Its
runtime enforcement and bytecode transformation are comparison mechanisms, not
an admission fallback under [the design's constraints](../../design.md).
The proposed delta is **fixed original-function field authority, automatically derived
and enforced by stock admission**, independent of grouping. Shared-heap field
protection, mediated calls and runtime deployment of enforcement already have precedents.

**Needs.** A verifier-recognizable representation for live aliased objects; write-set/
BTF annotations enforce nothing by themselves. This remains open in
[kernel-writes.md](../../../archive/history/idioms/kernel-writes.md): admission of private bounded caller
storage and matching native post-state do not demonstrate field confinement.
Prevent self-granted replacement rights;
preserve provenance through inlining/fusion and packed/union/RMW accesses.
Static BPF calls carry caller argument register states, so a call boundary alone does
not narrow field authority ([Linux 6.12 verifier source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/verifier.c)).
Separate direct-store authority from permitted delegation through exports;
neither establishes instance isolation or permitted-value correctness.
The policy limits writes by compiled kernel functions. It does not revoke userspace's
legal writes to an mmap-shared interface; §1's public ring protocol and §2's constant
validity obligations still apply. Field confinement alone cannot freeze those inputs.
Define “least” relative to the fixed original source's field policy, not the minimal
authority required for a legitimate purpose. A conservative may-write analysis can
over-approximate reachable writes; a source-written field can already contain an
authorization or value bug. Report unresolved destinations and any policy widening;
successful enforcement of an inferred set does not establish exact inference or
correct intent. Profile-observed stores cannot replace the complete source policy.
For delegated effects, list permitted exports and the objects/contexts their contracts
accept. A valid typed call may let a narrow writer request broader writes by the
callee; that is effective delegated authority, even when the caller cannot directly
store those fields. BPF kfunc `__sz` annotations check memory extent, while
`KF_TRUSTED_ARGS` restricts pointer validity/provenance; neither is an inferred
original-function field policy or an application-specific object authorization
([Linux 6.12 kfuncs, §§2.2.1, 2.4.4](https://docs.kernel.org/6.12/bpf/kfuncs.html)).
This is an interpretation of those interface contracts, not a proposal to add native
kfunc access to the product. Typed compiled exports need their own effect/ownership
contracts; call-target compatibility alone cannot substantiate a broader least-authority
claim. Preserve the source's credential and object-binding choices described in §6.
Prove lifetime validity separately: matching a field offset and type after storage
reuse cannot establish that a pointer still refers to its original live object.
Subobject narrowing must also preserve legal parent recovery without granting every
function direct write access to every enclosing field.
Specify how logical field rights cover physical operations. A masked byte store can
touch several packed fields while preserving neighboring values; authority to change
one bit must not silently become authority to change the whole byte. Distinguish
written byte ranges from permitted value changes and retain the original read/mask/store
and synchronization semantics. Likewise, coalesced aggregate stores and bulk copies
must account for every destination byte/field, including padding, pointer leaves and
dynamic extents. The current source-write descriptions in
[kernel-writes.md](../../../archive/history/idioms/kernel-writes.md) are scoped compiler analysis, not
stock enforcement of those rights. An in-bounds byte buffer spanning several fields
does not establish the function may alter each field.
The static claim assumes correctness of the stock verifier/JIT for the used forms;
it does not independently protect against bugs in that trusted machinery. Runtime
checks aimed at such bugs protect a different boundary. Distinguish this assumption
from an actual rejection of a forbidden store under a sound fixed field policy.

**Benefit.** Restrict writes without dynamic permission tests; near-zero incremental
cost is unmeasured. PCC's four hand-tuned Alpha packet filters contained **8–47
instructions** and required **780–2,350 µs proof validation**, then ran without added
checks. Measurements used a 200,000-packet offline trace on 175 MHz DEC Alpha
3000/600, 64 MB, OSF/1; this establishes a small-program admission/runtime tradeoff,
not Linux field-policy cost
([OSDI 1996, §3.1, Table 1, author-uploaded paper](https://www.researchgate.net/publication/2468079_Safe_kernel_extensions_without_run-time_checking)).
SPIN's protected null in-kernel call cost **0.13 µs**, versus **4 µs** for its system
call, on 133 MHz Alpha AXP 3000/400 with 64 MB. The null call measures control
transfer, not field writes, and repeated-iteration averages may favor warm caches
([SOSP 1995, §§5–5.2, Table 2](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
WIT's nine SPEC CPU2000 cases cost **10% mean/25% maximum** on
Windows Vista Enterprise/Phoenix, using a **2.46 GHz Core 2/3 GB** and three-run
means ([IEEE S&P 2008, §7.1](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
WIT also quantified residual writable-object sets: its `bzip2` example placed
**88%** of writes within a one-object bound and **99.5%** within two, assuming an
unsafe instruction could reach any same-color object and ignoring code/guard
constraints. These are observed-workload upper bounds on object exposure, not field
precision or kernel exploit-prevention rates
([IEEE S&P 2008, §6/Figure 5](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
BGI's cached FAT PostMark test (10,000 files/one million transactions) increased
kernel CPU time **10.01%** and reduced throughput **12.31%** on Vista Enterprise
SP1/2.66 GHz Core2 Duo/4 GB, without recovery support
([SOSP 2009, §8, Table 5](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/BGI-SOSP.pdf)).
LXFI's Linux 2.6.36 single-core e1000 TCP tests kept throughput near stock while
CPU utilization rose **13→48% TX / 29→64% RX** on a 3.2 GHz i3-550/6 GB
over switched Gigabit Ethernet
([SOSP 2011, §§7–8.4, Figure 12](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
KSplit's ixgbe isolation required **53 changed IDL lines out of 2,476**, plus **19
driver-source lines**; its analysis took **546 s**. Its LVD call/reply microbenchmark
averaged **502 cycles** without data and **532 cycles** with an integer, over ten
million iterations. Evaluation used Linux 4.8.4/Ubuntu 18.04 on dual 2.60 GHz
E5-2660 v3/160 GB CloudLab servers, with an i7-4790K desktop for selected other drivers
([OSDI 2022, §7, Tables 1/4](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf)).
These quantify analysis/manual work and isolated-copy communication, not the overhead
of static per-function authority in an aliased shared heap.
CheriSH's `container_of` compatibility required opt-out annotations in **22
CheriBSD kernel files**, with not all drivers compiled/tested, plus **six userspace
files**. These are source adaptations, not automatically preserved function rights
([Cambridge technical report 949, 2020, §5.4.1.1](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-949.pdf)).
Cornucopia Reloaded's gRPC 1.48.1 tests reduced mean stop-the-world time
**8.7→0.3 ms** versus reimplemented Cornucopia, while throughput fell **12.82%**
and p99.9 latency remained **9.6×** the no-revocation baseline. Tests used four-core
2.5 GHz Morello, a pure-capability binary/snmalloc baseline, a hybrid CheriBSD kernel
and 30-second asynchronous plaintext client/server runs
([ASPLOS 2024, §§2.1.1, 5, 5.3](https://www.cl.cam.ac.uk/research/security/ctsrd/pdfs/202404asplos-cornucopia-reloaded.pdf)).
Short revocation pauses do not establish low end-to-end cost; this hardware-assisted
heap mechanism predicts no eBPFOS field-policy overhead.
BULKHEAD's native page-granular PKS isolation averaged **2.44% Phoronix overhead** on
Linux 6.1/i7-12700H: 160 modules, **18.46 compartments traversed per benchmark on average**
([NDSS 2025, §VII-B](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
HAKC's IPv6 ApacheBench tests estimated **20% request/transfer loss at 100KB,
2–4% at 10MB** using instruction analogs on a Raspberry Pi 4/8 GB/Linux 5.10.24;
functional checks used emulation, rather than real PAC/MTE performance measurement
([NDSS 2022, §VI](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf)).
O2C reports roughly **20–35% performance loss** for whole-IPv6 1MB/10MB transfers,
versus negligible single-file cost, on i9-13900HX/64 GB/Linux 6.1/local IPv6 ApacheBench
(1,000 requests). Its three-subsystem configuration's Apache-IPv4 overhead is
**7.23% with audition / 5.89% without**: a different, system-wide workload
([2024 preprint, §8.3, Table 7/Figure 4](https://arxiv.org/pdf/2401.05641)).
These scopes predict no static per-function field cost; saturated throughput
alone can conceal substantial enforcement cost.
ePass's project update reports mitigation of **five public PoC exploits** after
reverting affected kernel components to vulnerable versions; **fourteen additional
cases** are reasoned coverage, within **19 analyzed CVEs from 2020–2024**. The report
does not give a measured field-policy runtime-overhead percentage
([author report, 2026, “Mitigating CVEs”](https://ebpf.foundation/research-update-verifier-cooperative-runtime-enforcement-for-ebpf/)).
These counts establish neither kernel-wide static authority nor near-zero cost.

**Demonstration.** Give two pipe functions disjoint fields in one live allocation.
A's in-bounds store to B's field must fail stock admission while B's permitted
store works. Submit a compiled replacement and a store-offset bytecode mutant
as negative admission controls under unchanged original rights, keeping the
original type and whole-object bounds valid.
If stock admission accepts the mutant, report failed field confinement even if
the compiler refuses the corresponding source. Exercise aliases, bulk stores,
subprograms and inlining/regrouping. OOB/read-only-object rejection is insufficient.
Repeat the forbidden store through a field-derived pointer and legal parent recovery;
holding an enclosing pointer must not widen the function's fixed authority. Add
separate stale-reference controls after free/reuse and migration; diagnose lifetime
and field-policy failures independently. Neither successful current-object bounds
checks nor code retirement establishes temporal safety.
A valid typed call from A to B must retain B's own store authority without granting
A direct-store rights; measure broader delegation claims separately. Enumerate
direct fields and delegated export effects independently. Where the claimed contract
limits object instances or callers, submit an otherwise live, correctly typed object
or caller outside its permitted set and test that actual contract. Preserve §6's valid
cross-view object transfers; field-policy rejection alone is not the criterion.
Repeat through a callback/indirect export after rebinding,
including an attempted new target with broader effects. If the implementation permits
these effects, report them as delegated authority rather than claiming they were
confined by A's direct write set. Include
legal-but-wrong values. Report instructions/cycles/memory/admission and unsaturated
workload CPU/tail latency against identical BPF lowering; zero overhead requires
measurement. Report total compiled-kernel cost against native Linux separately from
incremental field-policy cost. If enforcement changes storage, calls or alias handling,
charge those costs and say when an identical-lowering control is unavailable. Absence
of dynamic permission branches does not establish equal JIT code, register pressure,
cache behavior or preparation cost. Keep admission/compilation latency separate from
steady execution, and report the workload range in which preparation is amortized.
For an admitted packed-field body, mutate the mask to change an unauthorized neighboring
bit while retaining the same in-bounds address/store width. For an admitted bulk writer,
extend a copy by one byte into an unauthorized adjacent field while keeping the whole
allocation bound valid. Require stock rejection under the unchanged original policy;
unchanged neighboring values in the positive execution alone do not establish authority.
Repeat after ordinary inlining/coalescing and component merging, retaining the original
function's policy at each resulting store. Report unsupported unions/bitfields/dynamic
copies separately from successful scalar cases; count inference work, manual corrections
and admission failures rather than presenting a field census as universal enforcement.
For any runtime-guard comparison, state whether it enforces allocation bounds,
verifier-inferred ranges or the same original-function field policy. Keep the
in-bounds neighboring-field mutant: memory safety can hold while field authority
fails. Charge guard execution and its error/abort behavior separately; comparing
different protected properties cannot establish the incremental cost of the same
field policy, and guarded rejection is not static rejection before execution.

## 5. Per-application debloating: load only needed functions

**Prior work and delta.** Kernel tailoring reduced configured native images
([NDSS 2013](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf));
FACE-CHANGE loaded per-application views with execution-trap recovery of unprofiled
functions. It unloads a view's duplicate pages and restores the full kernel view;
the original code remains available for recovery. Suspicious executions are logged
but missing code is still restored
([DSN 2014, §§III-B3–B4](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
Cozart composes offline application/environment configurations and incrementally
rebuilds kernels ([POMACS 2020](https://tianyin.github.io/pub/cozart.pdf));
Hacksaw removes hardware-unneeded drivers/dependents using device inventory and
static dependency analysis, including binary rewriting
([CCS 2023](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
KASR restricted executable pages by startup/runtime/shutdown phase but retained code in memory
([RAID 2018](https://arxiv.org/pdf/1802.07062));
SHARD specialized app/syscall views with a resident hardened version for potentially
reachable paths
([USENIX Security 2021](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
Temporal specialization already tightened server syscall access after initialization
using Seccomp BPF; it did not remove the shared kernel implementations
([USENIX Security 2020, §5.3](https://www.usenix.org/system/files/sec20-ghavamnia.pdf)).
The proposed delta is **loading/retiring complete admitted Linux closures with
state/effect lifetimes**, not demand loading or application restriction itself.

**Needs.** Conservative reachability across supported applets/options/inputs/devices,
boot, interrupts, errors and cleanup. Across six applications, Cozart found **6–26%
statement coverage** with performance benchmarks and **29–73%** with test suites;
even 100% does not cover
all syscall arguments/kernel states ([POMACS 2020, §7.4](https://tianyin.github.io/pub/cozart.pdf)).
The loaded set is a conservative supported-input closure, not exactly the functions
observed in one run. Admit every reachable callee before publishing an entry.
Demand loading needs a legal
preparation context and specified failure behavior: an unexpected interrupt cannot
synchronously enter a sleeping preparation path. Preload those closures. Drain async
roots and retain task/object/callback/default-view dependencies; task-view removal alone
cannot retire an object-serving implementation. Distinguish physical removal from
tenant reachability restrictions. View omission alone does not revoke authority obtained
through a passed object's operations, or remove default-view work. Required closures
span live view, object, callback and runtime dependencies ([design](../../design.md)).
Include saved return targets and restart continuations in the retained closure.
FACE-CHANGE reported a `pipe_poll` cross-view bug: restoring the callee alone left
callers' return destinations absent, requiring stack-guided caller restoration
([DSN 2014, §III-B3, Figure 3](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
eBPFOS must retain/admit the continuation's dependencies under its switching contract;
blind trap-based restoration is not stock admission of the complete closure.
Linux 6.12's `bpf_prog_pack` allocator places small images in 64-byte chunks;
pack backing memory is freed only when the pack becomes empty, so retiring one image may
only create reusable space ([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/core.c)).
Use the stock allocator, not a custom cache/compactor.
For a security claim, define the attacker and enforced entry/target restrictions.
A conservative legitimate-call closure can retain a vulnerable function and its
triggering inputs. Admitted field access alone does not exclude incorrect values
or privilege decisions within that closure ([§4](#4-static-least-write-privilege-per-function)).
Count removed code, prevented bug triggers and blocked exploit effects separately;
the proposed loading/retirement mechanism establishes none of the latter two by itself.

**Benefit.** Less resident text or exposure, measured separately. Tailoring reduced
`vmlinux` file size **56% LAMP/52% NFS**, with similar HTTPERF/BONNIE++ performance
on Ubuntu 12.04/Linux 3.2.0-26
([NDSS 2013, Table I](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
FACE-CHANGE's UnixBench scores lost **5–7%** against its unchanged-VM baseline,
with pipe context switching the prominent cost. Tests used a 3.10 GHz Core i7/8 GB
host and a 2 GB Ubuntu 10.04 i386/Linux 2.6.32 guest
([DSN 2014, §§IV, IV-B1](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
KASR's SPECint executable pages fell **2,227→1,034→808** after permission restriction
then phase segmentation (**54%→64% reduction**). Mean overhead was **0.23% SPECint,
0.90% httperf and 0.49% bonnie++**; reported maxima were **1.47% SPECint/1.94% httperf**.
Tests used Xen 4.8.2/Linux 4.4.0-87, four vCPUs/4 GB on a 2.40 GHz Xeon E5620
host. These page-permission reductions do not free text or prove coverage
([RAID 2018, §6, Table 1](https://arxiv.org/pdf/1802.07062)).
SHARD's **181× average exposed-code reduction** excluded the hardened code version;
views/tables occupied **78.4–82 MB**, including 8 MB unrestricted text
([USENIX Security 2021, §§9–10](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
Its **90% attack result** was an analysis of **45/50 combinations** of ten selected
vulnerabilities and five payloads, with **six executed control-flow hijacks** validating
one payload and three vulnerabilities through two overwrite methods. Only **5/10
vulnerable functions** were unreachable; retained vulnerable paths could still be
triggered, and exploit prevention also used hardening. The paper explicitly separates
gadget reduction from attack prevention
([USENIX Security 2021, §§9.2–9.3, Tables 6–7](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
These counts support that particular defense/configuration, not an expected percentage
of vulnerabilities eliminated by eBPFOS. Kernel tailoring likewise treats historical
CVE counts as a biased sample rather than a predictor of future defects
([NDSS 2013, §II-C](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
Hacksaw removed **45% of module files/30% of kernel-image functions on average** across
12 Linux images; these counts measure hardware-based reduction, not resident pages
([CCS 2023](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
Wayfinder's three-hour compile-configuration search reduced booted RISC-V Linux
footprint **210→192 MB (~8.5%)** in QEMU emulation, using smoothed five-run curves
([EuroSys 2026, §4.4, Figure 10](https://arxiv.org/pdf/2603.23425)).
None measures freed eBPFOS runtime pages.
Temporal specialization removed **53 versus 35 critical app/syscall pairs** across six
servers, a **51% increase** over its library-specialization baseline. These are summed
exclusions from 17 selected critical syscalls, not 53 distinct syscall implementations
or a memory reduction ([USENIX Security 2020, §6.2, Table 4](https://www.usenix.org/system/files/sec20-ghavamnia.pdf)).

**Demonstration.** On the minimal kernel load a conservative BusyBox/system-service
union; admit new entries before publication. Prepare a view for another applet needing
an absent closure; measure preparation/admission-to-publication latency and failed preparation
without exposing missing calls. Exercise untrained errors/cleanup and preloaded IRQ
paths; retire while another variant retains shared callees.
Switch a view while an admitted pipe poll/read is blocked, then wake it and verify
its retained or captured continuation can reach every required caller/cleanup path.
Delay final retirement until those dependencies are gone. On the minimal kernel,
change supported BusyBox applets/options and device-backed versus memory-backed I/O;
record any closure expansion before exposure, including default-view callbacks.
For an access-reduction claim, exercise allowed syscall alternatives and transferred
objects; test a genuinely prohibited entry separately from a legitimate cold path.
The latter must be preloaded or admitted before a supported transition can expose it.
Do not count denying required Linux behavior as successful debloating.
Compare reachable/retained/resident code, JIT/BTF/ledger memory, physical pages and
old/new overlap against matched native trimmed Linux. Keep another image in a shared
JIT pack, retire one, then drain/retire the survivor; report reusable chunks versus
released backing memory. The first pipe closure establishes retirement, not whole-kernel
savings. Execute-permission revocation and fewer reachable functions are separate metrics.
For a later security evaluation, identify the source revision and triggering input for
each selected bug, reproduce it in the matching native oracle, and report separately
whether the vulnerable path is omitted, its trigger is rejected, or a subsequent effect
is prevented. Include a retained path; do not extrapolate a removed-function count to
protection of that path. Keep compilation/admission rejection, already-patched source,
unsupported closures and actually executed negative cases in distinct result categories.
An initial BusyBox closure and prohibited-entry test demonstrate reachability enforcement
only; they do not reproduce SHARD's attack evaluation or establish a vulnerability rate.

## 6. Different subsystem versions and private layouts per process or tenant

**Prior work and delta.** K42 supported concurrent replicated/shared process-object
implementations and hot-swapped individual resource objects
([USENIX ATC 2005, §§3.1–3.3](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)).
Linux namespaces already expose isolated resource instances, including network stacks,
mount points and IPC resources, and allow joining existing namespaces
([Linux man-pages 6.19, namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html)).
This establishes resource-view selection, not evidence of independently admitted
incompatible Linux subsystem implementations or live layout migration. Compare
matched namespace configurations rather than crediting existing namespace isolation
to implementation-version dispatch.
DynAMOS exposed a user-supplied context selector, explicitly proposing different
function editions for different processes. Its pipe experiment
adapted buffers per inode using shadow fields and preserved buffered data
([EuroSys 2007, §§3, 4.1, 5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
LUCOS's transient coexistence synchronized two representations of the same logical
Linux state while old activations drained
([VEE 2006, §4.2](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf)).
FACE-CHANGE switched per-application native code views
([DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf));
MultiK mapped pruned native text per application while sharing unchanged kernel data
and preserving code layout ([arXiv preprint 2019, §3](https://sibin.github.io/papers/2019_ArXiv_MultiK_AustinKuo.pdf)).
Graphene's cooperating library OS instances provided shared POSIX abstractions by RPC;
resource owners serialized updates, and message queues/semaphores could migrate to
frequent consumers/requesters. Its prototype did not implement shared seek cursors
between parent and child or general shared memory between picoprocesses
([EuroSys 2014, §§4.1–4.3](https://oscarlab.github.io/papers/tsai14graphene.pdf)).
Coordinated ownership and moving shared state toward its user are therefore prior
capabilities. The eBPFOS comparison must preserve the actual Linux contract:
fork-inherited descriptors share an open file description, including status flags
and offsets; independent per-process cursor copies are not equivalent
([Linux man-pages 6.19, fork](https://man7.org/linux/man-pages/man2/fork.2.html)).
vKernel dispatches per-container Rust modules through inline hooks and PID namespaces.
Its builder requires Rust compilation without unsafe code; a new instance can replace
a running container's binding. Dedicated futex functions/queues demonstrate private
code and state
([IEEE TC 73(7), 2024, §§III-A–C, IV-B](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
The paper describes rebinding, not incompatible live-layout conversion or stock
admission of unchanged Linux. Instance fault/address-space isolation remains future work
([IEEE TC 2024, §VI](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF supplied tenant-specific hook dispatch, declared private state and BTF-aware
helper overlays that apply/revert tenant field changes. Resource mappings attribute
interrupt events; merged I/O requests can carry namespace sets, while host-management
interrupts remain host-owned
([OSDI 2026, §§4.1–4.3](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
This already goes beyond filtering by the interrupted task. These mechanisms do not
demonstrate complete subsystem replacement or live conversion between incompatible
Linux-release layouts; the proposed contribution needs those additional results.
Native Linux selects TCP congestion control per socket/netns
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/tcp_cong.c)).
The proposed delta is **automatically compiled, independently admitted unchanged-Linux
closures with fixed function authority, coordinated dispatch/layout evolution and
version-owned effect retirement**. Per-process edition selection and per-object
implementation/state adaptation already have these precedents.
Actual release versions require actual revisions and supported semantic migrations.
Shared global types retain one layout; incompatible private layouts require the
design's ownership/reachability condition, not merely different task-entry tables.
Unlike LUCOS's transitional duplicate representations, the proposal permits independently
evolving object families; that property alone is not the distinction from K42.

**Needs.** Implement task-entry views, inherited `fork`/selected `exec` views, object
operation binding and callback-version retention. A view switch changes future task
entries; existing objects keep their implementation until separately migrated.
Same-source specializations need valid assumptions and compatible shared-state behavior;
private layouts need every raw accessor routed to their owner. Default-view IRQ/kernel
work must use object operations or registered-version callbacks when required.
Different shared-global algorithms require compatible locking/invariants under
interleaving, beyond sequential-update equivalence. Coordinate shared callees and
multi-object operations. Tenant attribution, object implementation and callback version
are distinct bindings: an event can concern several tenants while still requiring one
object representation and the code retained by its registration. Routing an event to
a tenant does not establish that its newly selected layout can access the old object.
Queued SCM_RIGHTS and MSG_PEEK references outlive
creator fd tables ([Linux 6.12 source, 2024: SCM](https://github.com/torvalds/linux/blob/v6.12/net/core/scm.c),
[UNIX sockets](https://github.com/torvalds/linux/blob/v6.12/net/unix/af_unix.c)).
Splice/tee carry page references/buffer ops into another pipe
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/fs/splice.c)).
Creator exit cannot cancel app-owned transfers or authorize retirement. A canary is
not a fault domain: permitted writes/shared callees can affect other cohorts.
Close function-pointer target sets across both views, including retained-object and
buffer-release methods. A new target can enlarge the dispatcher replacement closure
beyond the changed view; sharing unchanged dispatch/code does not make that update local.
Report the configured target population, including methods outside the nominal component.
Prototype matching alone proves neither object ownership nor layout compatibility.
Object-operation dispatch does not cover every raw access to the surrounding shared
object: Linux's generic `vfs_read`/`vfs_write` inspect `file->f_mode` before invoking
`f_op` methods
([Linux 6.12 source](https://github.com/torvalds/linux/blob/v6.12/fs/read_write.c)).
Keep common file metadata compatible or include those generic callers in the proven
accessor/dispatch closure. Distinguish a private pipe payload from its shared open
file description. Duplicated/fork-inherited descriptors share `O_NONBLOCK` and other
file status flags, whereas `FD_CLOEXEC` belongs to a descriptor
([status flags](https://man7.org/linux/man-pages/man2/F_SETFL.2const.html),
[descriptor flags](https://man7.org/linux/man-pages/man2/F_SETFD.2const.html)).
Selecting a different task view must not split one shared object into unsynchronized
copies or silently change these alias semantics.
Implementation binding also differs from security and accounting context. Linux
records opener credentials in `file->f_cred`; operations using the file can use
those credentials instead of the issuing task's credentials, including remote
filesystem access
([Linux 6.12 credential documentation](https://github.com/torvalds/linux/blob/v6.12/Documentation/security/credentials.rst)).
Preserve each source operation's choice of caller/file credentials, namespace and
resource owner through compiled owner operations and asynchronous callbacks.
Choosing an object's implementation does not grant its creator's privileges or
retag its resource charges. Specify how task views relate to namespace membership
and cgroup membership rather than treating all three as one tenant identifier:
`setns` changes the calling thread's namespace association, but joining a cgroup
namespace does not change its cgroup memberships
([Linux man-pages 6.19, setns(2)](https://man7.org/linux/man-pages/man2/setns.2.html)).
Existing memory charges also survive task migration: cgroup v2 charges instantiated
memory until release rather than moving it with the process
([Linux 6.12 cgroup v2, “Memory Ownership”](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html)).
For `__GFP_ACCOUNT` allocations, Linux already provides a nested `set_active_memcg` scope;
the caller must retain the selected memcg and restore the previous scope
([Linux 6.12 charging-scope source](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/linux/sched/mm.h)).
That is an existing attribution mechanism, not a new per-view capability. Compiled
allocation/free and asynchronous paths must preserve the source's actual charging
relation; dispatching creator-owned code does not determine who pays for a new page.
Define charges for new representation and preparation storage, including old/new
coexistence, without silently moving old charges to the updater or receiving view.
Preserve accounting-owner lifetimes, and establish/restore required scopes in the
actual allocation context, including nested callbacks, failed preparation and
retirement. Resource attribution is not
derivable from BTF field offsets or a tenant tag alone.
Include persistent observers outside the changed object's family, not just sleeping
tasks. Epoll's `eppoll_entry` keeps a target waitqueue pointer and an installed
`ep_poll_callback`; these hooks remain between `epoll_wait` calls. Its `POLLFREE`
handling detaches the hook and clears that pointer, without installing it on a
replacement queue
([Linux 6.12 eventpoll source](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/eventpoll.c)).
Thus safe detachment is not notification-preserving migration. If a pipe's queue
moves or splits, include foreign observer pointers, callbacks and their cleanup
paths in the access/effect closure; preserve interest and readiness state or report
the migration unsupported. A task-view change alone must not remove these hooks.
Linux's `wake_up_pollfree` contract addresses disappearing queues and requires
RCU-delayed reclamation; it is not a general rebinding API
([Linux 6.12 waitqueue contract](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/linux/wait.h)).
Epoll distinguishes interests by descriptor number **and** open file description;
duplicate descriptors can have separate interests, and an interest can continue
reporting after its descriptor closes while another alias remains open
([Linux man-pages 6.19, epoll questions and answers](https://man7.org/linux/man-pages/man7/epoll.7.html)).
Those are existing Linux semantics to preserve, not novel isolation capabilities.

**Benefit.** Independent updates and specialization while other views continue.
K42 factory tracking increased file-cache-manager/process object creation costs
**5.6%/0.73%**, respectively, over 10,000 creations on four 1.2 GHz POWER4+/8 GB.
These are creation costs, not steady-state dispatch overhead
([USENIX ATC 2005, §5.1](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)).
Graphene's lmbench 2.5 `fork+exit` means were **67 µs native, 463 µs without its
reference monitor, and 490 µs with it**, on Linux 3.5/Ubuntu 12.04, a four-core
3.40 GHz Core i7/4 GB. These include library/host process creation and state
serialization; they are not costs of switching an existing subsystem version
([EuroSys 2014, §6, Table 6](https://oscarlab.github.io/papers/tsai14graphene.pdf)).
MultiK retained **about 8 MB additional text per specialized kernel**; its million-pipe-
operation test changed **10.37→10.35–10.38 s** across three profiles on Linux 4.4.1,
two-vCPU/8 GB KVM and a 4 GHz Core i7-8086K
([arXiv preprint 2019, §§6.4–6.4.1](https://sibin.github.io/papers/2019_ArXiv_MultiK_AustinKuo.pdf)).
This precedes cheap views; it is not live implementation or private-layout migration.
vKernel's **about 2.5 s offline build** was excluded from Alpine startup, which loaded
a prebuilt instance; tests used Linux 6.0-rc7/dual-Xeon 2.30 GHz/128 GB
([IEEE TC 2024, §V-A](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
Its futex interference experiment reports **10,000→100 ns** wake-up time with
container-local queues: one target thread faced a neighboring container averaging
**1 or 200 threads per bucket**. Evaluation results were **ten-run means**
([IEEE TC 2024, §V-E/Figure 11](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
This measures contention isolation, not update downtime. Controls below separate
that benefit from evolution of already-private code/state; no pipe speedup is predicted.
vBPF's **up to 3.9× lower lmbench latency/29% higher PostgreSQL throughput** bypassed
another tenant's sysdig, measuring interference reduction
([OSDI 2026, §6](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
With sysdig co-located, vBPF instead added **up to 5.18% select latency** over native
eBPF. The evaluation used Linux 6.12/Ubuntu 24.04, a 2.00 GHz Xeon Gold 6330/512 GB,
and dedicated cores for single-thread microbenchmarks
([OSDI 2026, §§6–6.1](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
Compare matched tracing work as well as tenant bypass; avoiding unrelated work does
not measure implementation-version routing or state migration cost.
None predicts eBPFOS density/routing cost. Measure shared unchanged programs,
changed code, per-view tables, retained versions, BTF and ledger memory separately.
Use native Linux with the same namespace/resource limits as the configuration
control; measure update/routing cost separately from those existing mechanisms.
Independent implementations do not themselves establish lower container overhead,
resource isolation or preserved permission decisions.
Report peak charged memory and pressure per source owner as well as total bytes.
Uncharged or updater-charged preparation cannot be counted as improved tenant density
without reporting that changed attribution and its resource cost. Temporary old/new
coexistence can consume an existing memory budget even when the final layout shrinks.
Charge observer discovery/rebinding and retained callback/queue storage separately
from task routing. Zero sleeping callers does not establish zero migration work;
vary persistent interest count independently of pipe count. The cited epoll lifetime
contracts supply no numeric replacement-cost bound.

**Demonstration.** Run two admitted views concurrently and change only one task's
view; keep its original pipes, then create new ones. Distinguish task-entry selection
from retained-object dispatch. Relayout one proven-private pipe family while the other
continues; pass its fd across views and verify owner operations, waits and release.
For different Linux releases, use §1's actual-revision and semantic-migration controls.
Transfer buffers by splice/tee, close the source first, and test shared-page lifetime
and format compatibility. On the minimal kernel use BusyBox fork/exec/dup groups and,
once admitted, an SCM_RIGHTS helper: exit the sender before receive and retain a
MSG_PEEK alias. Reverse-update after candidate work; preserve bytes/EOF/notifications
and unaffected-view tail latency. Reject an unproven shared-global variant and raw
access to another layout. Two cohorts do not establish container isolation; same-layout
views do not establish private-layout evolution.
Use matched controls to isolate that distinction: first run both cohorts with the
same implementation/layout and the same private-object allocation, then replace
only one cohort's implementation/layout while preserving its retained objects.
Keep workload, CPU placement, offered load and resource limits fixed. Include an
unchanged same-source republication to measure transition cost without an algorithm
change, and compare native implementations separately. Vary unrelated-cohort load
while reporting candidate-cohort benefit and unaffected-cohort tail latency. A
faster run caused only by assigning separate objects/queues demonstrates resource
partitioning, already represented by vKernel, rather than live implementation
evolution. Pipes are naturally separate objects; do not manufacture a shared FIFO
between unrelated clients and credit its removal as a versioning capability.
Add a same-prototype ops target through an admitted initializer/store/registration:
exercise retained old targets and new objects through the republished dispatchers.
Failed preparation must leave old bindings usable and new targets unreachable.
Measure unaffected-view pause and dispatch cost as the live target set grows;
a one-target direct-call result does not establish multi-version routing cost.
Register an admitted waitqueue callback before changing future task-entry selection;
wake it from a CPU running the other view, after the pipe's creator exits. Check the
retained callback and object version, not the interrupted task's view. Pipe wakeups and
shared pages fit the first milestone; delayed device completions and merged-request
attribution require a later admitted I/O closure.
Do not dispatch a shared object's raw layout access once per attributed tenant.
With admitted exports, duplicate a pipe endpoint before changing one caller's view;
set `O_NONBLOCK` through one alias and observe both the flag and empty-pipe behavior
through the other while a writer remains open. Set `FD_CLOEXEC` on only one descriptor
and check the other remains unchanged. Use ordered steps so scheduler choices do not
masquerade as alias failures.
These controls require the corresponding flag/dup closure to be admitted; exercising
only the pipe's data methods does not establish shared-file metadata compatibility.
On the minimal kernel repeat after BusyBox fork/exec, including successful versus
failed exec and final close. Once a regular-file closure is admitted, alternate
parent/child reads of one inherited file and check a single advancing offset across
views; pipes themselves are not seekable. Charge any required generic-VFS closure
expansion and retained version memory. Preserving these existing semantics supports
the combined replacement claim; it is not itself a new POSIX capability.
For the later container result, admit the required namespace, credential and
accounting closures. Hold the implementation view fixed while exercising supported
context changes, then change only the implementation view under an unchanged
context. Transfer an open file and retain a callback after creator exit; check the
source operation's actual caller/file-credential choice and resource ownership
against a matched native oracle. Include an allowed and a denied operation with
different security contexts; retaining owner code must preserve both decisions.
Distinguish cgroup-namespace reassociation from actual cgroup movement and test their
source-defined effects separately. Report unsupported container mechanisms and the
expanded admission scope; process-view routing remains the first pipe milestone.
For an admitted memory-controller configuration, create/fill a pipe in one cgroup,
move its task to another, and pass the endpoint across views while retaining its
existing storage. Compare old and newly instantiated charge ownership with native
Linux, then change only the implementation view. Exercise preparation/abort and
retirement from an updater in a third group; retain a callback or shared destination
past creator exit. Record allocation owners/scopes, releases, per-group current/peak
usage and pressure events, accounting for unrelated allocations and delayed freeing.
Repeat with constrained preparation budgets and failed candidate allocation; verify
preserved byte progress and bindings, while reporting any reclaim/throttling or
allocation failure rather than expecting a fixed error for every memory-limit case.
These tests require the full configured accounting/allocator closure; private buffer
fixtures and task-view routing do not establish them.
For an admitted epoll integration, register a pipe and its duplicated endpoint with
distinct user-data tokens before switching views; initially leave no task in
`epoll_wait`. Close one registered descriptor while retaining the alias, reuse its
number for a different pipe, and compare readiness, tokens and final-close cleanup
with ordered native runs. Never identify an interest by the current descriptor
table's contents alone. Then migrate the observed pipe's queues with pending and
absent readiness, keeping the observer in another view; wake it only after cutover.
Include abort during rebinding, edge-triggered delivery and separately one-shot
disable/rearm, comparing permitted event sequences and byte progress rather than
expecting one notification per write. Check final deletion/close after old queue
storage is reclaimed. Discovery must cover `eppoll_entry->whead` and its removal
path, not merely the list node copied with a waitqueue. This expands the admitted
pipe/observer closure; a harness-owned callback is only a preliminary diagnostic.
Preserving an application-owned epoll interest supports replacement correctness;
it does not by itself demonstrate §3's version-owned capability teardown.

## 7. Live component regrouping without changing authority (added)

**Prior work and delta.** Knit merged configured C components for compiler inlining;
Clack configurations were resolved at link time, with dynamic linking future work
([OSDI 2000, §§5.2, 6, 8](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
Click generated direct-call element classes, but its combination-element optimization
used programmer-written elements and replacement patterns
([ASPLOS 2002, §§6.1–6.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
Click also hot-swapped configurations; state transfer required explicit element support
and matching names, while failed initialization left the old router running
([ACM TOCS 2000, §2.6](https://pdos.csail.mit.edu/papers/click:tocs00/paper.pdf)).
FlexOS configures component placement, hardware isolation and sharing at build time
using abstract gates and shared-data annotations; its isolation granularity is itself
a safety/performance choice
([ASPLOS 2022, §§2–3](https://owl.eu.com/papers/flexos-asplos22.pdf)).
LibrettOS already switches applications between network-server and direct-I/O modes
using the same NetBSD rump code and VM isolation. TCP/IP state stays with the
application; changing interfaces preserves its IP and relies on TCP retransmission
for in-flight packet loss. Its prototype does not implement `fork` or POSIX pipes
([VEE 2020, §§3.3, 4.2](https://ssrg.ece.vt.edu/papers/vee20-librettos.pdf)).
The proposed delta is **generic live regrouping of unchanged-Linux functions while
preserving individual authority, state and retirement contracts**. Component flattening,
configurable isolation, direct-call specialization and live path reconfiguration
already have precedents. eBPFOS groups must remain independent of field authority;
merging away an isolation boundary is not evidence of this property.

**Needs.** Standard LLVM rebuild/linking and coordinated publication of direct callers
and inlined/duplicated owners. Preserve each original function's rights rather than
assigning the group's union; the unresolved stock field-policy representation in §4
also constrains this claim. Rebind effects to original semantic owners after merge/split,
without replaying initialization or duplicating registrations. Preserve retained objects,
callback payloads and typed dispatch targets. Smaller groups need not yield smaller
replacement closures: a layout change still covers every accessor and containing layout.

**Benefit.** Recover hot-edge inlining or reduce a code update's actual rebuild/drain scope.
Cross-component calls are already bound direct calls in the design; regrouping cannot
claim savings from removing a per-call lookup that is absent. Knit flattening cut Clack
router-graph cost **2,411→1,574 cycles (35%)** on 200 MHz Pentium Pro/64 MB/OSKit;
manual 24-to-2 component rewriting alone reached **1,897 cycles**, measured from graph
entry to exit rather than end-to-end networking
([OSDI 2000, §6, Table 1](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
Click's combined-element,
fast-classifier and devirtualization passes together cut forwarding cost
**1,657→1,101 ns (34%)**, excluding device costs, on 700 MHz Pentium III/Linux 2.2.16/
64-byte UDP; overlapping improvements cannot be added
([ASPLOS 2002, §§8.1–8.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
This is not a regrouping-only gain.
FlexOS's Redis GET test lost **11% throughput** isolating LwIP, versus **over 43%**
isolating the scheduler, with two MPK/protected-stack compartments and no hardening
(2.2 GHz Xeon Silver 4114, QEMU/KVM). Splitting LwIP from the scheduler cost little
more than keeping them together: communication placement matters, not group count
([ASPLOS 2022, §6.1](https://owl.eu.com/papers/flexos-asplos22.pdf)).
LibrettOS measured **56 ms server→direct / 69 ms direct→server** switching in an
Nginx 1.8.0 test at concurrency 20, on dual 2.2 GHz Xeon Silver 4114/96 GB/Xen 4.10.1/
NetBSD 8.0/10GbE. These are interface-mode switch costs without general code/layout
migration; they predict no eBPFOS pause
([VEE 2020, §5, Table 3/§5.5](https://ssrg.ece.vt.edu/papers/vee20-librettos.pdf)).

**Demonstration.** Merge/split admitted pipes under retained data/waits, then replace
a shared/inlined helper in each partition. Keep source, layouts and algorithms fixed
to isolate grouping. Require admitted legal export calls before/after, and rejection of
a direct store outside the original caller's rights even when its writer joins the group.
Check every affected body's update/drain and abort preserving bytes/notifications;
count registrations and retained targets through repeated merge/split. Compare matched
native LTO, fixed split, fixed merged and live-regrouped closures. Report cycles, code
size, actual call edges/inlining, rebuilt/admitted/drained bodies and total preparation/
retirement cost. Include admission failure that leaves the old eBPF grouping usable.
Measure operation gaps during cutover; retaining an application or connection does
not establish continuous progress. Pipes must preserve their byte/return/wake contract;
packet loss hidden by transport retry is not an equivalent demonstration.
Separate code-only updates from layout updates; nominal group count proves neither
a smaller safety unit nor a smaller update closure.

## 8. Instrumented variants of any function on demand

**Prior work and delta.** KernInst instrumented running Solaris
([OSDI 1999](https://www.usenix.org/legacy/events/osdi99/full_papers/tamches/tamches_html/tamches.html));
DTrace provided nonblocking probes with separate tracing storage and drop accounting
([USENIX ATC 2004](https://www.usenix.org/legacy/events/usenix04/tech/general/full_papers/cantrill/cantrill.pdf)).
It also supported speculative tracing: retain intermediate events, then commit or
discard them when a later return reveals whether the operation was interesting.
Capturing a failing call's earlier path on demand is therefore established
([USENIX ATC 2004, §8](https://www.usenix.org/legacy/events/usenix04/tech/general/full_papers/cantrill/cantrill.pdf)).
Linux tracepoints already toggle runtime probes and use static keys/jump labels to
avoid conditional branches when testing whether a probe is enabled
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/trace/tracepoints.html)).
Kprobes already supports observations within function bodies, not just existing hooks;
it rejects blacklisted locations and does not find every inlined instance
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/trace/kprobes.html)).
Linux function-graph tracing already reports entry/return duration and optionally
return values, with controls for counting scheduled-out time and nested-call time.
Its documentation distinguishes buffer loss from graph-stack-depth overruns
([Linux 6.12 ftrace guide](https://docs.kernel.org/6.12/trace/ftrace.html)).
KCSAN already enables/disables analysis at runtime and filters reports by function;
its function/compilation-unit instrumentation exclusions are build-time controls.
Report filtering is therefore a prior on-demand selection capability, distinct from
regenerating a function body without access instrumentation
([Linux 6.12 KCSAN guide, Selective analysis/DebugFS interface](https://docs.kernel.org/6.12/dev-tools/kcsan.html)).
Lockdep already checks lock-class dependencies, IRQ usage and nested subclasses.
Its documented locking-correctness argument is conditional on observing the relevant
single-task acquisition chains and on validator/context assumptions; it is not a
claim about all unobserved paths
([Linux 6.12 lockdep guide, Lock-class/Proof of 100% correctness](https://docs.kernel.org/6.12/locking/lockdep-design.html)).
DataCollider sampled kernel accesses using code/data breakpoints and value-change
checks ([OSDI 2010](https://www.usenix.org/events/osdi10/tech/full_papers/Erickson.pdf)).
Split Kernel selected hardened functions per process
([CCS 2014](https://research.ibm.com/publications/a-tale-of-two-kernels-towards-ending-kernel-hardening-wars-with-split-kernel));
PartiSan precompiled instrumented/plain function variants and selected them at runtime
([RAID 2018](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
BoKASAN loaded into a running native Linux kernel without a KASAN build, using
allocator hooks and page-fault/single-step instrumentation for selected processes'
slab allocations. Stack/global sanitization remained unsupported
([USENIX Security 2023, §§3–4, 6](https://www.usenix.org/system/files/usenixsecurity23-cho.pdf)).
The proposed delta is **regenerated, admitted Linux implementation variants with fixed
authority, state and retirement contracts**, including affected inlined bodies.
On-demand internal observations and selective kernel sanitization are already possible;
“any function” is a coverage target subject to admission and instrumentation-context
requirements. Native hooking/emulation is a comparator, not a product mechanism.

**Needs.** Generic instrumentation, fixed original-function rights, an admitted
nonrecursive telemetry closure and bounded buffers. Logging cannot grant a replacement
extra field writes; prove telemetry authority/delegation separately. Preserve entry
ordering: Linux prohibits ordinary instrumentation outside marked ranges before RCU
starts watching or after it stops
([Linux 6.12 entry guide, 2024](https://docs.kernel.org/6.12/core-api/entry.html)).
No sleeping in non-sleepable entries. BPF ringbuf reservation can fail in NMI because
its lock is unavailable even with free space; committed later records wait behind an
unfinished earlier reservation
([Linux 6.12 ringbuf guide, 2024](https://docs.kernel.org/6.12/bpf/ringbuf.html)).
Compile telemetry support too; existing native tracing is only a separate baseline.
Histories need allocation/copy/release coverage and retained metadata; uninstrumented
boundaries can leave incorrect KMSAN shadow/origin metadata
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/dev-tools/kmsan.html)).
Preactivation history is unknown; task admission does not establish IRQ/NMI coverage.
PartiSan retained allocation metadata maintenance even in unchecked variants; selective
ThreadSanitizer access instrumentation could miss a race involving an unchecked function
([RAID 2018, §§6.1, 8](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
Diagnostic metadata can outlive diagnostic code. Preserve bookkeeping across view changes,
descriptor transfer, creator exit and asynchronous access until tracked objects drain;
selected task entries alone do not cover these accessors.
For lock-order diagnostics, cover acquisitions/releases in the participating callers
and callbacks, preserve held-lock state at activation, and map migrated lock instances
to justified logical classes/subclasses. The observed dependency graph is a separate
diagnostic state, not the BTF field census or the switcher's registration ledger.
Specify which old/new histories can participate in the same diagnostic model; address
reuse must not merge unrelated classes or erase a still-live dependency. These are
requirements for using the existing compiled diagnostic, not a new admission verifier.
For sampled races, KCSAN can infer a value-changing conflict of unknown origin when
the other thread is uninstrumented; that does not identify the missing accessor.
Its weak-memory model also explicitly leaves some required ordering unchecked
([Linux 6.12 KCSAN guide, Error reports/LKMM relationship](https://docs.kernel.org/6.12/dev-tools/kcsan.html)).
Report observed conflicts, attribution and model coverage separately from proven
ordering and service correctness. Ordinary branch/occupancy recording has fewer
history obligations than either diagnostic; the F=5 score covers that bounded case.
Observation needs its own consistency contract. Preserve the code/layout identity
needed to decode records after replacement and address reuse; keep that decoding
information until outstanding records drain. State the pairing rule when activation
starts inside an existing call or a sleeping call resumes under a new implementation:
an observed suffix is not a complete old/new invocation history. For durations,
separate elapsed, scheduled-out and nested-call time. Linux ftrace's default local
clock can be unsynchronized across CPUs, whereas its global clock trades some speed
for synchronization
([Linux 6.12 ftrace clock/options guide](https://docs.kernel.org/6.12/trace/ftrace.html)).
Clock order alone does not establish causality or a consistent multi-field snapshot.
Record pipe invariants at a source-defined consistent point, or label observations
as intermediate states; an admitted load can still observe a legitimate partial update.

**Benefit.** Observe behavior without restart. Historical repeated-hit kprobe samples
report **0.99 µs unoptimized/0.06 µs optimized** on a 2.33 GHz Xeon E5410/x86-64;
these are simple-handler microbenchmarks, not current pipe costs
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/trace/kprobes.html)).
KCSAN documents **5× boot slowdown/2.8× fast-path-only slowdown**, eight CPUs
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/dev-tools/kcsan.html)).
DataCollider detected races at **under 5% boot/shutdown overhead** in a two-processor,
512 MB x86 Windows 7 VM; the 2.4 GHz Core2-Quad host limited the guest to 50% processing
resources. This is sampling-dependent detection, not a complete race check
([OSDI 2010, §4.3](https://www.usenix.org/events/osdi10/tech/full_papers/Erickson.pdf)).
KFENCE defaults to **2 MiB/255 objects with 4 KiB pages**, selecting guarded allocations
rather than retroactively guarding old objects
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/dev-tools/kfence.html)).
PartiSan reduced geometric-mean ASan overhead **103%→33%** on SPEC CPU2006 integer reference workloads,
with PGO in all variants, a 1% expected-cost budget, and three-run medians on
Xeon E5-2660/64 GB/Ubuntu 14.04. ASan without checks still cost **27%**; these
are userspace sampling/bookkeeping costs, not complete checking or kernel gains
([RAID 2018, §6, Table 3](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
BoKASAN's LMbench `open/close` cost **2.184→2,076 µs** versus baseline while `write`
cost **0.338→0.349 µs**, on Linux 4.19 in one-vCPU/4 GB KVM guests hosted by
dual 2.4 GHz Xeon Gold 6148/384 GB. Selectivity and access pattern dominate cost;
fuzzing throughput does not predict application overhead
([USENIX Security 2023, §5, Table 7](https://www.usenix.org/system/files/usenixsecurity23-cho.pdf)).
That open/close case costs about **950×** baseline; the paper attributes it to many
memset-like accesses causing repeated page faults. Measure enabled
cost by actual access/event pattern, rather than extrapolating from its cheap `write`
case ([USENIX Security 2023, §5.2](https://www.usenix.org/system/files/usenixsecurity23-cho.pdf)).
These costs predict no eBPFOS gain.
KCSAN's dynamic report filter establishes no particular reduction in instrumentation
cost. Measure runtime-disabled and report-filtered checks separately from regenerated
plain bodies; charge metadata maintenance and diagnostic-model migration where required.

**Demonstration.** Switch admitted pipes to branch/occupancy recording, including all
inlined instances. Compare plain, disabled/enabled and retired variants with separate
native kprobe/tracepoint baselines recording matched events. Measure preparation,
pause, per-event/app cost and coverage. Delay consumers/producers: count attempted,
published, discarded/dropped and consumed events, preserving progress and bytes/errors.
Retain records through retirement; unchanged field violations must still fail admission.
Test IRQ/NMI loss/ordering only once those contexts are admitted. For provenance,
retain preactivation/new pipes, disable before close and reuse addresses; report missing
history and metadata lifetime. State race detection/attribution coverage; absence of
reports does not prove race freedom. Admitted tracepoint registration/removal uses §3's
callback/payload handoff controls. Existing-hook activation and regenerated body
instrumentation are distinct controls, neither an unconditional coverage guarantee.
For diagnostic detection, compare admitted faults within existing authority, such as
wrong legal counter values, against matched observation coverage/sampling. Bounds/field
mutants rejected before execution are admission evidence, not runtime detections.
Switch task views and transfer tracked descriptors to a plain caller; remove checks
while objects remain live, retain required bookkeeping, and measure its residual cost
through last release. Do not report sampling savings as full diagnostic coverage.
Start recording while a pipe call is blocked, replace/resume it, and disable recording
before another call returns. Decode retained records after old-code retirement and
object-address reuse; distinguish complete pairs, partial histories and lost records.
Use an admitted error-return path to compare unconditional recording with retaining
only failing-call histories, including temporary-buffer/drop costs; conditional retention
is a DTrace precedent, not a new capability. Wake a blocked reader on another CPU
and report both elapsed latency and the chosen execution-time accounting. Compare
observations at invariant boundaries with deliberately intermediate observations,
without calling legitimate transient state corruption. A correct byte-stream result
does not by itself validate the trace decoder, pairing or duration calculation.
For an expanded, admitted diagnostic closure, compare KCSAN runtime-off, report-filtered,
instrumented and regenerated-plain cases on the same access workload. Instrument one
side and both sides of a controlled conflicting-access case; distinguish attributed,
unknown-origin and missed reports over repeated sampling windows. Preserve the source's
atomic/barrier annotations rather than treating all overlapping accesses as bugs.
For lockdep, exercise nested pipe locking through admitted source paths, activate only
at a point with recoverable held-lock state, and retain diagnostic classes through
object migration and reuse. Report acquisition-chain coverage and bookkeeping cost;
an incomplete observation window or silent report filter does not establish locking
correctness. These expanded closures are later experiments, beyond the first branch/
occupancy-recording switch; native diagnostics remain separate comparison runs.

## 9. Profile-guided re-optimization while code runs

**Prior work and delta.** KernInst reordered hot/cold functions and blocks in
unmodified running Solaris; indirect-only callees were excluded from its optimization
group ([Workshop on Binary Translation 2001, §§2, 6.4](https://research.ac.upc.edu/pact01/wbt/tamches.pdf));
Morpheus optimized/reverified running BPF IR
([ASPLOS 2022](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Linux AutoFDO samples then rebuilds ([Linux documentation, accessed 2026](https://docs.kernel.org/dev-tools/autofdo.html));
Linux Propeller samples an already optimized kernel, then recompiles/relinks using
block-layout profiles, including layout across functions. Its documented pipeline
adds another training round on top of AutoFDO/ThinLTO or instrumented FDO
([Linux documentation, accessed 2026](https://docs.kernel.org/dev-tools/propeller.html)).
BOLT optimizes linked vmlinux and repackages the boot image
([LLVM documentation, accessed 2026](https://github.com/llvm/llvm-project/blob/main/bolt/docs/OptimizingLinux.md)).
Propeller's compiler/linker approach already avoids binary disassembly and supports
distributed preparation; source-level layout optimization is not itself the delta
([ASPLOS 2023, §§3–4](https://snehasish.net/assets/pdf/shen-asplos23.pdf)).
Stale Profile Matching already matches changed basic blocks and infers frequencies
to reuse older profiles in BOLT; cross-revision profile reuse is not a new capability
([CC 2024, §§3–4](https://arxiv.org/pdf/2401.17168)). Its native post-link implementation
is a comparison, not permission to rewrite admitted eBPF or native JIT output.
Alive2 already validates LLVM optimization refinement using SMT, including return
values and memory. Its loop unrolling bounds coverage; a successful bounded check
can miss failures requiring more iterations
([PLDI 2021, §§5, 7](https://web.ist.utl.pt/nuno.lopes/pubs/alive2-pldi21.pdf)).
The current project explicitly excludes interprocedural transformations
([Alive2 README, accessed 2026](https://github.com/AliveToolkit/alive2)).
Automatic optimization checking itself is therefore established. It supplies neither
Linux wait/effect migration nor a general live-replacement correctness argument.
The proposed delta is **automatically compiled Linux closures with closed typed dispatch,
fixed authority and live state/effect retirement**. Online native optimization and
reverified BPF optimization have precedents; this should not define the paper.

**Needs.** Profiles mapped to the executing body and candidate IR, standard LLVM and
stock verifier/JIT; attribute samples before retired PCs are reused. Older frequency
data may remain usable through supported matching/remapping: profile age alone
does not invalidate a semantics-preserving code-only optimization. Report unmatched
or discarded data and charge remapping, collection, preparation, interference and
overlap. Distinguish changed code mappings from changed workload distributions;
neither establishes that an unobserved path is impossible. LLVM branch weights
encode relative likelihood in successor order, so transformations changing that
order must maintain their meaning
([LLVM metadata documentation, accessed 2026](https://llvm.org/docs/BranchWeightMetadata.html)).
Compiler acceptance of a profile does not establish accurate attribution or a
profitable candidate. Source-valid conditions for feature removal/layout
specialization remain separate from frequency estimates. Branch weights alone do
not establish final native layout; x86 BPF JIT iterates native instruction sizes/offsets
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/arch/x86/net/bpf_jit_comp.c)).
Distinguish compiler placement from separate-image allocation. BOLT is a native control,
not a product path for rewriting admitted bytecode/JIT output. Optimize only resolved
dispatch targets; hot-target frequency cannot remove legal cold targets. Separate
CPU work from blocking latency and include collection's effect on the observed workload.
Use both compilation-time and layout-training costs in the native comparison;
the Propeller baseline is an optimized build followed by a further training/relink
round, not a single generic `-O3` build. Report actual JIT image placement and
instruction-cache/branch behavior where counters work; successful IR relayout does
not prove the stock JIT reproduces a native linker's cross-function layout.
Separate stock memory/context/authority admission from semantic preservation of the
optimization. Standard translation validation can diagnose supported intraprocedural
IR changes; record the checked input domain, loop bound, modeled instructions and
unsupported/timeout outcomes. Validate against IR from before the optimization;
profile-derived assumptions inserted into both sides would merely assume the
specialization condition that §2 still needs to justify. Source-valid guards or
invariants must cover the candidate's actual use interval.
Do not model kernel operations as pure to erase effects from the comparison.
An LLVM refinement result covers its modeled IR semantics; source lowering,
atomics/volatile accesses, stock JIT code and live migration remain separate
obligations. Offline compiler diagnostics are not an alternative admission mechanism
([architecture's correctness boundary](../../design.md#what-is-proven-and-how)).
Preparation and validation failures must leave the currently published graph valid.
After a candidate runs, a performance fallback is a new update of current state,
preserving its completed I/O and registrations; an old checkpoint is not a rollback
of those externally visible effects. Per-view rollout has §6's shared-state limits.

**Benefit.** Adapt to phases. KernInst's ten concurrent wget clients, each fetching
34 files/about 28 MB, completed in **36→33.6 s** on Solaris 7/440 MHz UltraSPARC-IIi.
Its default block-profile interval was **20 s per visited function**; the speedup
does not establish recovery of profiling cost
([WBT 2001, §§2.1.2, 6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus's worst-case Katran preparation took **569 ms analysis/instrumentation/map
work +151 ms codegen +6.1 ms injection**. The optimizer ran on a separate core;
tests used Linux 5.10.9/dual Xeon Silver 4210R at 2.4 GHz, with single-core 64-byte
XDP traffic. Low-locality NAT lost **about 6% throughput** through invalidation;
disabling conntrack-table optimization removed that degradation
([ASPLOS 2022, §§6, 6.3–6.5](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
LLVM's kernel BOLT guide reports **2% database TPS improvement** over PGO/LTO,
with about **40% of execution time in the kernel**; hardware and full database
configuration are unspecified. Its separate **up-to-5% kernel-performance** statement
is an expectation, not a measured BusyBox gain
([LLVM documentation, accessed 2026](https://github.com/llvm/llvm-project/blob/main/bolt/docs/OptimizingLinux.md)).
Propeller reported **7.3% Clang wall-time improvement** and **1% mean MySQL
transaction-latency improvement** across five sysbench workloads, over instrumented
PGO/ThinLTO. The x86/Linux evaluation used identical hardware profiles for Propeller
and BOLT; Clang profiles were collected on Skylake. These are userspace results
([ASPLOS 2023, §§5–5.4, Table 3](https://snehasish.net/assets/pdf/shen-asplos23.pdf)).
These results predict no kernel-wide gain or eBPFOS break-even interval.
Stale Profile Matching's HHVM production A/B comparison used consecutive releases
built with O3/LTO/compiler PGO. With **64% stale samples**, ordinary stale-profile
BOLT improved performance **3.1%**, versus **4.5%** with matching and **5.7%±0.2%**
with fresh profiles, all over the non-BOLT baseline. Matching recovered **0.79 of
the fresh-profile benefit**, not a 79% application speedup. Matching 21K HHVM
functions took **under 20 s** in its processing evaluation; neither figure predicts
a live kernel update's cost or benefit
([CC 2024, §§4.1–4.4](https://arxiv.org/pdf/2401.17168)).
Alive2's 2021 LLVM-unit-test deployment reported **47 new miscompilation bugs**,
with **28 fixed** by publication; running the suite took **about 2.5 h** on an
eight-core Intel workstation. These are diagnostic counts and whole-suite cost,
not a kernel coverage rate, execution speedup or per-candidate latency estimate
([PLDI 2021, §8.2](https://web.ist.utl.pt/nuno.lopes/pubs/alive2-pldi21.pdf)).

**Demonstration.** Alternate small pipe handoffs and bulk transfers, collect admitted
counters or working KVM hardware samples, rebuild/switch and sweep phase length. Compare fixed generic,
application-native PGO, pooled-native PGO, native BOLT and live eBPF. Report emitted
code/cycles/text, net lifetime work, preparation interference and break-even.
Include native AutoFDO/ThinLTO plus Propeller where the target toolchain/PMU supports
it, using matched collection rounds and CPU budgets. Separate kernel CPU savings
from total BusyBox completion time; vary the amount of userspace work between pipe
operations. This resolves whether code-layout gains survive application-level costs.
Use equal CPU budgets, including optimizer cores; add collection-only and separately
trained phase-specific fixed variants. Report advance preparation separately from online learning.
Compare fresh profiles, older correctly mapped profiles, supported remapping and
no profile after changing the pipe implementation. Keep old objects/callbacks live:
samples belong to their executing body, even when the task's current view has
changed. Delay sample-buffer consumption across retirement/address reuse and
report mapped, unmatched and discarded records; do not assign old PCs to new code
by function name alone. Use the same stale-profile comparison for native controls
where supported. Test on held-out workload intervals/seeds, including legal cold
paths; report profile mismatch/distribution drift separately from specialization
condition invalidation. Charge collection and remapping even for discarded data.
Change phase before compilation finishes and rapidly invalidate assumptions: measure
discarded candidates and a decision to keep generic code. Compare total completion time
for identical work from collection onset, plus application/optimizer CPU time and
unaffected-view tail latency. Concurrent preparation time is not all stop time.
Repeat with BusyBox on the minimal kernel. Admit cold errors before publication;
a faster steady-state variant or branch-weight annotation alone is insufficient.
For supported code-only transformations, retain pre/post-optimization IR and report
standard translation-validation diagnostics separately from stock admission and KVM
results. Add a memory/field-safe negative control changing a cold pipe error or byte
count: admission alone may accept it, while a suitable semantic check or differential
case should expose the mismatch. Include solver timeout/unsupported cases without
calling them validated. Charge validation CPU/time to candidate preparation.
Exercise a candidate that passes the configured checks but regresses on a later
workload phase. Switch back after successful transfers and new registrations;
verify current bytes, progress and retained callback lifetimes, not restoration of
the pre-candidate snapshot. Compare variants on separate equivalent objects/runs:
executing both against one live pipe consumes input and causes effects twice, so it
cannot serve as a transparent oracle. Report detection delay, extra work and preserved
progress during fallback alongside any steady-state gain.

## 10. Live kernel data-layout diversification (added)

**Prior work and delta.** MINIX variants migrated permuted OS-process layouts,
including interior pointers; ambiguous unions/hidden pointers required annotations
([USENIX Security 2012, §6](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
Linux RANDSTRUCT already randomizes selected types at compile time
([Linux 6.12 Kconfig, 2024](https://github.com/torvalds/linux/blob/v6.12/security/Kconfig.hardening)).
SALADS repeatedly shuffled selected Linux object instances through instrumented
accesses; casts, escaped field pointers and external APIs could force fields/objects
back to their original layout and prevent further randomization
([ESORICS 2015, §§3.2–3.4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
SALADSPlus changed protected-type selection at runtime, using access counters and
a write-preferring lock to drain instrumented accesses before relayout
([Cybersecurity 2018, Design and implementation](https://link.springer.com/article/10.1186/s42400-018-0003-x)).
The proposed delta is **stock-admitted regenerated Linux accessors and coordinated
epochs**, not live state-preserving randomization itself. Shared-layout epochs offer
less instance diversity than SALADS; private views diversify families only after
proving access boundaries.

**Needs.** Generic relayout, complete aliases/accessors and preserved field meaning/
authority, including interior pointers and containing/allocation/copy layouts;
exclude fixed ABIs/raw-offset dependencies. Shared types change globally. A field
pointer cannot retain its old offset after migration; preserve its logical target or
reject the change. State what layout information the attacker can obtain, when it
becomes stale, and which operations remain possible with enforced function rights.
Out-of-authority stores are already inadmissible under the proposed safety contract;
diversification needs a marginal benefit against a specified residual attack.
Authorized logical corruption remains possible.

**Benefit.** Refresh representation without losing state. SALADS's 23 selected Linux
2.6.23.1 structures, access threshold 5, cost **6.7–28.8% lmbench overhead
(16.7% average)** and **8.6% extra boot memory averaged over three boots**, on
Core i5/4 GB. Its rootkit evaluation included both blocked attacks with a healthy
kernel and kernel panics; these outcomes do not establish containment
([ESORICS 2015, §§4.2–4.4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
MINIX rerandomization averaged **272 ms without/297 ms with full internal-layout
coverage** over its OS processes. Round-robin replacement of one process every
second cost **42.7% SPEC CPU 2006/51.9% devtools runtime overhead**, on a
12-core 1.9 GHz Opteron/4 GB system with OS and benchmarks instrumented
([USENIX Security 2012, §§7–7.1](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
These are different mechanisms/workloads, not eBPFOS pause estimates. Fixed epoch
offsets might reduce access instrumentation, but unchanged/native RANDSTRUCT controls
are necessary; no eBPFOS prevention rate is known.

**Demonstration.** Reorder admitted internal pipe fields under data/poll/waits; compare
unchanged, one-time and repeated relayout with otherwise identical source/algorithms.
Retain interior wait/list pointers, aliased descriptors and callback payloads across
switches and failed preparation; check native abstract state and eventual release.
Report moved/excluded fields and the complete rebuilt accessor closure, not nominal
type size or factorial field-count entropy. Sweep renewal interval and live-object
population; measure total work, preparation, pause, retirement and peak memory.
Later security tests need the same admitted baseline with diversity disabled, and
stale-information versus fresh-layout and permitted-field-corruption controls.
Distinguish admission rejection, exploit failure, corruption and service loss.
The first milestone establishes migration mechanics, not security effectiveness.

## 11. Function-granular fault containment and micro-reboot

**Prior work and delta.** Nooks isolated/reconstructed Linux extensions with
domain-local heaps, page-table protection and wrappers tracking kernel objects;
seven of eight isolated extensions required no source changes
([SOSP 2003, §§4–5](https://nooks.cs.washington.edu/nooks-sosp.pdf)).
Unchanged extension code with local recovery is therefore established.
SafeDrive combined annotated C static/run-time pointer checks with resource compensation/restart;
its nested-call unwinder completed healthy kernel frames while skipping failed driver
frames, with CPU-local cleanup before deferred cleanup
([OSDI 2006, §§3–4](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Shadow drivers replayed configuration behind class-specific proxies, requiring
transient fail-stop faults; outstanding requests could duplicate or be cancelled
([OSDI 2004, §§4.3–4.5](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/)).
Microreboot required crash-only components, separate important-state stores,
no direct cross-component pointers, and retry/compensation rules
([OSDI 2004, §§2–3](https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html)).
Akeso rolled back requests and recorded read/write dependencies, excluding device
interaction; rollback after a syscall's return could require killing its process
([ASPLOS 2009, §§4, 7](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf));
Membrane restarted Linux filesystems with checkpoint/replay/unwinding
([FAST 2010](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
Otherworld microrebooted Linux 2.6.18 into a crash kernel and resurrected applications;
automatic socket/pipe resurrection remained future work
([EuroSys 2010, §§3.7, 7](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf)).
CuriOS kept client-related state in protected Server State Regions outside a server's
private heap. Write access lasted for a request; service-provided recovery routines
rebuilt server state from surviving regions. Concurrent requests could expose several
clients' regions under shared mappings
([OSDI 2008, §§4.2–4.3](https://www.usenix.org/legacy/events/osdi08/tech/full_papers/david/david_html/index.html)).
The distinction for eBPFOS is consequential: static permission to write a field does
not establish which clients' instances are reachable or supply a reconstruction routine.
RedLeaf used safe Rust domains, reference ownership, proxy continuations and
component-specific reconstruction; mutable cross-domain references moved ownership
rather than being borrowed ([OSDI 2020, §§3–4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
Linux 6.12 also supports explicit `bpf_throw(cookie)`: it terminates the program,
unwinds its stack, and supplies a return value or invokes a program-level exception
callback with the cookie. Its documented contract rejects outstanding tracked
resources and disallows calls from callbacks
([Linux 6.12 selftest API header, lines 173–196](https://github.com/torvalds/linux/blob/v6.12/tools/testing/selftests/bpf/bpf_experimental.h)).
Negative selftests cover throwing with a spin lock, an RCU read section or an
unreleased subprogram reference, and throwing from a timer callback
([Linux 6.12 negative test definitions](https://github.com/torvalds/linux/blob/v6.12/tools/testing/selftests/bpf/progs/exceptions_fail.c)).
These are source-level admission expectations, not tests executed by this workstream.
The implementation walks BPF frames to the program boundary and invokes the
exception callback; it does not roll back earlier stores
([Linux 6.12 implementation](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/helpers.c)).
Controlled abort/unwinding is therefore prior capability. It is not automatic
detection of arbitrary faults or reconstruction of a partially updated pipe.
Linux also supplies allocation/user-copy fault injection and `fail_function` for
functions marked `ALLOW_ERROR_INJECTION`. The documented eligibility requirements
are checked error returns and no unrecovered state changes before the first error
return, so callers can handle a skipped function
([Linux 6.12 fault-injection documentation](https://docs.kernel.org/6.12/fault-injection/fault-injection.html)).
The annotation is a reviewed contract, not a verifier proof of recovery.
This establishes a prior function-specific error-testing capability, not arbitrary
mid-function containment. Correctly handling an injected allocation failure through
existing Linux cleanup does not establish reconstruction of damaged subsystem state.
The proposed delta requires **automatic unchanged-Linux compilation and static
original-function authority, combined with actual state recovery and version retirement**.
Fine-grained C checks, compensation and restart have precedents; admission rejection
is prevention.

**Needs.** Detection, surviving state, commit/dependency handling, locks/references and
recovery continuations preserving Linux signatures/aliases/returns. Components are
groups, not restartable heaps. Recovery follows corrupted dependencies, potentially
beyond a call closure/view; field authority supplies neither instance isolation nor
correct values. A function legitimately updating shared global state can affect many
clients without violating its field rights. Declare how the recovery truth source
survives that fault and how its consistency is checked; a copy reachable by the same
faulty writes is not independent surviving state. The ledger supplies neither request
logs nor delivery/user commits;
migration cannot reconstruct consumed data/I/O. Unwinding must preserve healthy nested
calls and CPU/thread-local obligations before deferred teardown; releasing a lock alone
does not restore a half-updated invariant. Same-version restart cannot cure deterministic
bugs; bounded steps do not prove global progress. Post-admission instruction/memory
corruption needs a separate fault model. Injection into one named function is not
function-granular containment: identify which instances, clients and dependent state
that function can damage, and which remain usable without reconstruction.
Every abnormal exit needs a valid resource/continuation contract, including outer
frames that acquired resources before calling the failing function. A cookie-only
program callback supplies no automatic access to skipped frames' local cleanup state.
For eBPFOS, locks/reference counts represented as ordinary compiled data operations
also need source-level reasoning; stock tracking of BPF-managed resources cannot be
assumed to cover them. Use admitted compiled cleanup/recovery paths under the existing
L1 contract. A native BPF unwinding helper is comparison evidence, not evidence of
closure-complete compiled recovery or permission to weaken admission.
Specify separately a supported resource-error model, a transient permitted-state
corruption model and any execution-corruption model. Error propagation can preserve
the source's existing cleanup contract without a micro-reboot. Recovery of a damaged
invariant instead needs detection and a surviving reconstruction relation; replacing
the code alone supplies neither. Injection code and harness repair must remain
distinguishable from the admitted compiled detection/recovery implementation.

**Benefit.** Local recovery for a specified fault/state model. Nooks eliminated
**313 of 317 native crashes (about 99%)** in 2,000 matched trials per configuration,
400 per measured extension with five random errors per trial; four deadlocks remained.
Tests used Linux 2.4.18 in VMware, except e1000 on bare hardware. This is crash
avoidance, not a guarantee of preserved client state
([SOSP 2003, §§5.1–5.2](https://nooks.cs.washington.edu/nooks-sosp.pdf)).
Membrane recovered in
**22 ms with 800 sessions/25.2 ms with 100,000 log records**; VFAT failure-free sequential
writes cost **9.2% (18.5→20.2 s, calculated)**
([FAST 2010, §5](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
SafeDrive's 140 e1000 compile-time fault-injection runs avoided **44 would-be crashes**:
**10 detected statically/34 dynamically**, with **19 malfunctioning runs remaining**.
Tests loaded/configured the driver, downloaded/checksummed 89 MB, then unloaded it
on Linux 2.6.15.5; this is not 44 demonstrated run-time recoveries
([OSDI 2006, §5.1, Tables 3–4](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Failure-free 16-byte netperf UDP receive throughput fell **20.9→17.4 Mb/s (17%)**
on dual 2.4 GHz Xeon; kernel CPU utilization remained saturated at 50%
([OSDI 2006, §5.3, Table 6](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Akeso reported **97.2% survival of fatal faults injected only during logged intervals**
over five boot/login/Postmark runs (**35.4 faults before failure** on average), without
observed cross-thread rollback. Fault-free runtimes were **1.08–5.6× SVA Linux 2.4.22**,
not native Linux, in KVM on a 2.13 GHz Core2 6420
([ASPLOS 2009, §§6.2–6.3](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
In the JBoss/eBid auction system, microreboots recovered an order of magnitude faster
with less lost work; external session storage increased average latency **70–90%**
over intra-JVM storage, with throughput differences under 2% within measurement error
([OSDI 2004, §§5.2–5.4](https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html)).
RedLeaf's in-memory block driver crashed every second during 4 KiB Rv6 file I/O;
read/write throughput fell **5%/16%** on bare-metal CloudLab
([OSDI 2020, §5.4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
CuriOS recovered **95% of manifested networking bit flips**, but **45% of those
recoveries terminated a client's TCP connection**
([OSDI 2008, §6.1](https://www.usenix.org/legacy/events/osdi08/tech/full_papers/david/david_html/index.html)).
Otherworld reported **97–97.75% resurrection**, with corruption outcomes listed
separately, across 400 kernel-crashing trials per application, each with 30 injected
faults, in a 2-vCPU/1 GB VMware guest. Physical-machine service interruption was
**53–68 s** for shell/MySQL/Apache
on a dual-core/4 GB system; these are whole-kernel recovery results, not component
restart bounds ([EuroSys 2010, §6, Tables 5–6](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf)).
These results predict no eBPFOS outage or client-preservation rate.
BPF exception API/test sources establish neither a component-reconstruction rate
nor an outage bound. Charge explicit fault detection and cleanup even when a
controlled error exit itself is inexpensive.
Report ordinary error-path correctness as source preservation, alongside any added
availability from actual reconstruction. Use separate denominators for resource
failures and manifested state corruption; combining them can make routine cleanup
appear to be successful micro-reboot recovery.

**Demonstration.** Inject a specified transient permitted-state fault in one pipe while
another runs. Identify an independent surviving truth source; reconstruct unread data,
waiters, locks/references and progress without duplicate delivery. Add an admitted
splice/tee dependent sharing pages. Inject before/after delivery, page transfer,
another CPU's observation and a dependent syscall's return. Add an admitted nested
callback and a CPU/thread-local resource: preserve healthy frames/invariants before
deferred cleanup. Measure the expanded recovery set and client continuity; damage
the truth source too and count failures.
Report injected/manifested/detected/system-recovered/client-preserved outcomes, killed
clients, outage, steady support and peak memory. Keep fault-free runtime, dormant
recovery support, detection and actual reconstruction costs separate. Test the same
permitted-field fault through another accessor and in another live object/view;
report the observed damage/recovery domain independently of the injection site.
Also corrupt state legitimately shared by both clients through an authorized accessor,
and inject during concurrent requests. Count clients needing reconstruction or losing
progress; successful rejection of an unauthorized store is a separate prevention result.
Separate compile-time rejection,
automatic recovery, clean-code substitution and harness restoration; ordinary error
returns do not establish reconstruction. Until recovery works, claim prevention/replacement.
Add a resource-clean controlled abort as a control, then a detected permitted-state
error after acquiring an outer-frame resource and after partially updating pipe state.
The compiled recovery path must discharge the resource and restore the invariant,
while preserving already completed delivery. Record detection-to-clean-exit and
clean-exit-to-service-restoration separately. If the actual stock context rejects an
attempted abrupt exit with tracked resources, save the raw rejection as an admission
diagnostic; do not count it as a recovered execution or relax the verifier to admit it.
Add matched native/eBPF resource-failure controls for pipe creation and an admitted
write/resize allocation path. A later minimal-kernel campaign can use the stock
per-task `fail-nth` interface once its configured closure is admitted: it counts
eligible fault opportunities across fault kinds, and per-capability filters still
apply. The documented allocation filters exclude sleepable allocations by default
([Linux 6.12 fault-injection controls](https://docs.kernel.org/6.12/fault-injection/fault-injection.html)).
Record the actual injected operation/kind, eligibility filters and whether injection
occurred; match logical failure points across native/eBPF runs rather than assuming
the same ordinal identifies the same operation after compilation. Preserve native
partial-progress/error behavior and resource cleanup without counting that control as
new state recovery. Contrast it with a specified permitted-field fault after a pipe
mutation has become visible, including failure of the recovery allocator itself.
Separate trials with no injection, injections without manifested damage, correctly
propagated errors and reconstructed state. A function-entry error return cannot
substitute for the partially committed-state experiment; the first closure result may establish
only error-path preservation until the independent recovery machinery is admitted.

## 12. Architecture-portable kernel components

**Prior work and delta.** LLVA-OS manually ported Linux 2.4.22 to a virtual ISA;
its LLVM-built kernel booted on x86, rather than demonstrating multiple ISAs
([WIOSCA 2006, §§IV–V](https://llvm.org/pubs/2006-06-18-WIOSCA-LLVAOS.pdf));
SVA ported Linux with static/dynamic checks
([SOSP 2007](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
Jitterbug already supplied a verified RV32 BPF JIT and checked models of five
other Linux JITs. Its trace correspondence uses the same underlying memory model
for source and target; the evaluated models omitted legacy atomic implementations
and tail calls. This is a prior instruction-translation assurance capability,
not a proof that one concurrent Linux component behaves correctly on every ISA
([OSDI 2020, §§4.3–4.4, 7](https://www.usenix.org/system/files/osdi20-nelson.pdf)).
BPF CO-RE already adapts precompiled programs to target-kernel layouts using BTF;
incompatible types/semantics can require explicit program alternatives
([Andrii Nakryiko, BPF project article, 2020](https://facebookmicrosites.github.io/bpf/blog/2020/02/19/bpf-portability-and-co-re.html)).
It patches instruction offsets/immediates at load time
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/bpf/llvm_reloc.html)).
Thus layout-aware program adaptation is prior capability; the documented mechanism
does not migrate live kernel objects or establish their abstract-state equivalence.
ARK ran unchanged Linux suspend/resume across ARMv7-A/M using DBT/native cold fallback
([USENIX ATC 2019](https://www.usenix.org/system/files/atc19-guo_0.pdf)).
hXDP compiled unmodified XDP programs to FPGA-specific VLIW operations/maps/helpers,
without transparent offloading ([OSDI 2020](https://www.usenix.org/system/files/osdi20-brunella.pdf)).
LineFS offloaded a purpose-built distributed filesystem's replication, indexing and
consistency stages ([SOSP 2021](https://www.cs.utexas.edu/~witchel/pubs/kim21sosp-linefs.pdf));
Wave offloaded existing userspace resource managers through a host–SmartNIC API
([ASPLOS 2025](https://www.cs.columbia.edu/~kkaffes/papers/wave-asplos25.pdf)).
The proposed delta is **automatic unchanged-Linux lowering and stock admission of
complete closures, with stateful replacement contracts**. Virtual-ISA execution and
load-time layout adaptation alone do not justify a novelty claim.

**Needs.** Target JIT/context/ISA support, compatible ABI/representation/constants or
recompilation, memory ordering and assembly/KOperation proofs. CO-RE is a comparison,
not a product route: [the design](../../design.md) excludes post-codegen BPF rewriting.
RFC 9669 requires only
`base32`; other groups including atomics are optional and encoding is endian-dependent
([IETF RFC 9669, 2024](https://www.rfc-editor.org/rfc/rfc9669.html)).
Equal BTF does not establish page-size assumptions or ordering. Arm64's JIT selects
LSE or LL/SC atomics; LL/SC fetch-add expands to a retry loop plus barrier
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/arch/arm64/net/bpf_jit_comp.c)).
One BPF operation need not be one native instruction. Device offload additionally needs
coherence, interrupts and shared-state handoff; hXDP's custom executor is not a product route.
The ISA also leaves platform-service contracts outside its specification; call IDs
alone do not define a portable kernel interface
([Linux 6.12 BPF ISA, §1.3.3.1](https://docs.kernel.org/6.12/bpf/standardization/instruction-set.html)).
The product obligation is to resolve typed compiled exports and target KOperations
with preserved contracts, rather than depend on a native helper implementation.
Separate compiler access-preservation obligations from CPU ordering: `READ_ONCE`,
`WRITE_ONCE`, a compiler barrier, acquire/release and a full memory barrier are
not interchangeable. Linux documents that release/acquire chains do not impose
full ordering on observers outside the chain
([Linux 6.12 memory-barrier guide](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html)).
Consequently, portability needs the source synchronization contract through lowering
and each target JIT/KOperation; admission and equal field offsets do not establish it.
Alignment is another source/target obligation. Linux's portable unaligned-access
interfaces and packed-field lowering can require extra instructions; arbitrary wider
pointer casts do not inherit those guarantees
([Linux 6.12 unaligned-access guide](https://docs.kernel.org/6.12/core-api/unaligned-memory-access.html)).
Preserve declared alignment through allocation, array stride, containing layouts and
copy lowering. Bytewise decomposition can serve ordinary byte-buffer accesses;
preserve atomic indivisibility and MMIO access width/order rather than assuming
that decomposition is interchangeable. An aligned descriptor does not imply an
aligned payload.
Stock Linux 6.12 enables strict alignment by default without
`CONFIG_HAVE_EFFICIENT_UNALIGNED_ACCESS`; stack accesses retain strict checks, whereas
arena pointers bypass this alignment check
([verifier source](https://raw.githubusercontent.com/torvalds/linux/v6.12/kernel/bpf/verifier.c)).
`BPF_F_ANY_ALIGNMENT` overrides the configurable alignment policy
([Linux 6.12 UAPI](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/uapi/linux/bpf.h)).
Thus admission on one target or through one pointer representation is not evidence
of portable alignment semantics. Keep the target's stock policy and source-valid
access lowering; disabling checks is not a portability repair. BTF sizes/offsets
alone do not establish the alignment of actual addresses or emitted accesses.
Moving code does not move its live pointers, waiters, DMA ownership or persistence
obligations. Any offload needs an explicit access/communication protocol and a
handoff that accounts for outstanding operations, beyond cross-target compilation.

**Benefit.** Reuse component/compiler logic; no speedup prediction. SVA's port changed
**288 architecture-independent/4,778 dependent lines**; its SVA-Safe 64k pipe test lost **66.5%
bandwidth** from 574 MB/s on 800 MHz Pentium III, with some kernel areas uninstrumented
([SOSP 2007, Tables 4, 7–9](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
Jitterbug found **16 previously unknown bugs in five deployed JITs**. Per-opcode
verification across six architectures took **4–7,542 s**, using a 4.5 GHz
Core i7-7700K and Boolector 3.2.1. These are historical assurance effort/results,
not execution overhead or evidence that Linux 6.12's JITs are covered by those
models ([OSDI 2020, §7, Figure 11](https://www.usenix.org/system/files/osdi20-nelson.pdf)).
hXDP's 156.25 MHz NetFPGA firewall reached **6.53 Mpps**, **12% below** one 3.7 GHz
Xeon E5-1630 v3/Linux 5.6.4 core, with default 64-byte single-flow tests. Its **about
10× lower forwarding latency** avoided PCIe; host-bound tests were excluded
([OSDI 2020, §5.2](https://www.usenix.org/system/files/osdi20-brunella.pdf)).
Packet-only results do not predict shared-state kernel offload.
LineFS's Filebench Fileserver throughput was **79% higher** than Assise, but Varmail
was **21% slower**: frequent fsync limited pipelining and file-open permission checks
crossed PCIe. Tests used three Linux 5.3/Xeon Gold 5220R hosts with persistent memory
and 16-core ARM BlueField NICs ([SOSP 2021, §§5.1, 5.3](https://www.cs.utexas.edu/~witchel/pubs/kim21sosp-linefs.pdf)).
Wave reported **1.1–7.4% degradation** against the same on-host userspace software
([ASPLOS 2025](https://www.cs.columbia.edu/~kkaffes/papers/wave-asplos25.pdf)).
These are redesigned DFS/resource-manager offloads, not compiled Linux-function results.
Report the instruction/copy and allocation cost of preserving alignment on each
target, including legally unaligned payloads; smaller packed metadata can trade
space for access cost. No numerical eBPFOS alignment benefit is established here.

**Demonstration.** Run/switch the same complete pipe-source closure in real x86-64 and
arm64 KVM against each target's native oracle. Separate unchanged-source reuse,
target recompilation and identical instruction-byte reuse; loading alone is not execution
evidence. Account for target layout, page-size constants, instruction features and
KOperations before reusing bytes; report incompatibilities rather than silently adapting
them. Vary page configurations and SMP placement; retain data/blocked calls and inspect
synchronization. Report target-specific compiler work, admission/JIT cost and native
ratios. Stress is not an ordering proof; cross-build/emulation is diagnostic.
Include a ring wrap/page-boundary transfer, blocked-reader wakeup and publication
while another CPU retains an old object. Evaluate the source's permitted concurrent
outcomes against each target's native oracle; matching one x86 interleaving is
insufficient. Exercise arm64's LSE and LL/SC paths on supporting real KVM hosts,
and inspect the emitted synchronization separately from measured contention cost.
Keep any memory-model litmus analysis distinct from KVM execution evidence and
from a proof of the entire subsystem. Report which source and compiled bodies
reuse unchanged across targets, which require target-specific constants/bindings,
and which are unsupported; do not turn a source-reuse result into a byte-reuse claim.
At the closure milestone, pass kernel-resident byte-buffer slices at offsets
**1/3/7** through the admitted source's supported copy paths, alongside aligned
buffers, ring wrap and relayout. On the minimal kernel use an admitted read/write
exerciser with those offsets in userspace buffers, including transfers across page
boundaries, alongside unchanged BusyBox. Compare bytes, short returns and progress
with each native oracle; do not manufacture an invalid wider C-pointer cast to
stand in for a legal byte-buffer input. Inspect BPF/native access widths, alignment
assumptions and copy counts, and record target configuration, stock admission flags
and the pointer representations actually used. Strict-mode checks on a relaxed
host are diagnostics, not execution on a stricter target; arena admission alone
supplies no evidence from that alignment check. Measure any target-specific
copy/lowering cost and retained allocation padding separately from switching cost.
Independent ISA runs do not demonstrate live cross-ISA migration or whole-kernel
portability. Later device handoff must retain outstanding requests/effect-owned callbacks,
count late responses, duplicate work and failed preparation, and include host crossings/
state synchronization. Compare equivalent native offload protocols, including fsync and
permissions where relevant; a host-only pipe switch does not establish device handoff.

## 13. Replace the switching and admission machinery itself (added)

**Prior work and delta.** DynAMOS replaced its trampoline installer with an instrumented
duplicate ([EuroSys 2007, §6](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Theseus jointly updated its Ethernet driver and evolution client
([OSDI 2020, §7.1](https://www.usenix.org/system/files/osdi20-boos.pdf)).
LUO documents whole-kernel replacement by kexec with participating resource handlers
([Linux LUO documentation, accessed 2026-10-07](https://docs.kernel.org/core-api/liveupdate.html)).
The delta is **automatically compiled runtime and stock verifier/JIT replacement under
the same function/type/retirement contracts**. Installer/client self-update alone is old.

**Needs.** Admit with current machinery, then use an independent compiled handoff closure
without the component being replaced. Finish/abort transactions and preserve epochs,
view tables, ledger, objects and code references. Resolve allocator/scheduler dependencies
without a permanent native updater. Preserve stock semantics; code admission does not establish
correctness of a replacement verifier/JIT, which cannot certify its own correctness.
Separate maintenance that preserves the admission contract from a safety fix that
invalidates an earlier admission or code-generation assumption. Linux 6.12's load
path calls `bpf_check` before selecting the execution runtime; runtime selection
can retain an already assigned `bpf_func`, and execution dispatches through that
stored function pointer
([load path](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c),
[runtime selection](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/core.c),
[execution path](https://github.com/torvalds/linux/blob/v6.12/include/linux/filter.h)).
The inference for eBPFOS is that replacing admission/JIT code does not retroactively
re-admit resident closures or regenerate their native images. A remediation claim
needs fresh preparation through the corrected stock pipeline, coordinated replacement
of affected callers/objects/callbacks and retirement of affected old execution.
Identify the assumed-safe handoff and runtime dependencies: admitting an updater with
a faulty checker supplies no independent justification of that updater. If an affected
closure cannot be safely drained or replaced, report the limit on service continuity.
Replacing code also cannot undo state corruption or delivered I/O preceding the fix.

**Benefit.** Maintain the maintenance machinery without losing applications. Theseus's
joint update took **65.6 ms total**, including loading/relocation/state transfer/cleanup;
this is not downtime or an eBPFOS verifier/JIT estimate
([OSDI 2020, Figure 2(c)](https://www.usenix.org/system/files/osdi20-boos.pdf)).
Neither that measurement nor §12's JIT-bug counts estimate time to find, reprepare
and retire all affected resident closures. Report future-admission cutover separately
from completion of resident-code remediation.

**Demonstration.** First replace an admitted layout-compatible runtime bookkeeping function,
then switch pipes with retained objects/waits; fail preparation and confirm old updates
still work. Later replace the complete runtime under BusyBox and perform another admission/
subsystem update. Verifier/JIT replacement needs its own complete closure and correctness
argument. Report transactions, pause, progress and retired references; host-driver changes
are not this result.
For a later safety-maintenance experiment, use an actual upstream verifier/JIT change
and its regression cases under the corresponding compiled stock revisions. Record new
admission/rejection separately from resident-image replacement; a newly rejected case
does not demonstrate remediation of old code. Retain safe live pipe objects, waits and
callback bindings through the machinery update, then reprepare and replace the affected
service closure. Measure remaining old holders, admission/JIT preparation, application
progress and final retirement. A working subsequent pipe switch establishes updater
availability; claiming repair of a safety defect additionally needs evidence that every
affected reachable image was replaced and that surviving state satisfies the contract.

## Recommended paper story and evidence

Recommend **stateful Linux-version replacement** and **live application specialization
including coordinated data evolution**, with **concurrent per-process views and
retained-object dispatch** central to both demonstrations. Add **complete effect teardown**
only for a closure with substantive version-owned registrations. These are proposed combinations;
LUCOS/DynAMOS already establish Linux data/accessor or pipe adaptation, and Linux TCP/IP
already establishes live constant specialization; Synthetix already guards
per-process/file specialization and drains execution before rebinding
([VEE 2006](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf),
[EuroSys 2007](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf),
[LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf),
[SOSP 1995](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
The distinguishing evidence must cover automatic compilation, stock admission,
state/accessor coordination and retirement together.
Per-view claims additionally require private-access evidence, cross-view object tests
and coordinated closed-target dispatch. Selection alone has precedents: DynAMOS's
per-context editions and K42's per-resource implementations
([EuroSys 2007](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf),
[USENIX ATC 2005](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)), as well as
FACE-CHANGE/MultiK's native views
([DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf),
[arXiv preprint 2019](https://sibin.github.io/papers/2019_ArXiv_MultiK_AustinKuo.pdf)).

| Claim | Necessary controls | Report |
|---|---|---|
| Stateful version upgrade | Native runs of both actual revisions; fixed eBPF revisions and live switch; unrelated workload; migration relation and an ambiguous-state rejection diagnostic | Preserved state/progress, supported migration domain, pause, preparation, retirement and remote stalls |
| Application specialization | Same BusyBox binary; matched native minimal configuration/privilege/LTO/PGO and boot/run search budgets; constant-only, intra-invocation fusion and relayout controls; second app | Net lifetime benefit, transitions/copy bytes, transformation contributions, memory and invalidation costs |
| Task-view change, within both claims | Concurrent views; switch one task, retain its old objects, create new ones; transfer an fd and exit its creator | Future-entry versus object/callback routing; legitimate old-code retention, retained-view memory and unaffected-view latency |
| Object-family/type migration, within both claims | Domain-wide accessor/continuation drain; migrate existing objects and aliases; rebind ops and all affected dispatchers; reject an unproven shared-global variant | Preserved identity/state, private-access evidence, complete update scope, last old holder and actual code retirement |
| Restartable waits, within both claims | Block an empty reader and a partially completed writer; publish and retire before supplying data/space; abort after drain | Preserved completed prefix, cleanup and wake obligations; resumed-version segment, publication-to-retirement time and unaffected-view stalls |
| Effect teardown, conditional | Genuine version-owned registrations persisting after creating calls; native cleanup; repeated abort/removal | Owed work, retained subscriptions, stale-target absence and deferred drain/memory |

Keep these outcomes separate: a task-view change can leave old descriptors and code
legitimately live; migrating an object family can retire its old implementation only
after every holder, callback and continuation has drained or rebound. A restarted
syscall may have an old completed prefix and a new resumed segment; report that
boundary rather than claiming the entire syscall used one version. A family-local
update can still rebuild shared dispatchers, so its scope and remote stalls must be
measured ([switching protocol](../../../archive/history/idioms/component-switching.md)).

The first milestone is a **KVM closure test with an eBPF driver constructing objects
through admitted exports** and exercising these bindings. Driver-selected function
calls alone do not establish runtime task/object binding. Actual BusyBox fork/exec/
syscall execution requires the minimal all-eBPF kernel. Actual source revisions and
semantic migration distinguish a Linux-version upgrade from a field-reordering test;
live layout evolution and amortized preparation distinguish the specialization claim
from a constant-only speedup. App-owned fasync retention tests switching, whereas the
third capability requires substantive version-owned effects. One subsystem does not
establish arbitrary migration, recovery or a whole verified kernel.

For specialization/PGO, report measured total CPU work as well as elapsed latency.
An analytical budget is `k × (c_generic − c_variant) > C_transition`, where `k` is
useful operations before invalidation, the `c` terms include steady tracking/dispatch
cost, and `C_transition` includes collection, compilation, admission, migration,
failed candidates and retirement over the same interval. This is a measurement
criterion, not a predicted speedup: nonpositive savings cannot amortize preparation.
Latency, pause, memory and other-application costs remain separate outcomes.

The committed [M2 census at `9249147d`](../../../experiments/m2-busybox-set/STATUS.md)
records **98/21,462 configured-image functions (0.4566%)** admitted in private-fixture caller
contexts, **zero complete subsystems/KVM switches**, and untested all-eBPF BusyBox boot.
The latest six roots are original `__kfifo_in_r`, `__kfifo_out_r`,
`__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r` and their shared
`kfifo_out_copy_r`, with the repeated source constructor in a private record-FIFO
closure. A distinct tighter byte-FIFO context repeats previously admitted roots.
Both exact objects passed fresh canonical stock admission; each selection matched
**1,024 pairs** in separately recorded native/BPF guests
([record-FIFO review](../../../experiments/m2-busybox-set/FIFO-RECORD-REVIEW.md)).
Admission and execution have distinct guest scope; no new canonical differential
execution is claimed. Tests include zero-length records, truncated consuming reads,
peek/skip and wrapped copies, but cover finite nonaliasing borrowed backing and
source-created descriptors. They establish neither general allocation/ownership nor
storage lifetime, concurrency or switching. These are generic FIFO-buffer operations,
not the complete pipe/FIFO filesystem or its waiter-migration protocol.
Its saved matching IR/BTF and recorded ELF denominator avoid the changed persistent
vmlinux discrepancy. This is prerequisite evidence, not any capability result above.
Consult that census and its linked raw audits for evolving pilots rather than treating
this pinned snapshot as current universal coverage. Migration/conditional symbolic
lemmas do not establish abstract-state preservation or concurrent switching
([switching](../../../archive/history/idioms/component-switching.md), [migration values](../../../archive/history/idioms/migration-values.md)).

Execution claims require real KVM output under `results/<run>/`, honest compiler/verifier
identities and raw failures. Separate steady-state cost from collection, compilation,
admission, migration, publication and retirement. **This research workstream ran no KVM experiment.**
For future evidence, reference canonical IR/BTF/images by their `/workspaces/canonical/`
paths rather than copying them into results or build directories. After committing a
verified step, retain the report-cited files, compress its raw run directory to
`.tar.gz`, and remove this workstream's unused build directories. Reports should identify
the archive and cited members so compression preserves reviewable raw evidence.
