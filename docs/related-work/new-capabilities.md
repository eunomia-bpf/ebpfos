# New capabilities enabled by eBPFOS

Research assessment, revised 2026-10-07. The reference is the end state in
[design.md](../design.md): automatic compilation of unmodified Linux source,
stock-verifier admission, functions and types as safety units, components as
groups, and replacement with state migration and an effect ledger.
**The capabilities and demonstrations below are proposals, not executed
eBPFOS capability results.** Prior measurements retain their original workload
and scope.

The defensible novelty is a combination: make existing Linux implementation
code statically admissible and safely replaceable at function/type granularity,
then use that mechanism for stateful, application-specific kernels at run time.
Live update, specialization, isolation, and tracing individually have precedents,
cited below. A literature comparison cannot establish universal impossibility
or justify an unrestricted “first” claim.

This revision incorporates [RW1: live update](live-update.md) and
[RW2: extensibility and specialization](extensibility-and-specialization.md).
The comparisons cite their underlying papers/sources directly. The practical
new opportunity is to make an application's **running kernel implementation**
changeable under the same admission, authority, and retirement contract, rather
than expose only predefined policy hooks. Whether that combination works for
unchanged Linux remains the experiment to perform.

## Constraints that change the claims

- **One layout per type per epoch.** Concurrent code variants may share that
  layout. Incompatible layouts of the same type cannot coexist per tenant under
  the present design. Distinct variant-private type identities would require an
  explicit extension and a safe boundary for shared objects.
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
The ranking favors shared-state migration and reversible implementation lifetimes;
tracing, profile-guided optimization, and debloating have strong direct precedents.
KernInst's demonstrated online kernel optimization
([WBT 2001](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)) lowers
re-optimization's novelty score; admission/retirement is the remaining distinction.
Tenant layout divergence and general recovery need mechanisms outside the current
switching contract, which lowers their feasibility.
Akeso's Linux-core request rollback also lowers recovery's novelty to 3;
static admission and component retirement supply a different contract, not the
first fine-grained recovery of an existing monolithic kernel
([ASPLOS 2009](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
vKernel's demonstrated per-container private code/data and instance replacement
also lower tenant versions' novelty to 2
([IEEE Transactions on Computers 73(7), 2024, §III-C](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).

| Rank | Capability | N | F | Product | Main constraint |
|---|---|---:|---:|---:|---|
| 1 | Stateful subsystem upgrade, including layout changes | 5 | 3 | 15 | Semantic migration and complete accessor closure |
| 2 | Application specialization, including data layouts | 4 | 3 | 12 | Valid constants; shared-layout migration |
| 3 | Temporary kernel capabilities with complete teardown (added) | 3 | 4 | 12 | Complete effect discovery and cancellation |
| 4 | Static least write privilege for each function | 5 | 2 | 10 | Verifier-enforced representation is unresolved |
| 5 | Per-application loading/debloating | 2 | 3 | 6 | Sound reachability; enforcement of tenant access |
| 6 | Live regrouping of components without changing authority (added) | 3 | 2 | 6 | Recompilation/inlining expands replacement closure |
| 7 | Instrumented implementation variants on demand | 1 | 5 | 5 | Context safety and observer effects |
| 8 | Profile-guided re-optimization while running | 1 | 4 | 4 | KernInst precedent; compile/admit cost versus phase duration |
| 9 | Compatible subsystem versions per tenant | 2 | 2 | 4 | vKernel/DynAMOS precedents; shared types and object transfer |
| 10 | Live kernel data-layout diversification (added) | 2 | 2 | 4 | Generic relayout, fixed ABIs, and a residual threat model |
| 11 | Architecture-portable kernel components | 2 | 2 | 4 | Layout, memory model, hardware and KOperations |
| 12 | Function-granular containment and component micro-reboot | 3 | 1 | 3 | Akeso precedent; recovery extends beyond admission/retirement |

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
LUCOS already updated **Linux code and data** on Xen using programmer-supplied
state transfers and trapping writes to synchronize old/new representations
([VEE 2006, §§3–4](https://agassiz.cs.umn.edu/Paper/chen.haibo.vee06.pdf)).
DynAMOS demonstrated synchronized Linux pipefs adaptation, tracking usage in
shadow fields and enlarging the buffer under a semaphore while preserving its
data. The adaptation handler was supplied manually, and its prototype lacked
multiprocessor support ([EuroSys 2007, §§4, 5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Live pipe-state adaptation therefore has a direct precedent.
Linux livepatch shadow variables attach separately allocated state to existing
objects through an object-pointer/id hash table, leaving parent layouts unchanged.
The API supports lazy attachment and constructors; callers supply synchronization
([kernel documentation, accessed 2026](https://docs.kernel.org/livepatch/shadow-vars.html)).
Adding state to live Linux objects is therefore already possible. Physical
layout migration with automatically recompiled accessors is the narrower delta;
an added-field demonstration must distinguish these representations.
Bento already live-upgraded safe Rust filesystems inside Linux. Its framework
paused new calls, drained operations through a per-call read/write lock, and
passed filesystem-defined state between versions
([FAST 2021, §3.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
Safe subsystem replacement in Linux is therefore a precedent; compiling the
original Linux C closure automatically is the proposed distinction.
Linux's Live Update Orchestrator also preserves selected resources across a
whole-kernel kexec through explicit handlers
([kernel documentation, accessed 2026](https://docs.kernel.org/core-api/liveupdate.html)).
KUP already preserved applications across Linux-version changes using
checkpoint/restart and a whole-kernel switch; it inherits CRIU/resource and
cross-version ABI compatibility limits
([USENIX ATC 2016, §§3, 8](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)).
PROTEOS also updated its own update manager, while its kernel-mode message-passing
substrate remained outside implemented live update
([ASPLOS 2013, §§3, 4.5](https://download.vusec.net/papers/asplos-2013.pdf)).
Self-updating the manager is a precedent; replacing every compiled kernel
dependency, including the admission/switching machinery, is the broader obligation.
Proteus already proved type-safe, representation-consistent function/type
updates in a C-like calculus, with one representation per named type
([POPL 2005, §§1, 3–4](https://www.cl.cam.ac.uk/~pes20/update-popl-2005.pdf)).
Ginseng generated C type transformers and combined static updateability analysis
with runtime support ([PLDI 2006, §§3–5](https://www.cl.cam.ac.uk/~pes20/group_papers/ginseng.pdf)).
Single-version type evolution and static updateability analysis are precedents,
not inventions here; neither establishes arbitrary Linux-code safety or semantic
state preservation.
Kitsune restored control at explicit update points after thread rendezvous
([OOPSLA 2012, §2](https://www.cs.umd.edu/~mwh/papers/kitsune.pdf)).
Its generated heap traversal used programmer-supplied type annotations;
custom allocators and interior pointers were stated migration limitations
([OOPSLA 2012, §3.2](https://www.cs.umd.edu/~mwh/papers/kitsune.pdf)).
Generating field copies does not by itself solve live-object/alias discovery.
UpStare reconstructed active stacks and wrapped blocking I/O with interruptible
nonblocking operations to reach update points
([USENIX ATC 2009, §§3, 4.3](https://www.usenix.org/legacy/event/usenix09/tech/full_papers/makris/makris.pdf)).
Continuation migration and escaping blocked calls are also precedents; the
proposed advance requires generic lowering of Linux's own waits and effects.
Stored-data evolution supplies another precedent: F1 proved a protocol for
compatible intermediate schemas while servers adopted versions asynchronously
([PVLDB 6(11), 2013](https://www.vldb.org/pvldb/vol6/p1045-rae.pdf)).
BullFrog switched to one new logical schema while physically migrating rows
on demand, with concurrency control for exactly-once migration; incompatible
changes required coordinated front-end switching and rejected old-schema queries
([SIGMOD 2021, §§2–3](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
Logical publication before physical conversion is therefore not new. Those
transaction/record protocols do not establish safe conversion of raw Linux
aliases, interrupt-visible state or retiring code.
The proposed advance is their combination with automatic componentization of
unmodified Linux and statically admitted replacements/migrations, with one typed
epoch inside the continuing kernel. Updating existing Linux state is already
possible; automatic static admission and accessor-complete switching are the
distinguishing obligations. Do not claim arbitrary Linux-version upgrades.

**Needs.** Discover every function accessing a changed type, including inlined
accesses; quiesce calls and restart waits; migrate all live objects and aliases;
publish the accessor closure atomically; rebind ledger entries. Layout-compatible
interfaces to the rest of the kernel are required, or the update closure grows.
A semantic change needs a refinement argument or explicitly specified migration.
The current [migration compiler](../../tools/componentizer/migrate/README.md)
emits LLVM IR for same-name, same-type, same-width byte-aligned field copies
and zeroed additions. Its [implementation](../../tools/componentizer/migrate/version_pass.cpp)
supports additions and pure retained-field reorders; removal, rename, widening,
overlap or bitfield changes remain unsupported. Zero is not necessarily
a valid semantic default, especially for locks or wait queues. Copied pointer
bytes do not repair references to relocated objects. The CLI also requires the
host's pointer ABI. Its native fixture is a host algorithm diagnostic, not
stock eBPF admission or an executed switch. This subset falls short of the
design's add/remove/reorder/rename/widen generator theorem and the complete
runtime migration obligations.
Three documented prerequisites use generated bodies in statically known private
allocations. Each reports canonical stock admission and separate four-vCPU
native/eBPF execution on an identified stock test image, with zero differences:

| Prerequisite and evidence | Checked cases and state |
|---|---|
| `06967e2a`: [64→72-byte `chacha_state` addition](../idioms/component-switching.md#admitted-migration-prerequisite-2026-10-07) | 768 return/full-state pairs: 320 valid, 448 invalid |
| `4cb1698d`: [reverse projection after retained-state changes](../idioms/component-switching.md#remaining-protocol-proof-and-full-experiment) | 768 return/full-state pairs: 320 valid, 448 invalid; omitted additions reported |
| `37ba26a7`: [pure `minmax_sample.t`/`.v` reorder, eight-byte extent](../idioms/component-switching.md#pure-retained-field-reorder-prerequisite-2026-10-07) | 768 returns/forty-word post-states: 384 forward and 384 reverse requests, the latter 160 valid/224 invalid; 2,796 stock-verifier instructions |

Reverse projection preserves current retained values rather than an old snapshot;
discarding meaningful added state still needs a semantic argument. These pilots
add no configured-image function and establish no live-root/alias migration,
updated accessor publication, failed-switch rollback or concurrent switch.
Start with eager migration. The design's optional first-access migration needs
a separate compiler/runtime protocol: every accessor must select the correct
physical representation, synchronize conversion, preserve identity/aliases and
handle failed conversion. One logical type epoch does not mean every object is
already in the new physical layout. A version tag alone cannot justify ordinary
new-layout loads from an unmigrated object. Measure first-access latency and
eventual migration completion if this extension is evaluated.
The [layout-reader census](../../experiments/m2-busybox-set/PARTITION.md), committed
in `c740d21a`, finds **25 known `pipe_inode_info` readers and 5 writers** across
**4 reader groups and 2 writer groups**. These are partial source-layout users,
not a complete update set. Across the image it resolves **49,624/133,359 read
sites**, leaving **76,577 unresolved**. Writer ownership cannot justify omitting
readers, enclosing-layout users, address-only uses, or escaped aliases from
migration/drain. Absence from this partial inventory does not establish safety.
The nominal address census in `c2ba866d` adds **10 pipe layout users** beyond
the read/write sets, resolving **92,271/247,229 address-reference sites** across
the image. These conservative declaration-level obligations establish neither
actual object bounds, layout-sensitive execution nor escaped-reference residence.
Replacing the switching machinery additionally requires a handover point that
does not execute through the dependency being replaced; a pipe switch alone
does not demonstrate runtime/verifier/JIT replacement.
Restart contracts must preserve completed I/O, partial progress, signals, and
timeout budgets; restarting at entry cannot simply repeat committed effects.
Distinguish a syscall's lifetime from the entry-to-wait execution segments in
the [switching protocol](../idioms/component-switching.md): a blocked syscall
may span epochs only through an admitted, migrated restart continuation.
If quiescence relies on stack walking, require complete relevant return targets
or reject an unreliable trace, as Linux livepatch does
([kernel documentation, accessed 2026](https://docs.kernel.org/livepatch/reliable-stacktrace.html)).

**Benefit.** Preserve open descriptors, buffered data, and application progress
during maintenance. Theseus's synchronous-to-asynchronous channel evolution had
**385 μs median downtime**; that is an availability precedent, not a Linux or
eBPFOS latency prediction ([OSDI 2020, §7.1](https://www.usenix.org/system/files/osdi20-boos.pdf)).
KUP reported **3 s total downtime**, preserving **32 GB of memcached data**
across Linux **3.17-rc7 → 4.1**
([USENIX ATC 2016, abstract](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)).
This is a whole-kernel application-preservation result, not a subsystem-switch cost.
Bento reported **about 15 ms of filesystem unavailability** when adding
provenance tracking, in create/delete and ten-thread synced-write tests
([FAST 2021, §5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
This is a framework-specific filesystem upgrade, not an unchanged-source result.
An upstream pipe improvement reported **14.62 s → 1.70 s elapsed time** and
**11.25 million → 1.21 million context switches** for a 64-process token-passing
test ([Linux commit report, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
That is the benefit of the native implementation change on the author's test
machine, not a live-upgrade measurement or a BusyBox/eBPFOS forecast.
DynAMOS reported **3.23% overhead** when adapting pipefs to the same one-page
buffer size; the paper reports no Linux 2.4 performance benefit from larger buffers
([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
This is an adaptation control, not a cross-version layout-upgrade speedup.

**Demonstration.** Prefer a source pair spanning `0ddad21d3e99`: it replaces
`wait` with `rd_wait, wr_wait`, adding a wait queue ahead of the pipe indexes;
it also changes splice and coredump accessors
([Linux source change, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
Inspect both target BTFs for actual size/offset changes. Restart sleeping calls
and rebuild queue heads/registrations; copying their lock/list bytes is unsafe.
Preserve buffered data, poll users, aliases, and concurrent-close semantics;
admit every enabled accessor/callee and compare each revision with its native
oracle. Rename/add-field migration alone does not specify waiter reconstruction.
Reconstruction must follow generic compiler/runtime rules for the relevant
wait/lock/reference idioms. A pipe-specific hand-written migration would not
establish automatic handling of unchanged Linux source.
Include a tagged write larger than pipe capacity: confirm a prefix is published,
switch while the writer sleeps, then drain and resume. Check byte order/count
and return progress against the separate native oracle. Also leave an empty-pipe
reader asleep across publication: old code must retire before input arrives,
without losing its later wakeup. Repeat with a failed migration after partial
progress; rollback must preserve the published prefix rather than replay it.
These are proposed adversarial closure tests, not evidence of bounded update
latency for every execution context.
As a publication control, omit a known read-only layout user from an otherwise
supported layout-change plan. The linker/runtime must refuse the incomplete
epoch before publication; separately show the complete accessor set switching.
Select revisions with relevant fixes: `472e5b056f00` subsequently fixed a splice
wakeup race introduced by the split
([upstream fix and stable submission, 2020](https://lore-kernel.gnuweeb.org/lkml/20201005142118.388341339%40linuxfoundation.org/)).

A narrower control is `3d252160b818` and its parent: they put head/tail in a
union and change lockless checks to load the pair atomically, fixing a wakeup hang
([Linux source change, 2025](https://github.com/torvalds/linux/commit/3d252160b818045f3a152b13756f6f37ca34639d)).
This representation/atomicity change may leave offsets unchanged on x86-64,
and union migration needs a justified generic lowering beyond the listed
add/remove/reorder/rename/widen cases. For either candidate use unchanged source
revisions, report unsupported migration, and measure rollback and pause
distributions. A generated reorder is only a pilot for cross-version updating.
Before that experiment, use the generator's supported added-field case as a
separate migration pilot: admit the generated code with its caller/allocation
closure, relocate multiple aliased live objects, and check retained values,
valid defaults and every repaired root. Require unsupported changes to fail
before publication. A synthetic type fixture tests this mechanism; it cannot
substitute for an unchanged-source Linux subsystem update. Report peak memory
while old and new objects coexist, as well as pause time: migration speed alone
does not establish that the update fits the application's memory budget.
For an addition representable as shadow state, compare a separately run native
shadow-variable implementation with physical migration under the same state
contract. Measure lookup/allocation cost, retained and peak memory, and update
pause; neither representation is assumed faster. This is a prior-work control,
not a native dependency or a substitute for the unchanged-source migration result.

## 2. Specialize kernel paths and data for one application

**Prior work and delta.** Synthesis already generated specialized routines by
factoring invariants, collapsing layers, and using executable data structures
([Computing Systems 1988](https://www.seltzer.com/margo/teaching/CS508.19/papers/pu88.pdf)).
Synthetix manually specialized HP-UX 9.04 `read` per process/file and restored
generic code when guards detected impending invalidation, including descriptor
sharing through `dup`, `fork`, or `sendmsg`
([SOSP 1995, §§3.2–3.4, 5](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
Object-associated optimistic specialization and automatic invalidation are
therefore precedents, distinct from automatic compilation and static admission.
The Tempo toolkit specialized Linux signal delivery and supported replacement
of specialized code ([ACM TOCS 2001, §§3.5, 4.3](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Application-requested specialized protocol code loaded into the kernel also
predates eBPFOS ([IEEE LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
PLTO automatically specialized Linux 2.4.31 binaries using syscall value profiles
and hot call paths, including guarded inlining of indirect calls. It rewrote
application syscall numbers and evaluated rebuilt kernels after reboot
([Workshop on Binary Instrumentation and Applications, 2006, §§2, 4–5](https://www.cs.arizona.edu/~debray/Publications/wbia-osspec.pdf)).
Automatic application-directed Linux optimization is therefore also prior work.
Cocoon compiles a hardware-tailored Linux or FreeBSD kernel during boot and
starts it through a kexec-based handoff. Its Linux prototype uses configuration
tailoring and patches for machine-specific optimization
([PLOS 2019, §§3–4](https://www4.cs.fau.de/Publications/2019/heinloth_19_plos.pdf)).
On-demand compilation of existing OS kernels is therefore a precedent; its
prototype does not preserve running application/subsystem state across live
replacement or statically admit the resulting kernel.
AnyCall moved application control logic into verified eBPF to aggregate system
calls; its modified Linux exposed native syscall implementations as helpers
([PLOS 2021, §§3–4](https://arxiv.org/pdf/2201.13160)).
XRP ran application storage continuations in the NVMe interrupt handler,
resubmitting dependent reads through a filesystem metadata interface; its
implementation supported ext4
([OSDI 2022, §§3–4](https://www.cs.columbia.edu/~junfeng/papers/xrp-osdi22.pdf)).
Verified aggregation and avoiding repeated storage-stack traversal are therefore
precedents. Neither demonstrates static admission of the complete Linux
implementation behind those interfaces or live migration of its shared types.
*Automatic Kernel Offload Using BPF* proposed splitting application code into
userspace and BPF executables, selecting paths and hooks using feasibility,
shared-state, synchronization and workload-benefit analyses. Validation of that
compiler remained future work in the paper
([HotOS 2023, §§2–4](https://sigops.org/s/conferences/hotos/2023/papers/shahinfar.pdf)).
That is a proposal for application offload, not a demonstrated compiler for
unchanged Linux implementation closures; it supplies no measured speedup to
transfer to this capability.
Morpheus automatically specializes LLVM IR for eBPF network programs using
map contents and traffic measurements. It loads replacements through Linux's
verifier, updates tail-call map entries, and invalidates specialization guards
before map writes
([ASPLOS 2022, §§4–5.1, 6.3](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Automatic online specialization followed by verifier admission is therefore also
prior work. The distinguishing experiment needs an unchanged-Linux subsystem
closure and coordinated shared-type migration, authority and effect retirement.
K2 already synthesized optimized BPF bytecode, checked input/output equivalence
with an SMT model, and filtered outputs through Linux's verifier. Its model
targets loop-free programs, and its optimization is compile-time rather than
dependent on a live configuration
([SIGCOMM 2021, §§4–6, 10](https://conferences.sigcomm.org/sigcomm/2021/files/papers/3452296.3472929.pdf)).
Semantics-checked BPF optimization is therefore also prior work. That model does
not establish Linux concurrency, live-object migration or safe publication.
Xkernel already exposed Linux constants as live tuning points using symbolic
analysis, synthesized state updates, kprobes and eBPF policies. Its transition
analysis tracked the constant's dependent execution, rather than only replacing
one function; policies could use application hints
([OSDI 2026, §§3–5](https://tianyin.github.io/pub/xkernel.pdf)).
Live constant tuning beyond predefined hooks is therefore also a precedent.
It does not demonstrate whole-subsystem static admission, path fusion or live
object-layout specialization.
Live data reorganization also has direct precedents. Layout auditing selected
object-placement strategies online in IBM J9, using copying garbage collection
that paused program execution; it changed placement, not fields within objects
([ECOOP 2008, §§5–7](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)).
On-the-fly structure splitting optimized heap layouts at runtime, using
page-protection-based address checking; its evaluation focused on single-threaded
programs ([TACO 8(4), 2012](https://experts.umn.edu/en/publications/on-the-fly-structure-splitting-for-heap-objects/)).
L4Ka::Pistachio also automated profile-guided reordering of kernel object fields
through source-to-source transformations in its build process. Fixed external
layouts were excluded; assembly accesses used generated symbolic offsets
([MIKES 2007, §§III–V](https://publikationen.bibliothek.kit.edu/1000027241/2058972)).
Automatic optimization of kernel data layouts is therefore a precedent. The
proposed advance requires live-object migration and coordinated accessor
publication, rather than deploying a newly built optimized layout.
The proposed delta is static admission of generated implementations plus
coordinated live Linux data-layout changes and clean variant retirement. Partial
evaluation, path fusion, and runtime heap relayout themselves are not new.
Unikraft already builds specialized application images from selected libraries
([EuroSys 2021](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf));
the intended difference is publication into an existing shared kernel while
application state remains live, rather than a newly deployed image.

**Needs.** An LLVM specialization pass and justified application constants;
invalidation on changes to those constants; object-associated entry binding;
verified resulting closure. Removing a feature must preserve the application's
contract and handle previously created objects. Fusion must preserve locking,
fault handling, and observable ordering. Fusing kernel calls within an existing
syscall does not reduce an unchanged application's user/kernel transitions.
Aggregating several application calls additionally needs an application interface
or control-flow transformation; separate that proposal from kernel replacement.
A shared type's optimized layout switches
for all its users; per-application layouts require private types or an extension.
Object placement, field reorder, and splitting one object into several allocations
need distinct transformations and migration/alias rules; none follows from BTF
offsets alone. The reported pilots copy/default fields and migrate a retained-field
reorder in private storage; they do not generate relaid-out kernel accessors.
For supported intra-function transformations, Alive2 is an optional LLVM
translation-validation diagnostic under the explicit specialization precondition.
Its loop reasoning is bounded ([PLDI 2021](https://web.ist.utl.pt/nuno.lopes/pubs/alive2-pldi21.pdf)),
and it does not support inter-procedural transformations
([tool documentation, accessed 2026](https://github.com/AliveToolkit/alive2)).
A passing diagnostic is not a proof of path fusion, shared-layout migration,
Linux concurrency semantics, or the complete native JIT output.
Fixed sizes, reader counts, and file flags are specialization assumptions only
when their change is prevented by the application contract or triggers safe
invalidation; profiling does not make them immutable.
In particular, Linux permits capacity changes with `F_SETPIPE_SZ`
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man2/F_GETPIPE_SZ.2const.html))
and pipe packet-mode changes through `fcntl` since Linux 4.5
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man2/pipe.2.html)).
A compiler-generated branch can instead guard a request-value specialization
and select a fully admitted generic eBPF path on mismatch. This preserves ordinary
Linux behavior; it is not runtime checking as a substitute for static admission.
Mutable shared-state assumptions also need synchronization/invalidation, not
merely an entry-time test that can race a later change.
Discover every operation that can invalidate an assumption, including another
task's access to the same object. Drain or de-specialize affected execution before
the invalidating change takes effect; guarding only the specialized entry leaves
concurrent mutators outside the protocol. Guarded generic selection preserves
semantics only when both paths and the invalidation mechanism are admitted.

**Benefit.** Fewer instructions, calls, and bytes per object. Tempo reported
**2× application-level improvement** for its signal-heavy experiment, and **7×
static / 2× dynamic packet-filter interpretation speedups**; the latter included
generation cost. These old experiments establish opportunity, not expected
BusyBox speedups ([TOCS 2001, §§4–5](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Synthetix's hot-cache HP-UX microbenchmark reduced 8 KiB read cost from **7,039
to 5,220 CPU cycles (26%)** on a dual-processor 96 MHz PA7100 server
([SOSP 1995, §4.1, Table 3](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
This excludes cold-cache I/O and is not an application-throughput prediction;
its faster relaxed-semantics variant is outside a Linux-equivalence claim.
K2's 19-program evaluation reported **6–26% smaller BPF programs** and
**0–4.75% higher throughput** than its best evaluated Clang variants. Table 1
records **898 seconds to find the smallest `xdp_router_ipv4` variant**
([SIGCOMM 2021, §§1, 8, Table 1](https://conferences.sigcomm.org/sigcomm/2021/files/papers/3452296.3472929.pdf)).
These are offline packet-program results, not whole-kernel forecasts; smaller
bytecode and successful admission do not by themselves establish a net runtime
specialization benefit.
The Linux protocol-specialization paper's abstract reports **about 25% faster
code, up to 20× smaller code, and up to 21% higher throughput** in its three-platform
experiments ([LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
PLTO reported **6–8% faster `lseek`**, while eliminating **about 4% of dynamic
instructions from `read` produced no noticeable time improvement** because data
copying dominated ([WBIA 2006, §5](https://www.cs.arizona.edu/~debray/Publications/wbia-osspec.pdf)).
This closer Linux precedent supports measuring workload time, not inferring
benefit from fewer instructions.
Cocoon's Linux experiment reported **190 s build-to-login**, **3 s more** with
optimization, and **33 s** for reuse versus **about 10 s** for direct boot, on a
six-core i5-8400 with 16 GB RAM. Its Linux 5.0.0 microbenchmarks matched vanilla
`memcpy` throughput at **42.5 GB/s** with an optimized C replacement
([PLOS 2019, §5.2, Table 1](https://www4.cs.fau.de/Publications/2019/heinloth_19_plos.pdf)).
These are boot-time preparation and native microbenchmark results, not live
switch costs or BusyBox gains.
AnyCall's file-search tool was **24% faster** than its fastest evaluated userspace
variant when finding `/bin/sh` shebangs in Linux 5.0 sources. Directory traversal
remained in userspace and was included; the host used Linux 5.11 on a 1.8 GHz
Core i5-6260U with KPTI/PTE inversion enabled
([PLOS 2021, §§5, 5.3](https://arxiv.org/pdf/2201.13160)).
XRP reported **up to 1.25× WiredTiger throughput** on YCSB with a **46 GB**
database, **512 MB–4 GB** caches and up to three client threads; YCSB D/E showed
little benefit
([OSDI 2022, §6.4, Figure 9](https://www.cs.columbia.edu/~junfeng/papers/xrp-osdi22.pdf)).
These are application aggregation/storage-offload results, not forecasts for
unchanged BusyBox or evidence of kernel-layout optimization.
Xkernel reported **1.2× RocksDB throughput** when lowering block-request batching
from 32 to 1, for a 32 GB multiread-random dataset on a Toshiba XG3 NVMe SSD using
io_uring MultiGet and direct I/O. Policy loading reached **542 ms** in its
15-safety-span case, including verification and probe installation
([OSDI 2026, §§2.1, 6.3](https://tianyin.github.io/pub/xkernel.pdf)).
These are constant-tuning and preparation results, not data-layout speedups or
eBPFOS switching predictions.
Layout auditing evaluated **20 Java programs on four platforms**: at 4× minimum
heap size, its worst slowdown against the better fixed layout was **4.3%**, versus
**12.0%** for a wrong fixed choice ([ECOOP 2008, §7.2, Table 3](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)).
The structure-splitting authors report **“up to 142.8%” speedup** for some
SPEC2000/2006 benchmarks ([TACO 2012, abstract](https://experts.umn.edu/en/publications/on-the-fly-structure-splitting-for-heap-objects/)).
Pistachio's optimized thread-control-block layout reduced fast-path IPC cost by
**21–25 cycles** on a **450 MHz Pentium III with 32-byte cache lines**; the
destination object's accessed footprint fell from **three cache lines to two**.
The experiment deliberately flushed data caches with `WBINVD` at IPC entry
([MIKES 2007, §V](https://publikationen.bibliothek.kit.edu/1000027241/2058972)).
This is a cache-pressure IPC microbenchmark, not a general application speedup
or an estimate of live Linux migration benefit.
These scoped application results neither predict Linux gains nor establish
static concurrent-kernel safety.

**Demonstration.** Start with a guarded specialization for a fixed transfer
request size, such as 4 KiB, before relying on an explicit application contract.
Mix other sizes into the workload and exercise capacity/packet-mode changes
through the admitted exports; verify generic selection or synchronized
invalidation without changing Linux's API behavior. Count guard hits/misses
and include their cost.
Race an assumption-changing operation from another task against repeated
specialized calls; check the transition's allowed outcomes against the native
oracle. At milestone one use the admitted exports. Actual descriptor sharing
through `dup`, `fork`, and `SCM_RIGHTS` needs their minimal-kernel closures too.
Linux defines `PIPE_BUF` as 4,096 bytes: writes at or below it are atomic, and
nonblocking writes require sufficient space or fail with `EAGAIN`; larger writes
can be partial/interleaved ([Linux man-pages, 2026](https://man7.org/linux/man-pages/man7/pipe.7.html)).
Exercise 4,095/4,096/4,097-byte requests with competing writers and a nearly full
pipe. Compare permitted atomicity, progress and errors rather than demand an
identical concurrent schedule. Fixed request size does not imply available space
or permit merging observable operations into a different atomicity contract.
Attempt feature removal and fusion separately from a hot/cold field-layout
transformation; keep capacity, poll, blocking, and error semantics unless the
contract explicitly changes. Run BusyBox producer/consumer pipelines in the
minimal kernel; report throughput, cycles/byte, object bytes, verification time,
and compile/load/switch amortization against both native Linux and generic
eBPFOS. Unsupported assumptions must prevent publication or invalidate the
variant before they change.
Include a constant-only tuned admitted closure as a control: improvement from
choosing a better batch/threshold value does not establish benefit from partial
evaluation, fusion or relayout. Hold those values fixed when comparing compiler
transformations.
For a fusion-only comparison, hold the application syscall interface, input and
completed work fixed. Count internal kernel calls and user/kernel transitions
separately. Any additional application batching needs its own comparison with
the same batching on the native oracle; otherwise fewer transitions can obscure
the contribution of kernel implementation specialization.
For hardware tuning, compare a separately booted native kernel built with
matched target options. CPU-specific code generation alone does not establish
application-specific partial evaluation or live state-preserving replacement.
For a layout variant, compare fixed generic, fixed optimized, and live switched
execution with identical application inputs; include migration pauses and peak
memory. A field-layout claim requires changed representation and every accessor
updated, beyond better object placement or constant tuning.
Measure the accessed-field cache-line footprint alongside execution time.
Repeat the producer/consumer test on one vCPU and separate vCPUs to check
whether tighter packing trades locality for coherence costs. Report supported
cache/coherence counters where available; a smaller object alone establishes
neither less memory traffic nor an end-to-end speedup.
Report which transformations were checked, their preconditions and loop bounds,
and any unsupported operations. Keep those diagnostics separate from stock
admission and native-oracle execution outcomes.
Include a separately labelled logical mutation of a permitted return value as a
control. Report any stock admission separately from failure of source-equivalence
validation: safety acceptance must not be counted as semantic preservation.

## 3. Temporary kernel capabilities with complete teardown (added)

**Prior work and delta.** Nooks already tracked kernel resources for cleanup and
recovery ([SOSP 2003, §§3–4](https://nooks.cs.washington.edu/nooks-sosp.pdf)).
VINO already recorded paired accessor/undo calls in an invocation's transaction;
its outermost commit freed the undo stack
([OSDI 1996, §3.1](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm)).
SafeDrive also tracked resource/registration updates in compensation stacks,
released local locks in the failure context, and deferred other cleanup to a
kernel thread; its API wrappers required manual changes
([OSDI 2006, §§4–5](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Rex records helper-acquired resources in a per-CPU buffer and releases them on
extension panic, using cleanup supplied by its Rust kernel crate
([USENIX ATC 2025, §5.5](https://www.usenix.org/system/files/atc25-jia.pdf)).
Automatic exception cleanup is therefore also a recent precedent; it differs
from extracting persistent version-owned effects from unchanged Linux source
and rebinding them during stateful replacement.
Linux livepatch already provides state compatibility/restoration APIs, with
callbacks responsible for cleanup ([kernel documentation, accessed 2026](https://docs.kernel.org/livepatch/system-state.html)).
Linux devres already associates resources with a device and release function;
managed interfaces clean up on detach, and resource groups support rollback of
failed acquisitions. Concurrent resource use still requires caller synchronization
([kernel documentation, 2007 draft; accessed 2026, §§2–4](https://docs.kernel.org/driver-api/driver-model/devres.html)).
Automatic persistent-resource cleanup in Linux is therefore also a precedent;
its device lifetime differs from the proposed compiled code-version lifetime.
Linux BPF links already give supported attachments reference-counted ownership:
final release invokes the link-specific cleanup and drops its program reference.
`BPF_LINK_UPDATE` delegates replacement to supported link operations
([Linux v6.12 source, 2024, `bpf_link_free` and `link_update`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c)).
Cgroup links replace their attached program without detaching/recreating the link
([Linux v6.12 source, 2024, `cgroup_bpf_replace`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/cgroup.c)).
Pins retain references independently of a loader's file descriptors
([Linux v6.12 source, 2024, `bpf_any_get`/`bpf_mklink`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/inode.c)).
Thus scoped attachment cleanup and replacement are already available within BPF;
these APIs do not discover every Linux registration or jointly migrate a
subsystem's shared types and affected callers.
Linux already supplies asynchronous drain primitives. `cancel_work_sync()`
requires absence of racing enqueues for its post-return guarantee;
`disable_work_sync()` also prevents queueing while disabled
([kernel documentation, accessed 2026](https://docs.kernel.org/core-api/workqueue.html)).
`timer_shutdown_sync()` drains a callback and prevents rearming, addressing a
timer/workqueue cycle that ordinary synchronous timer deletion cannot close
([kernel documentation, accessed 2026](https://docs.kernel.org/driver-api/basics.html)).
Cordis formalizes revertible effects and reactive dependencies for dynamic
composition ([arXiv preprint, 2026; no conference venue asserted](https://arxiv.org/abs/2608.25512)).
The candidate advance is **automatic lifetime management of implementation
effects discovered from unchanged Linux register/unregister idioms**, retaining
ownership after calls return and rebinding it across verified stateful replacement.
This is version-lifetime management beyond transaction abort. Undo-call logging
and revertible composition already have precedents; the ledger alone is not new.

**Needs.** Sound discovery of registrations, object references, and asynchronous
effects; ownership by code version; cancellation/drain before retirement;
dependency-aware removal and atomic rebinding. Effects without a valid inverse
must block removal or require a specified handoff. Teardown must preserve shared
objects and resources belonging to other versions.
Existing managed resources must retain their device lifetime across code updates,
with release targets kept live or rebound. Discovering an existing cleanup must
not register a second release of the same resource.
An inverse call alone is insufficient: close producers before draining callbacks,
including cyclic producers, using admitted source/context-correct protocols.
For replacement, hand off pending application work; final-teardown suppression
must not silently discard work the new version owes. An empty ledger does not
establish that an external producer can no longer rearm retired code.

**Benefit.** Install a short-lived feature or diagnostic variant, then remove it
without stale callbacks, leaked timers, or reboot. Measure cleanup completeness
and pause time. Devres documentation reports **16 bytes of bookkeeping on 32-bit
machines and 24 bytes on 64-bit**, with debugging disabled
([kernel documentation, accessed 2026, §5](https://docs.kernel.org/driver-api/driver-model/devres.html)).
These are resource-record costs, not ledger-size estimates or speedups. Measure
ledger bytes per retained effect and peak overlap during switching; the cited
sources supply no transferable eBPFOS speedup.
Rex measured **42.6 ns versus 42.1 ns** for empty Rex/eBPF programs, but
**183.1 ns versus 130.4 ns** for acquiring/releasing a spinlock, including its
cleanup recording and helper-state tracking. These are reported means on an
EPYC 7551P with Linux 6.11
([USENIX ATC 2025, §§7.2–7.3, Table 2](https://www.usenix.org/system/files/atc25-jia.pdf)).
They distinguish entry cost from resource-use cost; they are not measurements
of persistent effect rebinding or an estimate of eBPFOS ledger overhead.

**Demonstration.** The [candidate inventory](../../experiments/m2-busybox-set/MILESTONE.md)
includes `pipe_fasync` in both pipe ops tables. Use it as a concrete registration
case: Linux's `O_ASYNC` pipe notifications deliver signals when input becomes
available ([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man7/pipe.7.html)).
After admitting the complete implementation, exercise registration/removal,
pending notification, blocked waits, and application exit during switching.
Distinguish application-owned subscriptions that survive a version switch from
version-owned registrations that must retire. Force failure at
preparation/migration/publication stages and confirm the
old service remains usable. Repeated cycles must return live registration and
allocation counts to the appropriate baseline. A timer/notifier absent from the
pipe closure belongs in a separate closure test, not a fabricated pipe result.
Where a genuine timer/work cycle exists, race rearming against retirement and
abort. Require no retired callback after release and preserved pending work after
handoff. Compare source cleanup with generated version cleanup under the same
race; the result must demonstrate automatic lifetime handling, not invention of
Linux's existing drain primitive.
Use a separate native Linux BPF-link attach/update/final-release run as a scoped
lifetime control. Report retained pins/references separately from retired effects;
loader exit alone is not evidence of complete teardown. The eBPFOS test must
cover the subsystem's discovered effects, not only a supported hook attachment.

## 4. Static least write privilege per function

**Prior work and delta.** Proof-carrying kernel extensions already restricted
packet-filter writes to scratch memory and enforced the policy before execution
([OSDI 1996, §3](https://www.usenix.org/legacy/publications/library/proceedings/osdi96/full_papers/necula/html/node11.html)).
Static access restrictions without per-access checks are therefore a direct
precedent. SPIN also enforced opaque interfaces at compile time and used
unforgeable typed pointers as capabilities; safe extensions were written in
Modula-3, while array bounds used a combination of static and runtime checks
([SOSP 1995, §3.1](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
Language-enforced sharing inside one address space is therefore also a precedent;
it is distinct from deriving fixed field authority for original Linux C functions.
WIT automatically derived writable object sets **per instruction** from
interprocedural points-to analysis of unmodified C/C++. It enforced colors at
runtime for unsafe writes and elided checks for statically safe writes. Its
implemented analysis was field-insensitive; write checks did not detect
overwriting another field inside the same object
([IEEE S&P 2008, §§1, 3, 6](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
Automatic fine-grained writable-set inference and static check elimination are
therefore also precedents; complete static field enforcement on Linux is the
proposed advance.
XFI supports byte-level memory permissions and different rights within one
module, combining static binary verification with inline guards. Its interface
restrictions do not prevent unsafe ordering of otherwise permitted calls
([OSDI 2006, §§2–3](https://www.usenix.org/legacy/event/osdi06/tech/full_papers/erlingsson/erlingsson.pdf)).
BGI instruments unchanged Windows drivers and interposes on their interfaces.
Its dynamic byte permissions allow direct writes to selected object fields and
reserve other fields for kernel operations; it also checks indirect calls and
object types, but does not restrict reads
([SOSP 2009, §§3–5](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/BGI-SOSP.pdf)).
In-object permissions and delegated kernel writes therefore have direct
precedents. The proposed delta requires static function-level enforcement,
rather than replacing a coarse module boundary with finer runtime checks.
Mondrix enforced word-granularity permissions between Linux modules
with modeled MMP hardware checking every access
([SOSP 2005, §§1–2](https://www.cs.utexas.edu/~witchel/pubs/witchel05sosp-mondrix.pdf)).
Fine-grained protection of legacy Linux is also a precedent; it does not establish
static, source-derived authority for each function. SVA compiled Linux to a typed
virtual instruction set
and combined analysis with runtime checks
([SOSP 2007, §§3–4](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
LXFI enforced write/call capabilities, inferred initial call privileges from
module imports, and partitioned a shared module into object-associated
principals. Annotated interfaces and inserted runtime checks enforced its policy
([SOSP 2011, §§2–5](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
Source-derived privileges and finer-than-module principals are therefore
precedents; static field authority for every compiled Linux function remains
the proposed distinction.
KSplit analyzed field sharing and synchronization for driver isolation
([OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe)).
µSCOPE profiled Linux instruction/object privileges and explored source-based
and automatically clustered compartments. Its privilege metrics and enforcement
costs are an analysis/model, with dynamic-coverage limitations, rather than an
implemented static permission boundary
([RAID 2021, §§5–8, 11](https://www.seas.upenn.edu/~andre/pdf/uscope_raid2021.pdf)).
Automatic fine-grained privilege analysis is therefore also prior work; an
observed-access profile cannot supply the sound authority contract required here.
PerspicuOS mediated privileged writes in a nested kernel
([ASPLOS 2015](https://nathandautenhahn.com/downloads/publications/asplos200-dautenhahn.pdf)).
The proposed distinguishing property is an enforced, source-derived field write
set **for every function**, independent of its component grouping, with static
admission instead of dynamic write mediation.
HAKC also enforced native-kernel compartment policies using runtime pointer
authentication/tagging; its reported overhead was estimated with instruction
analogs rather than measured on real PAC/MTE enforcement
([NDSS 2022, §6.A](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf)).
Low-cost kernel least privilege is therefore a prior goal; the claimed advance
must be the static per-function field contract on automatically compiled Linux.
BULKHEAD automated native Linux module isolation with PKS, switch gates, and
monitor-validated zero-copy ownership transfer; its protection granularity is
pages/compartments, not statically admitted per-function field access
([NDSS 2025, §§V–VI](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).

**Needs.** Sound alias/effect analysis and immutable authority contracts; actual
stock-verifier enforcement of field bounds, lifetime, access kind, and call
authority. Casts, helpers and regrouping must preserve fixed contracts;
inlining must retain the stated constituent contract.
Computing permissions from trusted source limits accidental code behavior; it
does not establish that the source has semantically minimal privilege.
Distinguish a function's own stores from effects reachable through approved
callees. An authorized callee may write a field its caller cannot directly
modify; target, argument and object-authority contracts must constrain that
delegation. A local write set alone does not bound all effects of invoking the
function or prove correct sequencing of permitted operations.
Inlining combines constituent authority under the design's safety unit. A union
of their field sets does not retain each original body's separate permissions
unless the representation also preserves and enforces store origin.
Field authority alone does not establish tenant/object isolation: restricting
field names does not determine which tenant's correctly typed object may be
supplied. Object authority and valid call arguments are separate obligations.
Report the precision of authority discovery: a whole-object or whole-type
permission inferred because aliases remain unresolved is weaker than an exact
field contract. Reject unsupported authority rather than silently broadening it.

**Benefit.** Restrict memory corruption's reach without a check on each write.
“Near-zero overhead” is a hypothesis about incremental authority enforcement,
not total eBPFOS cost. PerspicuOS reported **<1% average Apache overhead and
2.7% kernel-compile overhead** for its different enforcement architecture
([ASPLOS 2015, abstract](https://nathandautenhahn.com/downloads/publications/asplos200-dautenhahn.pdf)).
The PCC packet filters had **no runtime checking overhead**, with **1–3 ms
one-time proof validation** on DEC Alpha
([OSDI 1996, abstract](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking)).
Those costs concern hand-written filters, not automatic Linux componentization.
µSCOPE modeled up to **500× (99.8%) aggregate privilege reduction at 15%
kernel-time overhead** under its PageTable+EPT cost profile. This is neither
measured enforcement overhead nor a write-only field-authority result
([RAID 2021, §8.3, Figure 6](https://www.seas.upenn.edu/~andre/pdf/uscope_raid2021.pdf)).
WIT's Windows/Phoenix evaluation reported **10% mean / 25% maximum runtime
overhead** on nine SPEC CPU2000 programs, and **4% / 13%** on nine Olden programs
([IEEE S&P 2008, §7.1](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
These application instrumentation costs are not kernel measurements or a
matched estimate of eBPFOS's incremental field-authority cost.
BGI reported **6.4% mean CPU overhead**, summarized as **0–16%**, for its
16-extension Windows Vista evaluation. Tests used a 2.66 GHz Core2 Duo and
4 GB RAM; recovery was normally disabled. Its Xframe UDP-send result had
**16.06% additional kernel CPU time and 10.26% lower throughput**
([SOSP 2009, §§1, 8, Table 6](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/BGI-SOSP.pdf)).
These are dynamic isolation costs with different protection scope, not static
permission overhead or a BusyBox prediction.
Mondrix's full-system simulations reported **3.3–14.8% extra modeled cycles**
in Table 5 and **1.1–10.2% less free kernel memory** in Table 7; stricter network
buffer permission revocation increased the web-server cost to **19.1%**
([SOSP 2005, §5.2](https://www.cs.utexas.edu/~witchel/pubs/witchel05sosp-mondrix.pdf)).
These are modeled hardware/software costs, not real-hardware or eBPFOS results.
BULKHEAD reported **2.44% average overhead** across its Phoronix benchmarks
with **160 isolated LKMs** on Linux 6.1; Table V includes **7.29%** for one
nginx setting, so the mean is not a worst-case bound
([NDSS 2025, §VII-B, Table V](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
This supplies a closer low-cost native-isolation comparison, not an eBPFOS
overhead forecast or evidence of identical protection scope.
LXFI's stressed network-driver test preserved TCP throughput but reduced UDP
throughput by **35%** and increased CPU utilization **2.2–3.7×**
([SOSP 2011, abstract and §8.4](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
This illustrates why throughput, CPU cost, and enforcement scope must be reported
together rather than treating unchanged throughput as zero overhead.

**Demonstration.** Within a complete pipe closure, grant a selected function its
original field set and try mutations that write a neighboring valid field,
reach it through an alias, invoke an unauthorized export, or publish an
unauthorized pointer. Show actual verifier rejection under the fixed contract
and unchanged valid output in KVM.
Include a positive control in which an approved callee performs its permitted
field write although its caller cannot directly write that field. Repeat with
and without inlining, identifying the resulting safety unit and enforced
contract. Rejecting the valid delegated operation would fail the source-semantics
requirement; accepting an unauthorized direct store after unioning permissions
supports only the explicitly combined unit, not separate source-body privilege.
Measure added instructions and cycles relative to the same admitted closure
without that authority restriction. A compiler diagnostic alone cannot support
a verifier-enforced claim.
For the admitted closure, report permitted function/field-write pairs under the
enforced contracts and under a component-wide union of those contracts. Separate
direct-store permission from approved-callee effects, and list unresolved alias
sites rather than counting them as narrowed authority. This quantifies the
granularity benefit; it is not an exploit-prevention percentage or a proof of
semantically minimal privilege. Workload-observed writes are a coverage
diagnostic, never the basis for denying an unobserved but valid Linux operation.
The [write pilots](../idioms/kernel-writes.md) establish selected original
stores in checked private fixtures; descriptor read-only bits remain source
metadata, not enforced verifier permissions. They do not establish shared-object
field authority, ownership transfer or migration-root repair. The partial
[BTF write census](../../experiments/m2-busybox-set/PARTITION.md) maps declared
members, not object ownership; unresolved writes prevent complete authority
claims. A nominal type alone grants no bounds or lifetime.
Keep both fields inside the same live object and component: ordinary object
bounds and component isolation should admit the valid comparison access, while
the selected function's fixed field authority should reject it. Separate this
from an out-of-bounds mutation that ordinary memory-safety admission already
rejects. If inlining changes the safety unit, state the constituent authority
and test the corresponding combined contract.

## 5. Per-application debloating: load only needed functions

**Prior work and delta.** Ordinary Linux already auto-loads modules through
`request_module`; callers must check that the requested service became available
([kernel API documentation, accessed 2026](https://docs.kernel.org/core-api/kernel-api.html#kernel-module-auto-loading)).
Its module loader/unloader manages existing module units
([Linux source, accessed 2026](https://raw.githubusercontent.com/torvalds/linux/master/kernel/module/main.c)).
Loading code only when needed is therefore also a basic kernel capability;
automatic per-function verified closures and state/effect retirement are the
proposed distinction. MultiK already supported function/basic-block kernel
reduction. Its Apache example removed **93.68% of code and 19 of 23 evaluated
known vulnerabilities** ([2019 preprint, abstract and §4](https://arxiv.org/pdf/1903.06889)).
FACE-CHANGE already recovered missing code after incomplete profiling and could
load new views without restarting the guest
([DSN 2014, §§I, III](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
KASR already restricted execution by lifetime phase
([RAID 2018, §4](https://arxiv.org/pdf/1802.07062)).
SHARD combines static reachability and profiling to restrict kernel execution
for each application/syscall using VMX/EPT code views. Potentially reachable
unprofiled paths run through a hardened CFI variant, while unreachable paths
terminate the application
([USENIX Security 2021, §§7–8](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
Fine-grained dynamic code exposure is therefore also demonstrated prior work;
view switching does not statically admit the implementation or migrate its state.
Compile-time Linux tailoring also predates this proposal
([NDSS 2013](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
Chanet et al. already used whole-system link-time rewriting to remove unused
Linux syscall handlers and specialize constants, without changing source. Their
two embedded systems ran statically linked BusyBox/uClibc
([LCTES 2005, §§3, 5; author-uploaded paper](https://www.researchgate.net/publication/221655229_System-wide_compaction_and_specialization_of_the_linux_kernel)).
Cozart composed offline application/environment configurations and incrementally
built kernels when requirements changed
([POMACS 4(1), 2020, §§4.4–4.5](https://tianyin.github.io/pub/cozart.pdf)).
Hacksaw removes drivers and dependent functions according to hardware inventory
and dependency analyses. It deletes module files and patches built-in functions
with returns/NOPs in offline images
([CCS 2023, §§4–5](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
Hardware-dependent kernel reduction is therefore another baseline; patched-out
function counts do not establish released resident text memory.
The candidate delta is loading and retiring dependency-complete verified
functions with their state/effects as an application's needs change, without
rebuilding or rebooting the whole kernel. Composing application requirements,
dynamic debloating, demand recovery, and phase-dependent code access are already possible;
the distinguishing property is statically admitted implementation lifetimes.
A training trace is not a completeness proof.

**Needs.** Conservative reachability including indirect calls, interrupts,
cleanup, uncommon error paths, and shared system services; generic safe loading
on legitimate new demand. Global removal and restricting one application's
reachable code are different properties. If another tenant's code remains
globally callable, per-application attack-surface reduction is unproven.
Every published entry still requires its complete admitted call closure,
including cold callees. A missing profiling observation cannot justify evicting
a reachable callee. Prepare dependencies before enabling a new entry/path;
retirement must remove or rebind all callers and asynchronous references before
freeing code. Interrupt-context paths must retain their required admitted
closures rather than depend on a loader that may sleep.
Keep boot/hardware and shared-service requirements separate from application
traces. Cozart found up to **79% of observed kernel features** only during boot
in its study ([POMACS 2020, §§1.2, 7.1](https://tianyin.github.io/pub/cozart.pdf));
this is a coverage warning, not an eBPFOS missing-function estimate.

**Benefit.** Less resident text and fewer reachable unused implementations.
KASR reported **64% attack-surface reduction** and average overheads of **0.23%
for SPECint and 0.90% for httperf** against its Xen baseline; respective maxima
were **1.47% and 1.94%**, so “under 1%” is not a worst-case bound
([RAID 2018, §6](https://arxiv.org/pdf/1802.07062)).
These counts apply to those profiles/kernels, not to verified BusyBox or present
Linux vulnerability coverage. eBPFOS must measure reachable code and resource
cost, not simply count unloaded functions.
SHARD reported **181× less exposed kernel code on average**; its metric excludes
potentially reachable CFI-hardened code. In a single-thread Linux 4.14 VM, it
measured **6.83% average Redis overhead** and **22.21% average NGINX latency
increase**
([USENIX Security 2021, §§9.1, 10.1, 10.3](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
These are code-exposure and runtime-cost results, not resident-memory savings.
Hacksaw reported averages of **45.0% fewer module files and 30.0% fewer
kernel-image functions** across twelve Linux images and seven virtual hardware
inventories
([CCS 2023, §§6.1–6.2](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
Those hardware-based removal counts do not predict application-specific savings
on an already minimal BusyBox configuration.
Cozart's six server workloads saved **4,012–4,016 KB** of kernel-binary memory
and reduced boot time **13.00–13.93%** against Ubuntu 18.10's Linux 4.18.0
([POMACS 2020, §5, Table 3](https://tianyin.github.io/pub/cozart.pdf)).
These static-build savings do not predict a live loader's net memory benefit.
The BusyBox compaction study reduced post-initialization kernel memory footprint
**16.1% on i386 Linux 2.4.25 and 16.2% on ARM Linux 2.4.19**, including code and
static data. Basic-block factoring degraded average LMbench performance
**4.3% and 1.9%**, respectively; disabling it avoided degradation
([LCTES 2005, §§5.2, 5.5](https://www.researchgate.net/publication/221655229_System-wide_compaction_and_specialization_of_the_linux_kernel)).
These results motivate measuring resident memory and workload time separately;
they are neither current-Linux forecasts nor live loading results.

**Demonstration.** On the minimal kernel, contrast kernel closures for BusyBox
`cat`, pipe pipelines, and a broader applet suite. Include error/cleanup tests
and interrupt/system closures. Remove a now-unneeded closure, then add a workload
needing it. Report text bytes, admission/first-use delay, remaining executable
entry reachability, and behavior on paths not observed during training.
Compare with a statically linked kernel built for the same requirements, as
well as the generic admitted kernel. Static size reduction alone cannot establish
the benefit of changing application requirements while running.
Hold the hardware inventory fixed and use an already hardware-tailored native
baseline, so removing irrelevant drivers does not inflate the application's
contribution. Run two applications with overlapping closures and report shared
physical text versus each application's allowed entries: total memory follows
the union of retained dependencies, while tenant exposure needs separate
enforcement. Measure both after one application exits.
Account for JIT text, retained IR/bytecode,
BTF, ledger/runtime allocations, and overlapping old/new versions; report peak
and steady-state total memory. A smaller function inventory may still consume
more memory. Exercise a cold legitimate dependency without retiring another
tenant's still-referenced closure.
Report both functions exercised by the workload and functions retained to close
its possible calls. Their difference measures the cost of conservative loading;
it is not evidence of removable code.

## 6. Different subsystem versions per container or tenant

**Prior work and delta.** MultiK ran multiple application-specialized Linux text
images without virtualization and shared the original kernel data; it also
evaluated Docker deployments ([arXiv preprint 2019, §3.2 and appendix A.1; no conference
venue asserted](https://arxiv.org/pdf/1903.06889)). FACE-CHANGE previously switched
application-specific minimized code views inside one guest
([DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)), and Drawbridge
provided per-application OS personalities above a host ABI
([ASPLOS 2011](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/asplos2011-drawbridge.pdf)).
VINO's graft-point handle already replaced a member function for a specified
object; the class designer selected eligible functions
([OSDI 1996, §3.4](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm)).
Object-level implementation binding itself is therefore also a precedent.
DynAMOS explicitly proposed multiple editions of a specialized subsystem for
different processes in the same OS
([EuroSys 2007](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Linux livepatch also permits old/new function versions across tasks during a
per-task transition toward one patch state
([kernel documentation, accessed 2026, §3](https://docs.kernel.org/livepatch/livepatch.html)).
That transition protocol is distinct from independently managed, persistent
object-associated variants for tenants.
X-Containers ran a Linux-derived LibOS per container on Xen PV. Processes and
their LibOS shared a privilege level; the container supplied the isolation unit
([ASPLOS 2019, §§1–2](https://people.csail.mit.edu/delimitrou/papers/2019.asplos.xcontainer.pdf)).
Per-container Linux implementation instances are therefore also a precedent,
with a different isolation contract and separate kernel state.
vKernel maintains private container code/data in Rust kernel modules while
sharing the remaining host kernel. Inline hooks select a PID-namespace-associated
instance, and rebinding a new module updates it without restarting the container;
its case studies include private futex state and container-specific kernel parameters
([IEEE Transactions on Computers 73(7), 2024, §§III–IV](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
Selected private kernel code/data and live per-container replacement on one
shared host are therefore direct precedents. That result does not establish
automatic unchanged-Linux closure admission or shared-type migration/retirement.
Thus “different kernels for applications on one host” is already possible.
The proposed advance is independently verified **implementation versions of
selected subsystems**, with generated authority and state/effect retirement
contracts. Concurrent implementation editions themselves are not new.

**Needs.** Bind versions to kernel objects rather than just the current task;
retain common shared layouts/contracts; account for IRQ/workqueue execution and
descriptor inheritance/transfer. Keep the version association with a transferred
object. Tenant-specific incompatible versions of a shared type are outside the
current one-layout design. Equal BTF layouts are insufficient when implementations
assign incompatible meanings to shared fields or globals. A real cross-Linux-version
tenant experiment must satisfy those semantic contracts, not just load two copies.
Preserve source-observable identity tests too: Linux's `get_pipe_info` checks
`file->f_op` against the anonymous/FIFO pipe tables
([Linux source, accessed 2026](https://raw.githubusercontent.com/torvalds/linux/master/fs/pipe.c)).
Cloning an ops table can break that check even when signatures/layouts match.
Object-associated variants need a generic binding/identity argument covering
such comparisons; equal BTF types alone cannot justify the transformation.
Pipe creation binds both endpoints to the same `pipe_inode_info`
([Linux source, accessed 2026, `create_pipe_files`](https://raw.githubusercontent.com/torvalds/linux/master/fs/pipe.c)).
`dup`/`fork` share open-file descriptions; `SCM_RIGHTS` transfers a reference,
rather than creating independent file state
([Linux man-pages, accessed 2026: open](https://man7.org/linux/man-pages/man2/open.2.html),
[unix](https://man7.org/linux/man-pages/man7/unix.7.html)).
Registered io_uring files also retain kernel references after their original
descriptors close; tagged removal notifications wait for in-flight users to
finish ([liburing documentation, 2025; accessed 2026](https://kernel.googlesource.com/pub/scm/linux/kernel/git/axboe/liburing/+/refs/heads/master/man/io_uring_registered_files.7)).
The object/root inventory must cover these retained references when that feature
is configured. Creator exit or an empty process descriptor table does not alone
permit variant retirement.
Thus an object shared across groups needs one coherent binding or an explicitly
compatible cross-variant protocol. Updating its layout cannot remain local to
one tenant. Preserve shared resource accounting too: pipe allocation/free adjusts
`user_struct.pipe_bufs`, across compatible implementations
([Linux source, accessed 2026](https://raw.githubusercontent.com/torvalds/linux/master/fs/pipe.c)).

**Benefit.** Roll out a compatible subsystem update to one tenant while keeping
others on the old implementation; avoid separate whole-kernel instances. MultiK
reported **0.19% Apache overhead** in its specialization example, which sets a
strong overhead comparison, not an eBPFOS estimate
([2019 preprint, abstract](https://arxiv.org/pdf/1903.06889)).
X-Containers' micropython memory breakdown attributed **8.8 MB to X-LibOS**,
including kernel segments, stacks, page tables and slab allocations
([ASPLOS 2019, §5.7, Figure 9b](https://people.csail.mit.edu/delimitrou/papers/2019.asplos.xcontainer.pdf)).
This is one instance's measured cost, not projected savings from shared variants.
vKernel reported **about 2.5 s** to build an instance offline from its default
security profile; its Alpine container-startup comparison included module loading
but excluded that build
([IEEE Transactions on Computers, 2024, §V-A](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
Preparation outside a startup measurement is not free; distinguish prebuilt
reuse from application-triggered compilation/admission and first-use delay.

**Demonstration.** Run two BusyBox pipeline groups using distinct compatible pipe
implementations on one minimal kernel. Update one group's objects, transfer or
inherit a descriptor between groups, and exercise deferred work. Compare both
groups with their own native implementation oracles. Measure interference and
variant text/state footprint. Namespace labels alone do not prove isolation.
Test independent pipes and a pipe shared between groups separately; close the
creator's descriptor while the other group retains its reference and continues
I/O. Retire a variant only after its entry/effect references are rebound or
released. Check aggregate buffer accounting across
allocation, resizing and final release. At milestone one, exercise shared
references through the admitted closure's exports. Actual `dup`/`fork` and
`SCM_RIGHTS` tests require the minimal kernel and their complete call closures.
Include `F_GETPIPE_SZ` and splice lookup after publication and descriptor
transfer, so the source's ops-table identity test is exercised too.
On a configuration with the complete io_uring closure admitted, register a pipe
endpoint, close its original descriptor, and switch while fixed-file I/O remains
pending. Remove the registration with an operation in flight; check completion
and any tagged removal notification against the native oracle. All retained
bindings must be rebound or released before retirement. This is an additional
minimal-kernel experiment, not evidence from a pipe-only closure.
Compare total memory per tenant with separate kernel instances under matched
workloads and stated isolation contracts; counting only extra variant text
cannot establish a density benefit.
Use container-associated code/data selection as a control, then exercise the
shared-object transfer and retirement obligations that distinguish this design.
Report cold preparation as well as reuse of an already admitted variant.

## 7. Live component regrouping without changing authority (added)

**Prior work and delta.** Knit composed existing C systems components using
static linking specifications and could flatten programmer-selected groups for
cross-component inlining and ordinary compiler optimization. Its demonstrated
composition analyses checked declared constraints, not every memory access;
it explicitly targeted configuration-time composition rather than live updates
([OSDI 2000, §§1, 4, 6](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
Recovering optimization across component boundaries is therefore prior work.
FlexOS decouples OS protection choices from its
implementation and explores configurable compartmentalization
([ASPLOS 2022, §§3–4](https://owl.eu.com/papers/flexos-asplos22.pdf)).
SPIN's dynamic linker could combine existing domains into aggregate namespaces,
without exporting additional symbols during resolution
([SOSP 1995, §3.1](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
Runtime composition of groups is therefore also a precedent. CubicleOS separated
existing Unikraft/application components using MPK and developer-managed sharing
windows, retaining zero-copy ordinary call interfaces
([ASPLOS 2021, §§3–5](https://www.doc.ic.ac.uk/~lvilanov/publications/files/asplos21_cubicleos.pdf)).
µSCOPE already clusters frequently interacting Linux functions to explore
privilege/performance tradeoffs, with modeled enforcement costs
([RAID 2021, §§6.2, 8.1–8.3](https://www.seas.upenn.edu/~andre/pdf/uscope_raid2021.pdf)).
CubicleOS's groups are protection domains; eBPFOS's proposed groups govern loading,
optimization and replacement while function authority stays fixed.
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
Knit's Clack IP-router flattening reduced packet traversal from **2,411 to
1,574 cycles** on 200 MHz Pentium Pro machines; only the router was flattened
([OSDI 2000, §6, Table 1](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
This is a static composition result in an OSKit-derived kernel, not live Linux
regrouping or an eBPFOS speedup forecast.
CubicleOS's SQLite partition experiment reported **4.1× native-Linux query time
with three cubicles and 5.4× with four**, separating RAMFS from the virtual file
system in the latter configuration
([ASPLOS 2021, §6.5](https://www.doc.ic.ac.uk/~lvilanov/publications/files/asplos21_cubicleos.pdf)).
That measures a protection-domain partition change across deployments, not live
regrouping or an expected eBPFOS speedup. Compare optimization gains with the
cost of rebuilding/admitting the larger update closure.
The current [partition diagnostic](../../experiments/m2-busybox-set/PARTITION.md)
has 972 source groups and 63.24% cross-group calls among mapped ftrace-visible
calls. That motivates measuring locality; omitted inlined/notrace calls prevent
treating it as all-call frequency or a predicted optimization gain.

**Demonstration.** Build the complete pipe closure in two legal groupings, one
favoring a measured hot edge and one allowing a smaller cold-path update.
Switch under load with unchanged layouts. Report instructions/cycles, rebuilt
functions, verification time, text bytes, and repeated unauthorized-write
rejections. Compare fixed merged, fixed split, and live-regrouped closures under
matched LLVM settings: faster merged code alone demonstrates inlining, while
live regrouping must justify its preparation cost against the fixed choices.
This is an optional extension after the main switch demonstration.

## 8. Instrumented variants of any function on demand

**Prior work and delta.** KernInst inserted generated code before almost any
instruction of an unmodified running Solaris kernel; its implementation relied
on privileged/trusted instrumentation, with broader safety checking discussed
as future work ([OSDI 1999, abstract and §5](https://www.usenix.org/legacy/events/osdi99/full_papers/tamches/tamches_html/tamches.html)).
DTrace already provided dynamic kernel/user
instrumentation with **zero probe effect when disabled** and about **30,000
kernel instrumentation points** even on small systems
([USENIX ATC 2004](https://www.usenix.org/conference/2004-usenix-annual-technical-conference/dynamic-instrumentation-production-systems)).
Linux Kprobes probes most kernel code but excludes blacklisted locations
([kernel documentation, accessed 2026](https://docs.kernel.org/trace/kprobes.html)).
KCOV already uses compiler instrumentation for per-task coverage and comparison
operands; remote coverage requires annotated kernel-thread or softirq sections.
It deliberately excludes some nondeterministic execution
([kernel documentation, accessed 2026](https://docs.kernel.org/dev-tools/kcov.html)).
Dynamic ftrace already selects eligible functions and patches out disabled
profiler calls. Its `tracing_on=0` control only stops buffer recording and may
leave tracing overhead
([kernel documentation, accessed 2026, “set_ftrace_filter” and “tracing_on”](https://docs.kernel.org/trace/ftrace.html)).
KCSAN already combines compile-time race instrumentation with runtime on/off
controls and function-level report filtering
([kernel documentation, accessed 2026, “Selective analysis” and “DebugFS interface”](https://docs.kernel.org/dev-tools/kcsan.html)).
Runtime diagnostic selection is therefore also a precedent; filtering reports
is distinct from replacing and retiring the instrumented implementation.
Linux Runtime Verification already compares execution traces with formal models
and provides monitor enable/disable controls and selectable reactions
([kernel documentation, accessed 2026](https://docs.kernel.org/trace/rv/runtime-verification.html)).
Runtime invariant checking is therefore also prior work.
Bento also added provenance tracking by live-upgrading its safe Rust filesystem
([FAST 2021, §§3.4, 5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
Installing a diagnostic implementation with language safety is also prior work.
The incremental opportunity is to admit an instrumented Linux implementation
under the original function's authority, then retire its code and effects under
the same switching contract. Internal-state/branch instrumentation and on-demand
observability themselves are not new.

**Needs.** Compiler insertion, bounded telemetry, context-correct instrumentation,
and epoch retirement. A proposed diagnostic helper must own its telemetry fields
and be called through a typed, declared export; admit its complete closure too.
Inserting counters cannot grant the instrumented function direct writes to
diagnostic buffers or enlarge its original kernel-field authority. Authorizing
the diagnostic call while preserving those rights is an implementation
obligation. “Any function” is limited to admitted units, including inlined
callees, in supported contexts. Entry/NMI paths and the verifier/runtime's own
instrumentation require separate demonstrations.
Semantic monitors need a specified observable invariant and a consistent snapshot
under the source's synchronization. Linux's sample `wip` monitor documents
inconsistencies when a preemption-state change and its trace event are separated
by an interrupt ([kernel documentation, accessed 2026](https://docs.kernel.org/trace/rv/monitor_wip.html)).
Memory-safe event recording alone does not justify the monitor's interpretation.
A diagnostic must preserve context/locking
rules and report failure without crashing the service. Removing the code must
also drain its telemetry users and release version-owned diagnostic state.

**Benefit.** Diagnostics without permanently instrumenting every function.
Measure enabled, recording-disabled, and fully retired variants separately;
DTrace and dynamic ftrace prevent claiming negligible disabled-probe overhead
as a new capability.
Monitoring permitted-field state transitions can help diagnose logical faults
that memory-safety admission does not reject. This is runtime detection with
measured coverage, not additional static proof or automatic recovery.

**Demonstration.** Switch pipe read/write variants with counters for internal
branches and ring occupancy, then remove them during workload execution.
Compare stream semantics and poll/block behavior, count dropped telemetry, and
measure enabled overhead plus performance after retirement. Claim the measured
closure's coverage, not universal instrumentation.
Once field authority is enforced, require the same unauthorized kernel-field
store to fail admission in both ordinary and instrumented variants. Show that
retirement releases observer buffers and callbacks after their last user drains;
stopping recording alone does not demonstrate teardown.
Optionally add a read-only monitor at a source-synchronized boundary for an
explicit pipe invariant, such as occupancy not exceeding capacity. Compare
counter-only and monitored variants, and test a separately labelled, statically
admitted logical mutation that violates that invariant without an invalid
memory access. Report detection and missed cases separately from admission;
exercise concurrent valid execution to measure false alarms as well. Do not
disable verifier checks to create the fault. Measure diagnostic-state
retirement as well as restoration of the uninstrumented path's performance.

## 9. Profile-guided re-optimization while code runs

**Prior work and delta.** KernInst already profiled, repositioned, and replaced
running Solaris 7 TCP code, and could instrument/re-optimize installed versions
([Workshop on Binary Translation, 2001, §§2–3, 6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Online optimization of an existing commodity kernel is therefore demonstrated
prior work. Morpheus adds automatic online LLVM specialization and verifier
admission for Linux-hosted eBPF networking programs
([ASPLOS 2022, §§4–6](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
The remaining delta is the complete automatically compiled Linux implementation
closure with fixed function/type authority and shared state/effect retirement.
Online PGO alone should not define the paper.
Linux also documents production profiling, profile merging, and rebuilding with
AutoFDO ([kernel documentation, accessed 2026](https://docs.kernel.org/dev-tools/autofdo.html));
profile collection and recompilation themselves are available mechanisms.

**Needs.** Profiling, preserved LLVM IR, standard LLVM optimization, stock BPF
codegen/verifier/JIT, and epoch publication. No project-specific JIT or code cache.
Preserve function contracts; profile likelihood is not a valid correctness
assumption. Discard stale profiles or unprofitable variants.
An optimized phase must save more execution time than the measured preparation,
publication, and interference costs. For equal completed work, report total
elapsed time including those costs, alongside steady-state throughput. A profile
shift that arrives before break-even should leave the generic version in place.

**Benefit.** Adapt to workload phases without restarting the application.
KernInst reported **36.0 s → 33.6 s** Web-client benchmark time and **6.6 μs →
5.44 μs** per invocation of `tcp_rput_data` and its callees on UltraSPARC Solaris
([WBT 2001, §6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus reported **2× Router throughput** with high-locality, single-core,
64-byte traffic. Its Katran worst case took **569 ms** for analysis,
instrumentation/optimization and map reading, **151 ms** for bytecode generation,
and **6.1 ms** for injection
([ASPLOS 2022, §§6.1, 6.3, Table 3](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
These networking results separate preparation from publication; they do not
predict BusyBox gains or whole-subsystem admission cost.
A Meta developer also reported **2% improvement for one production application**
after kernel BOLT optimization ([LLVM developer report, 2024; not peer reviewed](https://discourse.llvm.org/t/optimizing-the-linux-kernel-with-autofdo-including-thinlto-and-propeller/79108)).
*One Profile Fits All* reported **8.02% average end-to-end speedup with a pooled
profile versus 10.03% with application-specific profiles**, across eight data
center applications on Linux 5.11/LLVM 13.0.0
([ACM SIGOPS Operating Systems Review 56(1), 2022, §§2.1, 4](https://meugur.github.io/files/one-profile-fits-all-osr-22.pdf)).
Those are code-layout optimizations, not live data-layout specialization or a
measurement of online publication. The inference for eBPFOS is to include a
strong pooled-profile baseline before attributing gains to per-application PGO.
These measurements do not predict savings after profiling/build/publication costs.

**Demonstration.** Alternate small-message and bulk BusyBox pipe phases; collect
profiles, rebuild the closure, and switch under load without a layout change.
Compare generic, pooled-profile offline PGO, application-specific offline PGO,
and online PGO with matched compiler settings. Report end-to-end cycles, pause,
compiler/admission cost, and break-even phase length; a faster hot loop alone is
insufficient.
Charge profiling and background compilation CPU to the result, even when they
run on a separate core. Test phase lengths both above and below measured
break-even and retain the unoptimized execution as a control.

## 10. Live kernel data-layout diversification (added)

**Prior work and delta.** A MINIX-based system already permuted structure
members and migrated live state between differently randomized OS-process
variants ([USENIX Security 2012, §§5–6](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
Its transformation applied the same new layout to all static/dynamic objects
of a structure type; uniform per-type relayout is also a precedent. It excluded
packed structures and could decline types used through unsafe layout-dependent
casts ([USENIX Security 2012, §5](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
Adelie also continuously re-randomized native Linux modules, including stack
and code-address protections ([ASPLOS 2022](https://www.ssrg.ece.vt.edu/papers/asplos22.pdf)).
Live OS diversification is therefore prior work. The narrower opportunity is
compiler-generated field-layout changes of shared monolithic Linux objects,
with every accessor statically admitted and published in one type epoch.
This is another use of migration, not a stronger paper headline than upgrading.

**Needs.** A generic LLVM relayout pass with matching BTF, complete alias/object
discovery, and regenerated accessors/migrations. Preserve semantic field identity
and authority. Exclude hardware/wire/userspace ABIs and layout-dependent idioms
unless their representation contract is preserved. The shared type changes for
all tenants; this does not provide concurrent per-tenant layouts.
The relayout pass must identify source layout assumptions, including raw-offset
casts and cross-field accesses, and preserve them or decline the transformation.
Stock bounds admission of the transformed code does not establish that its new
offsets preserve the source's abstract behavior.

**Benefit.** Refresh representations without reboot or lost buffered state.
The 2012 ASR system reported **<5% average runtime overhead** on SPEC and
syscall-intensive benchmarks and **around 15% memory increase** for its combined
randomization mechanisms ([USENIX Security 2012, abstract](https://www.usenix.org/conference/usenixsecurity12/technical-sessions/presentation/giuffrida)).
These are costs of that MINIX design, not predicted eBPFOS costs. Any additional
security benefit needs a specified threat outside the established admission
guarantees and its own evaluation; verifier-rejected memory errors are not a
diversification result.

**Demonstration.** After the complete pipe closure switches correctly, generate
several supported internal field reorderings from the same unchanged source.
Cycle epochs with live data, poll users, and blocked calls. Compare exported
behavior and retained field values with the native oracle, not raw bytes between
different layouts. Report changed offsets, migration/pause distributions, text
and object bytes, and retained aliases. This demonstrates diversification's
mechanism; it does not establish an attack-prevention rate.
Include a compiler control with an unsupported layout-dependent access and
confirm that the original layout remains selected. Report which types and
accessors can actually change; do not infer universal relayout from one movable
structure.

## 11. Function-granular fault containment and micro-reboot

**Prior work and delta.** Microreboot already restarted individual JBoss
application components or dependent groups, keeping important state in separate
stores. Safe retries required idempotence, rollback, or compensation; restarting
code did not repair arbitrary corrupted shared state
([OSDI 2004, §§2, 3.2, 7](https://www.usenix.org/legacy/events/osdi04/tech/full_papers/candea/candea_html/index.html)).
Nooks isolated/recovered existing Linux extensions;
in **2,000 fault-injection tests** it automatically recovered **99% of faults
that otherwise crashed Linux** ([SOSP 2003, abstract and §5](https://nooks.cs.washington.edu/nooks-sosp.pdf)).
Shadow drivers subsequently preserved application service through selected
Linux driver failures by recording configuration, servicing requests during
recovery, and reconstructing class-specific driver state
([OSDI 2004, §§3–4](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html)).
Transparent recovery of existing Linux implementations is also a precedent;
safe code replacement alone does not supply that recovery machinery.
SafeDrive provided per-pointer checking for existing Linux C drivers using
Deputy annotations, static analysis and inserted runtime checks, then unloaded
and restarted failed drivers. Its prototype did not restore driver state or
sessions ([OSDI 2006, §§2–4](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Fine-grained language-based Linux containment and compensation-based recovery
are therefore also precedents.
Akeso retrofitted request-level recovery into Linux using compiler-inserted
state logging and cross-thread dependency tracking, with **132 changed/added
source lines** in its port. Rollback includes dependent requests; it is not
restricted to driver or extension code. Fault detection is supplied separately,
and device/user-space consistency remain limitations
([ASPLOS 2009, §§3, 5–7](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
Recovery of existing Linux core code therefore has a direct precedent; the
proposed distinction needs both static admission and safe implementation
retirement, plus an actual state-recovery mechanism.
LXFI enforced API integrity, but its checked policy violations panicked the
kernel ([SOSP 2011, §3](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
That is an integrity-enforcement precedent, not a micro-reboot result.
Theseus recovered core-component faults in a system designed for state control
([OSDI 2020, §7.2](https://www.usenix.org/system/files/osdi20-boos.pdf)).
RedLeaf recovered failed safe-language driver domains through shadow drivers
([OSDI 2020](https://users.cs.utah.edu/~aburtsev/doc/redleaf-osdi20.pdf)); Otherworld
resurrected applications after rebooting a crashed Linux kernel, rather than
restarting one subsystem ([EuroSys 2010](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf)).
Rex combines safe Rust with runtime stack, exception and timeout handling.
On panic it removes the extension, its maps and other extensions sharing those
maps; this is crash-stop containment, not state-preserving service restart.
Its watchdog defers termination inside helpers and cannot interrupt extensions
already running in hard-interrupt/NMI contexts
([USENIX ATC 2025, §§5.5–5.7](https://www.usenix.org/system/files/atc25-jia.pdf)).
KFlex separates verified kernel-resource safety from runtime-isolated extension
heaps ([SOSP 2024, §3](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf));
heap isolation is not static verification of heap accesses. The proposed delta
is source-derived per-function protection throughout Linux plus replacement of
the affected closure, not the invention of kernel fault recovery.
Verifier acceptance alone has failed to provide containment in existing eBPF:
Jia et al. demonstrated a kernel crash through a `bpf_sys_bpf` helper argument
whose nested NULL pointer was not checked, and ran nested `bpf_loop` calls for
**800 seconds** while holding RCU, observing stalls
([HotOS 2023, §2.2](https://sigops.org/s/conferences/hotos/2023/papers/jia.pdf)).
These are historical examples, not claims of unfixed current vulnerabilities.
Complete implementation admission addresses the native-helper gap; bounded
execution steps still need a composition argument for system availability.

**Needs.** Static rejection of unsafe code, and separately a fault detector,
recoverable state, lock/reference repair, and defined client-visible recovery.
Valid writes can corrupt abstract state. Restarting code without recovering that
state is not a micro-reboot; hardware faults are not prevented by verification.
The recovery set follows shared-state and dependency obligations, rather than
the failed function or named component alone. The recovery path must remain
usable outside that set; waiting for a failed call to quiesce is not a recovery
mechanism if the call cannot finish. An effect ledger cleans recorded resources,
but does not make Linux's shared state a crash-only state store.
Recovering a request after another thread consumed its writes requires a defined
dependency/commit protocol. Registration inverses alone do not provide one;
request undo logging would be an additional mechanism with its own measured cost.
State the remaining trusted KOperation contracts. A bounded step's termination
does not bound total CPU time or the lifetime of a lock/RCU section carried across
re-entries. Require a context-correct scheduling/quiescence argument for those
continuations; yielding or releasing a source lock early must not alter Linux's
ordering or protected-state semantics. Compiling the runtime itself does not
automatically establish that argument.
Identify the recoverable failure class. Shadow drivers required transient,
fail-stop faults; deterministic bugs could recur on replay
([OSDI 2004, §3.1](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html)).

**Benefit.** Avoid system-wide disruption when a locally recoverable component
fails. Microreboot's auction-server experiment measured **411–825 ms** to
restart an individual EJB or its dependent group versus **19,083 ms** for the
JVM/JBoss process, averaged over ten trials under 500 concurrent clients
([OSDI 2004, §5.2, Table 3](https://www.usenix.org/legacy/events/osdi04/tech/full_papers/candea/candea_html/index.html)).
This benefit depends on that application's state segregation and initialization;
it does not predict Linux subsystem recovery time.
Theseus recovered **69% of manifested faults** among **800,000 injected
faults**, of which **0.083% manifested**; it also reported recovery failures
([OSDI 2020, §7.2](https://www.usenix.org/system/files/osdi20-boos.pdf)).
These conditional recovery percentages are not eBPFOS protection rates.
The combined shadow-driver/isolation system retained **99% average native
performance, never below 97%, across nine applications** in failure-free tests;
network-send CPU utilization increased **28% → 57%** with isolation
([OSDI 2004, §5.1](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html)).
These costs exclude recovery events; preserved throughput does not establish
negligible CPU overhead or an eBPFOS recovery-cost estimate.
SafeDrive prevented **44 crashing runs out of 140 fault-injected e1000 runs**;
**19 malfunctioning runs remained**. Across its six-driver evaluation, reported
kernel CPU utilization increases were **4–23%**, without noticeable end-to-end
performance degradation ([OSDI 2006, abstract; §5, Tables 3–6](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Its injection occurred before instrumentation, so these results do not establish
protection against arbitrary post-admission machine-code corruption.
Akeso reported **over 97.2% survival of injected faults in logged execution**, averaging
**35.4 faults before failure over five boot/login/Postmark runs**. Injection
excluded unlogged regions; no cross-thread rollback was observed. Its Linux
2.4.22 KVM benchmark runtime ratios versus SVA without recovery were **1.08×
bzip2, 1.26× gcc, and 5.6× Postmark**, not ratios versus native Linux. Recovery
latency was not reported
([ASPLOS 2009, §6, Table 4](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
These are recovery costs and conditional fault results, not eBPFOS predictions.

**Demonstration.** First show unsafe function variants rejected before execution.
Then test allocation failure and an explicit recoverable service error while
another pipe remains active; switch/reinitialize only state whose contract
permits it. Check open descriptors, locks, references, and client errors. Losing
buffered bytes must be reported. Treat broader micro-reboot as future work until
the recovery mechanism exists.
An allocation-failure return demonstrates error handling. A recovery claim also
needs a declared transient fault that leaves permitted state inconsistent, its
detection, and restoration of the stated service invariant. Label the test
injection separately; keep stock admission and fixed write authority. Measure
lost/duplicated bytes, failed client operations, and recovery time while the
unaffected pipe continues serving requests.
Include a second consumer of the affected shared state and report the full
dependent recovery set, including a fault after that consumer has acted on a
permitted write. If state recovery cannot restore the invariant, report that
unsupported failure class rather than count successful code retirement as
recovery. Removing dependents or discarding buffered data must
count as interrupted service/lost state, even if the kernel continues running.
For any admitted closure using resumable loops, also run a long legitimate
operation across many steps while another pipe makes progress and an update is
requested. Report re-entry count, competing-operation latency and time to
quiescence, including carried lock/RCU state. This tests availability separately
from verifier rejection and state recovery; a finite successful run is not a
universal no-hang proof.

## 12. Architecture-portable kernel components

**Prior work and delta.** SVA already proposed a typed virtual ISA for kernel
and application execution with abstract privileged operations
([SOSP 2007](https://llvm.org/pubs/2007-SOSP-SVA.html)).
BPF itself has a standardized ISA and named instruction conformance groups;
implementations need not support every group, and instruction encoding depends
on host endianness
([IETF RFC 9669, 2024, §§2.4, 3.1](https://datatracker.ietf.org/doc/html/rfc9669)).
ISA interoperability is therefore an existing substrate, not a new eBPFOS
capability or a guarantee that a whole kernel object is portable.
libbpf CO-RE already relocates BPF accesses across kernel layouts/configurations
([official documentation, accessed 2026](https://libbpf.readthedocs.io/en/latest/libbpf_overview.html)).
Rump file systems reused unchanged kernel filesystem implementations; its Linux
prototype mounted JFFS2 on NetBSD, while other more complex Linux filesystems
would require additional framework work
([USENIX ATC 2009, §1](https://www.usenix.org/legacy/event/usenix09/tech/full_papers/kantee/kantee_html/)).
Later rump kernels packaged unchanged NetBSD drivers as components above a
documented host interface
([USENIX ;login: 39(5), 2014](https://www.usenix.org/system/files/login/articles/login_1410_03_kantee.pdf)).
LKL compiles Linux into a linkable object behind a syscall API, using an
`arch/lkl` port and host operations
([project documentation, accessed 2026](https://github.com/lkl/linux#introduction)).
Reusing original kernel code across environments is therefore also a precedent;
it differs from CPU-independent bytecode reuse. The candidate advance is
automatically compiled, verified Linux components with compatible replacement
contracts. CO-RE access relocation does not migrate live kernel state.

**Needs.** Host JIT support, identical compatible type representations or
target-specific recompilation, endian/word-size handling, source memory-model
preservation, and target implementations/proofs for KOperations. Architecture
assembly and hardware entry remain target-dependent. Do not promise one
unchanged binary for every Linux architecture.
Match the emitted instruction groups to each target's actual JIT support;
standard ISA membership alone does not establish kernel program/context support.
Bytecode admission and native-code correctness are separate obligations:
Jitterbug's modeled BPF JIT checks found **16 previously unknown bugs in five
deployed JITs** ([OSDI 2020](https://www.usenix.org/system/files/osdi20-nelson.pdf)).
That work supplies a translation-checking precedent, not a proof of eBPFOS or
all current stock JIT behavior.

**Benefit.** Reuse compiler lowerings and hardware-independent component logic;
reduce repeated implementation work. SVA's Linux port required **fewer than 300
changed lines in machine-independent kernel/driver code**, alongside treating
SVA as a new architecture ([SOSP 2007, abstract](https://llvm.org/pubs/2007-SOSP-SVA.html)).
That demonstrates a prior virtual-ISA port, not cross-architecture binary reuse
or an eBPFOS engineering-effort estimate.
The rump-kernel authors estimated **approximately 1,000 lines of C** to implement
their host interface for an unsupported platform
([USENIX ;login: 2014, p.12](https://www.usenix.org/system/files/login/articles/login_1410_03_kantee.pdf)).
That is a framework-specific porting estimate, not a measured reduction in
eBPFOS work or the cost of verified KOperations.

**Demonstration.** Admit and exercise the same pipe-source closure under real
x86-64 and arm64 KVM with the corresponding native oracles. Publish byte-identical
objects only when layout/ABI/operations allow it; otherwise report both target
builds. Distinguish bytecode reused unchanged, bytecode recompiled for the target,
and target-specific KOperations/assembly dependencies. Repeat switching and
atomics/ordering tests on each. A host cross-build
or software-emulated boot is only a diagnostic, not execution evidence.
Report the common component code and target-specific dependencies separately;
running reusable logic atop two host adapters does not establish portability
of hardware entry, privileged operations or the complete kernel.

## Recommended paper story and evidence

Use **two central capabilities**: (1) state-preserving replacement of a complete
Linux subsystem, including a supported type-layout change, and (2) verified
application specialization of that subsystem with measured end-to-end benefit.
Use **complete effect teardown** as the third capability if the first closure
has enough genuine asynchronous/registration effects to make it substantive;
otherwise present it as a required part of safe replacement. Static write
authority is a foundational safety contribution once enforcement is demonstrated.

The two main experiments must show more than a faster or newly configurable
policy: an unchanged-source **complete implementation closure** must be compiled
and admitted, and its live objects/callers must survive publication and retirement.
Layout migration distinguishes the upgrade experiment; justified constants,
removed features or fused code plus measured benefit distinguish specialization.
Use a generic variant and native same-source Linux as separate performance
baselines; a gain over generic eBPFOS alone does not establish a gain over Linux.

Use the following comparisons to decide which claims the first result supports:

| Proposed headline | Required comparison | What the result would establish |
|---|---|---|
| Stateful Linux-version upgrade | Separate native runs of each source revision; admitted eBPF revisions with and without a switch | Preserved live state/operation progress and measured switch cost; the new revision's own speedup is separate |
| Application specialization | Matched generic and specialized admitted closures; constant-only tuning and pooled-profile PGO controls; native same-source workload; code-only and layout-only variants | Net application benefit and which transformation pays, including preparation and guard/invalidation costs |
| Complete effect teardown | Matched registration workload and repeated replacement/removal with live subscriptions; separate native BPF-link lifetime control | Correct retained subscriptions, drained retired registrations, cleanup cost, and coverage beyond a supported attachment |

A generated field reorder alone supports layout migration, not a real
cross-Linux-version upgrade. Code-only specialization supports that narrower
claim; it does not demonstrate optimized live data layouts. If specialization
does not repay preparation within the measured application lifetime, report the
mechanism and cost rather than headline a net speedup. These distinctions matter
because the close live-update and specialization precedents above already
establish the individual mechanisms.
In particular, DynAMOS's pipefs adaptation predates the proposed pipe milestone;
the subsystem choice alone supplies no novelty. Show the automatic compilation,
admission, type/accessor coordination and effect retirement that distinguish it.

The distinguishing claim should be scoped to **automatically compiled Linux
closures that have actually been admitted and run**. A pipe result supports one
complete subsystem; it does not establish a verified whole kernel, arbitrary
cross-version migration, incompatible tenant layouts, or general fault recovery.

At milestone one, use an eBPF driver that constructs objects through the
closure's exports and reproduces BusyBox-relevant operations. Report this as a
closure test. Actual BusyBox syscall execution through the eBPF kernel requires
the minimal-kernel milestone; it must not be demonstrated by silently routing
calls through native Linux. Native Linux runs separately as the semantic oracle.
The [closure census](../../experiments/m2-busybox-set/STATUS.md), at commit
`9fb7ac8b`, reports **40/21,462 configured-image functions confirmed
closure-complete** in caller-checked private fixture contexts, with no complete
subsystem admission.
These private contexts do not establish arbitrary callers, live-object ownership,
concurrent publication or all-eBPF BusyBox execution. The same report records
**zero complete subsystem admissions and zero switching proofs**. Its host-only
bounded event model covers parked arrivals, partial rebinding, abort and reverse
publication while assuming quiescence, typed continuations and stable parking
storage; it adds no admitted functions or KVM switching result.
The report uses saved matching BTF/IR and the recorded ELF denominator after
the persistent `vmlinux` was replaced; it is not a fresh matching-image census.

The [candidate census](../../experiments/m2-busybox-set/MILESTONE.md) recommends
pipes: **3,066 names** including supplementary assembly dependencies, the
smallest measured construction/lifecycle envelope. This includes **145 unavailable
bodies, 423 functions with indirect calls and 1,343 assembly-bearing bodies**;
these obligations overlap. The inventory is not an exact admitted closure.
Scoped leaf admissions do not establish those leaves in pipe caller contexts.
Resolve unavailable bodies, indirect targets, assembly and layout users before
claiming complete admission; fixtures construct objects through admitted exports.
The [indirect-target](../../experiments/m2-busybox-set/CALL-TARGETS.md) and
[assembly](../../experiments/m2-busybox-set/ASSEMBLY-CALLS.md) reports retain the
unresolved obligations. A known target is a dependency fact, not proof of its
context, authority or version binding.

For each executed experiment preserve real KVM output under `results/<run>/`,
compiler/verifier identities, raw rejections, source revisions, and the full
admitted call closure. Measure steady-state cost separately from compilation,
verification, quiescence, migration, and retirement. Check data preservation,
cross-version calls, stale effects, and failed-switch rollback under concurrent
load. These are proposed measurements; this research lane ran no KVM experiment.
