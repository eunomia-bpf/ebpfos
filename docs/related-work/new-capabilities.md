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
Specialization's score concerns live admitted code/data evolution, rather than
offline Kconfig reduction or running an application at kernel privilege.
Code-only application-constant specialization would score N=1: Linux TCP/IP
already supported it dynamically; the N=4 combination requires demonstrated
live layout/accessor evolution and the stated safety/retirement contract
([LCN 2004, §§II–IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
The ranking favors shared-state migration and reversible implementation lifetimes;
tracing, profile-guided optimization, and debloating have strong direct precedents.
KernInst's demonstrated online kernel optimization
([WBT 2001](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)) lowers
re-optimization's novelty score; admission/retirement is the remaining distinction.
Tenant layout divergence and general recovery need mechanisms outside the current
switching contract, which lowers their feasibility.
Akeso's Linux-core request rollback and Membrane's state-preserving Linux
filesystem restart lower recovery's novelty to 3. Static admission and component
retirement supply a different contract, not the first fine-grained recovery of
an existing monolithic kernel
([ASPLOS 2009](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf),
[FAST 2010](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
Recovery's feasibility score concerns restoring service after admitted code
fails; rejecting an unsafe candidate before execution is a separate capability.
vKernel's demonstrated per-container private code/data and instance replacement
also lower tenant versions' novelty to 2
([IEEE Transactions on Computers 73(7), 2024, §III-C](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF adds a direct tenant-dispatch/state-view precedent; the distinguishing
claim must concern Linux implementation closures and their lifetimes
([OSDI 2026, §§4–5](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
Stock TCP BPF field policies lower least-write novelty to 4: the proposed delta
is general source-function authority, not the existence of static field checks
([Linux v6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/bpf_tcp_ca.c)).
SALADS's live Linux field-layout randomization lowers diversification's novelty
to 1; the distinguishing contract is static admission and coordinated type epochs
([ESORICS 2015, §§3–4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).

| Rank | Capability | N | F | Product | Main constraint |
|---|---|---:|---:|---:|---|
| 1 | Stateful subsystem upgrade, including layout changes | 5 | 3 | 15 | Semantic migration and complete accessor closure |
| 2 | Application specialization, including data layouts | 4 | 3 | 12 | Valid constants; shared-layout migration |
| 3 | Temporary kernel capabilities with complete teardown (added) | 3 | 4 | 12 | Complete effect discovery and cancellation |
| 4 | Static least write privilege for each function | 4 | 2 | 8 | Stock field-policy precedent; general representation unresolved |
| 5 | Per-application loading/debloating | 2 | 3 | 6 | Sound reachability; enforcement of tenant access |
| 6 | Live regrouping of components without changing authority (added) | 3 | 2 | 6 | Recompilation/inlining expands replacement closure |
| 7 | Instrumented implementation variants on demand | 1 | 5 | 5 | Split Kernel/PartiSan precedents; context and diagnostic history |
| 8 | Profile-guided re-optimization while running | 1 | 4 | 4 | KernInst precedent; strong native PGO/BOLT baseline and break-even |
| 9 | Compatible subsystem versions per tenant | 2 | 2 | 4 | vKernel/vBPF precedents; object attribution and shared types |
| 10 | Architecture-portable kernel components | 2 | 2 | 4 | Layout, memory model, hardware and KOperations |
| 11 | Function-granular containment and component micro-reboot | 3 | 1 | 3 | Akeso/Membrane precedents; recovery extends beyond admission/retirement |
| 12 | Live kernel data-layout diversification (added) | 1 | 2 | 2 | SALADS precedent; generic relayout, fixed ABIs and a residual threat model |

## 1. Stateful subsystem upgrade across Linux versions

**Prior work and delta.** Ksplice automatically handled **56 of 64** significant
x86-32 Linux security patches from May 2005–May 2008; its common automatic case
excludes semantic changes to persistent state
([EuroSys 2009, abstract and §6](https://ksplice.oracle.com/doc/ksplice.pdf)).
Code-and-data update already exists in K42
([USENIX ATC 2005](https://www.usenix.org/legacy/event/usenix05/tech/general/full_papers/baumann/baumann_html/)),
automatic type-changing transfer in PROTEOS
([ASPLOS 2013, §5](https://download.vusec.net/papers/asplos-2013.pdf)), and
Linux code/data replacement with programmer-supplied transfer in LUCOS
([VEE 2006, §§3–4](https://agassiz.cs.umn.edu/Paper/chen.haibo.vee06.pdf)).
K42 later supported limited interface changes through adaptors and lazy
conversion on first object invocation, using factories to track instances.
Transfer/adaptor preparation remained manual; some low-level code was not
updateable, and the prototype loader did not yet free old module memory
([USENIX ATC 2007, §§4, 6–7](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)).
Lazy kernel-state conversion and interface evolution are therefore precedents.
DynAMOS specifically adapted live Linux pipefs, preserving buffered data while
changing capacity through a manual handler; its prototype lacked SMP support
([EuroSys 2007, §§4, 5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Bento replaced safe Rust filesystems inside Linux, draining calls and transferring
filesystem-defined state ([FAST 2021, §3.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
Neither pipe adaptation nor safe Linux subsystem replacement is new by itself.
Snap preserved authenticated connections and message streams while replacing
user-space networking engines one at a time. Background descriptor/mapping
transfer precedes a blackout for state serialization and NIC-filter handoff;
its custom application interface runs alongside Linux
([SOSP 2019, §§2, 4](https://storage.googleapis.com/gweb-research2023-media/pubtools/pdf/36f0f9b41e969a00d75da7693571e988996c9f4c.pdf)).
Stateful service continuity through an upgrade is thus also a production
precedent; eBPFOS's distinction must include admission and Linux implementation
coverage.
Current Linux LUO/KHO preserves selected resources across a full-kernel kexec
using explicit preservation/retrieval handlers and a versioned serialization ABI;
freeze failure invokes unfreeze callbacks
([kernel documentation, accessed 2026](https://docs.kernel.org/core-api/liveupdate.html)).
Memfd preservation retains specified properties and resets others
([kernel documentation, accessed 2026](https://docs.kernel.org/mm/memfd_preservation.html));
the live-update uAPI still gives no general compatibility guarantee across kernel
versions ([kernel documentation, accessed 2026](https://docs.kernel.org/userspace-api/liveupdate.html)).
A documented cross-kernel resource-handover mechanism is thus also a
contemporary precedent. eBPFOS's proposed upgrade replaces a closure inside the
continuing kernel and coordinates its live type users.

Static updateability and generated type transformers also have precedents:
Proteus proved representation consistency for function/type updates in a C-like
calculus ([POPL 2005, §§3–4](https://www.cl.cam.ac.uk/~pes20/update-popl-2005.pdf));
Ginseng generated C transformers
([PLDI 2006, §§3–5](https://www.cl.cam.ac.uk/~pes20/group_papers/ginseng.pdf)).
Kitsune required heap-traversal annotations and identified custom allocators and
interior pointers as migration limitations
([OOPSLA 2012, §3.2](https://www.cs.umd.edu/~mwh/papers/kitsune.pdf)).
UpStare reconstructed stacks and wrapped blocking I/O to reach update points
([USENIX ATC 2009, §§3, 4.3](https://www.usenix.org/legacy/event/usenix09/tech/full_papers/makris/makris.pdf)).
Generated field copies therefore do not solve object discovery or continuation
migration. Linux livepatch shadow variables add separately allocated state to
live objects without changing parent layouts; physical relayout must be
compared with this alternative
([kernel documentation, accessed 2026](https://docs.kernel.org/livepatch/shadow-vars.html)).

Time-traveling State Transfer (TTST) already automated structural transfer and
validated it through forward/backward transfer between isolated processes.
It explicitly cannot detect general semantic errors consistently preserved in
both directions; added state also falls outside its round-trip comparison
([LISA 2013, §§3–5](https://www.usenix.org/system/files/conference/lisa13/lisa13-giuffrida.pdf)).
Its tested servers were annotated for update points; Apache/nginx custom
allocators were redirected to malloc/free
([LISA 2013, §6](https://www.usenix.org/system/files/conference/lisa13/lisa13-giuffrida.pdf)).
Round-trip validation and later reverse updates are precedents. The proposed
eBPFOS delta is **automatic admission of unchanged Linux implementation closures,
coordinated replacement of every layout accessor, and effect-aware retirement**.
Semantic preservation across versions remains an additional obligation.

**Needs.** Discover every accessor, including readers, inlined accesses,
callbacks and address-derived aliases; drain old execution, migrate all live
objects/roots, then publish the complete graph and rebind ledger entries.
Interfaces must remain compatible or enlarge the update closure. BTF layout
matching is not a semantic migration specification. Restart contracts must
preserve completed I/O, partial progress, signals and timeout budgets; sleeping
calls can span epochs only through migrated restart continuations.

The [migration compiler](../../tools/componentizer/migrate/README.md) currently
supports same-name/type/width byte-aligned copies, zeroed additions and retained
field reorders, declared defaults for added full-width integers, and explicit
one-to-one renames of equal-type/width fields. Declared widening supports
full-width 8/16/32/64-bit BTF integers with unchanged signedness. BTF does not
infer retained-field identity; the update contract must justify it. Arbitrary removal, undeclared
type/width changes, bitfield changes, spelling reuse and rename cycles remain
unsupported. Reverse projection refuses any current widened value outside the
old range before writing any target field; forward widening therefore does not
guarantee a later downgrade. Stable source state must hold throughout validation
and copying, independently of static pointer/extent admission.
Zero may be invalid for a new lock or wait queue; copied pointer bytes do not
repair relocated objects. Published [migration pilots](../idioms/component-switching.md)
report stock admission and separate four-vCPU native/eBPF checks for an addition,
reverse projection, reorder, declared integer defaults and a declared rename,
**768 cases per caller with zero differences**.
They establish private-allocation prerequisites, not live roots, aliases,
accessor publication or concurrent switching. The partial
[reader/address census](../../experiments/m2-busybox-set/PARTITION.md) cannot
certify a complete update set. Unsupported transformations must fail before
publication. Replacing the compiled runtime/verifier/JIT additionally requires
a handover that does not execute through the dependency being replaced.

Start with eager migration. Optional first-access migration needs synchronized
representation selection at every accessor, identity/alias preservation and
failure handling; a version tag alone cannot justify new-layout loads.
K42 supplies a kernel precedent, but its object-translation indirection does not
establish these properties for Linux's raw pointers and directly bound calls
([USENIX ATC 2007, §§2.2, 4.2](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)).
Logical publication before physical conversion has a database precedent:
BullFrog coordinates one schema switch with on-demand row migration
([SIGMOD 2021, §§2–3](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
Its transactional record protocol does not establish safe raw kernel aliases,
interrupt-visible state or code retirement.
Switching back after execution is a new migration of **current** state, not
restoration of a stale pre-update snapshot.

**Benefit.** Preserve descriptors, buffered data and application progress during
maintenance. Bento measured **about 15 ms** of filesystem unavailability when
adding provenance tracking ([FAST 2021, §5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
K42's file-sync update converted **170 objects** lazily: module loading took
**241 ms**, factory creation/conversion **7 ms**, and marking objects **487 µs**; throughput
dipped during the next second. These are separate phase costs, not a 487 µs
complete update. Tests used modified ReAIM in a RAM disk on two 2 GHz G5 CPUs
([USENIX ATC 2007, §5.2](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)).
KUP preserved **32 GB** of memcached data across Linux **3.17-rc7 → 4.1** with
**3 s** total downtime, using whole-kernel checkpoint/restart
([USENIX ATC 2016](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)).
TTST's synthetic type-change tests on four user-space servers measured
**112–1,263 ms** median signal-to-resumption time at 100% transformation coverage;
its nginx peak aggregate virtual memory was **7.340×** baseline, including
transient processes ([LISA 2013, §6, Fig. 5 and Table 3](https://www.usenix.org/system/files/conference/lisa13/lisa13-giuffrida.pdf)).
These establish availability and migration-cost precedents, not eBPFOS predictions.
Snap's January 2019 production-cell upgrade had **250 ms median blackout**, above
its **200 ms target**, with a heavy tail correlated with checkpointed state
([SOSP 2019, §5.5, Fig. 9](https://storage.googleapis.com/gweb-research2023-media/pubtools/pdf/36f0f9b41e969a00d75da7693571e988996c9f4c.pdf)).
This is measured networking unavailability, not a worst-case bound or
Linux-subsystem migration latency.

**Demonstration.** Prefer unchanged source revisions spanning `0ddad21d3e99`:
the pipe change splits `wait` into `rd_wait, wr_wait` ahead of the indexes and
changes splice/coredump accessors. Its author reported **14.62 s → 1.70 s** and
**11.25 million → 1.21 million context switches** in a native 64-process
token-passing test ([Linux commit, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
That is the new implementation's benefit, separate from live-update cost.
Inspect both BTFs for actual offset/size changes. Reconstruct wait registrations
through generic compiler/runtime rules rather than copying lock/list bytes or
hand-writing a pipe converter. Admit every enabled accessor and compare each
revision with its separately executed native oracle.

Switch while a capacity-exceeding tagged write sleeps after publishing a prefix;
verify byte order, returned progress, aliases, poll users and concurrent close.
Also retire old code while an empty-pipe reader sleeps, then deliver input and
check its wakeup. Inject migration failure after partial progress: abort must
preserve the published prefix. Omit a known read-only layout user as a separate
control: refuse publication. Exercise reverse migration after new work completes.
Check abstract pipe contents and waiter behavior, not just field-copy or
forward/backward equality; TTST explicitly documents the latter's semantic limit
([LISA 2013, §4](https://www.usenix.org/system/files/conference/lisa13/lisa13-giuffrida.pdf)).
For a supported integer-widening update, make current state exceed the old range;
reverse update must refuse without truncating values or partially changing state.
Include a fixture that changes a field's meaning while retaining its BTF: a
successful byte-copy round trip must not be reported as semantic preservation.
Vary live pipe count, buffered bytes and sleeping callers. Separate total upgrade
time from service unavailability; report median, tail and maximum observed pause
alongside migrated state volume. A small median does not establish bounded
availability at larger live-state sizes.
If lazy conversion is implemented later, keep most pipes cold through two
successive updates, then access and close them. Check aliases and conversion
from every retained representation to the current logical type. Measure
first-access latency, unconverted objects, retained code/data and time to final
reclamation; initial publication is not complete migration or retirement.

Choose revisions with relevant fixes: `472e5b056f00` repaired a splice wakeup race
introduced by the split ([upstream stable submission, 2020](https://lore-kernel.gnuweeb.org/lkml/20201005142118.388341339%40linuxfoundation.org/)).
The newer `3d252160b818` head/tail union and atomic pair-load change is a narrower
representation/ordering control that may leave x86-64 offsets unchanged
([Linux commit, 2025](https://github.com/torvalds/linux/commit/3d252160b818045f3a152b13756f6f37ca34639d)).
Neither candidate is automatically covered by the current generator. Report
unsupported migration honestly. An added-field/reorder fixture is a prerequisite,
not a cross-version Linux result. For an addition expressible as shadow state,
compare physical migration with a separate native shadow-variable implementation
under the same state contract. Measure lookup cost, retained/peak memory and
pause distributions; assume neither representation is faster.

## 2. Specialize kernel paths and data for one application

**Prior work and delta.** Synthesis generated routines by factoring invariants,
collapsing layers and using executable data structures
([Computing Systems 1988](https://www.seltzer.com/margo/teaching/CS508.19/papers/pu88.pdf)).
Synthetix specialized HP-UX `read` per process/file and invalidated variants on
sharing through `dup`, `fork` or `sendmsg`
([SOSP 1995, §§3–5](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)).
Tempo specialized Linux signal delivery and supported code replacement
([TOCS 2001, §§3–4](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Bhatia et al. dynamically generated and loaded specialized Linux 2.4.20 TCP/IP
code using Tempo declarations and application requests. Tokens selected variants
for the same socket; guards used semaphores, rejected some option changes, or
re-specialized code. Guard sites were enumerated with LXR, without a completeness
guarantee ([LCN 2004, §§II-B–III](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
Live application-specific Linux paths are therefore a direct precedent.
PLTO automatically optimized Linux binaries using syscall-value/path profiles,
including guarded indirect-call inlining, then deployed through reboot
([WBIA 2006, §§2, 4–5](https://www.cs.arizona.edu/~debray/Publications/wbia-osspec.pdf)).
Cocoon compiled hardware-tailored kernels during boot and handed off through
kexec ([PLOS 2019, §§3–4](https://www4.cs.fau.de/Publications/2019/heinloth_19_plos.pdf)).
Specialization, invalidation and on-demand kernel compilation are precedents.

Lupine applies Kconfig tailoring and Kernel Mode Linux patches to Linux
([EuroSys 2020, §§2–3](https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf)).
UKL statically links one application with modified Linux/glibc at supervisor
privilege while retaining ordinary co-running user processes; developer-written
shortcuts bypass generic paths
([EuroSys 2023, §§3, 5.5; author manuscript](https://arxiv.org/pdf/2206.00789v2)).
Specialized Linux with other applications on the host is therefore also possible.
Unikraft builds application images from selected libraries
([EuroSys 2021](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf)).
Those build/deployment models differ from admitted variants published into a
continuing shared kernel with live state and fixed function authority.
Wayfinder automatically searches compile-, boot- and runtime configuration
parameters using application benchmarks; it targets configurations, rather than
generating verified implementation/layout replacements
([EuroSys 2026, §§2–3](https://arxiv.org/pdf/2603.23425)).

Cassyopia proposed profile-guided compiler restructuring to cluster system calls,
including looped multi-calls. Its Linux module invoked existing syscall handlers
and returned to the application on errors; compiler-tool integration remained
future work. The experiments demonstrate aggregation, not automatic replacement
of verified kernel implementation closures
([HotOS 2003, §§2, 4](https://www.usenix.org/events/hotos03/tech/full_papers/rajagopalan/rajagopalan.pdf)).
Click automatically replaced packet-transfer virtual calls with direct calls
and substituted programmer-supplied combination elements for matching graph
fragments, reducing an IP forwarding path from **ten elements to three**
([ASPLOS 2002, §§6.1–6.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
Direct-call specialization and component-path fusion are therefore precedents;
the latter relied on supplied patterns and combined implementations.
AnyCall aggregates application control logic in eBPF using native syscall helpers
([PLOS 2021, §§3–4](https://arxiv.org/pdf/2201.13160)); XRP avoids repeated storage
traversal through application continuations in the NVMe interrupt handler
([OSDI 2022, §§3–4](https://www.cs.columbia.edu/~junfeng/papers/xrp-osdi22.pdf)).
Verified aggregation/offload is a precedent, distinct from admitting the Linux
implementation behind it. Automatic kernel offload was also proposed, with
compiler validation left as future work
([HotOS 2023, §§2–4](https://sigops.org/s/conferences/hotos/2023/papers/shahinfar.pdf)).
Morpheus automatically specializes eBPF network IR using map/traffic information,
admits replacements through Linux's verifier and invalidates guards before map
writes ([ASPLOS 2022, §§4–6](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
K2 checks optimized BPF equivalence with an SMT model for loop-free programs and
filters candidates through Linux's verifier
([SIGCOMM 2021, §§4–6, 10](https://conferences.sigcomm.org/sigcomm/2021/files/papers/3452296.3472929.pdf)).
Xkernel exposes Linux constants as live tuning points with transition analysis
and synthesized state updates
([OSDI 2026, §§3–5](https://tianyin.github.io/pub/xkernel.pdf)).
Thus online verified specialization and live constant tuning are already possible.

Data reorganization also has precedents: IBM J9's layout auditing chose between
object-placement orders online, used copying garbage collection to apply them,
and decayed past measurements to adapt to workload phases. It changed object
placement, not C field layouts; collection was parallel internally but stopped
application execution
([ECOOP 2008, §§2, 5–7](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)).
Heap structure splitting with page-protection checks was evaluated on single-threaded
programs ([TACO 8(4), 2012](https://experts.umn.edu/en/publications/on-the-fly-structure-splitting-for-heap-objects/)).
L4Ka::Pistachio used build-time profile-guided kernel field reordering
([MIKES 2007, §§III–V](https://publikationen.bibliothek.kit.edu/1000027241/2058972)).
The proposed delta is **automatic unchanged-Linux implementation specialization
with static admission, coordinated live data-layout/accessor migration and
complete variant retirement**. Partial evaluation, fusion and relayout alone
supply no novelty.

**Needs.** Generic LLVM transformations, justified constants, complete resulting
call closures, object-associated binding and synchronized invalidation.
Profiling does not make sizes, reader counts or flags immutable. A changed shared
type switches for all users; tenant-private layouts require distinct types or a
design extension. Placement, field reorder and structure splitting need different
alias/migration rules. Existing private field-copy pilots do not generate optimized
accessors. Feature removal and fusion must preserve locking, errors, partial I/O
and observable ordering; completed effects cannot be replayed on invalidation.

Use guards to select fully admitted generic/specialized paths for request values;
this is specialization control, not runtime checking to obtain admission.
Shared-state assumptions also require invalidation before any concurrent mutator
changes them. Linux permits `F_SETPIPE_SZ` capacity changes
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man2/F_GETPIPE_SZ.2const.html))
and packet-mode changes through `fcntl` since Linux 4.5
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man2/pipe.2.html)).
Alive2 can diagnose supported intra-function LLVM transformations, but bounded
loop reasoning and lack of interprocedural support exclude a proof of fusion,
concurrency or migration ([PLDI 2021](https://web.ist.utl.pt/nuno.lopes/pubs/alive2-pldi21.pdf);
[tool documentation, accessed 2026](https://github.com/AliveToolkit/alive2)).

**Benefit.** Reduce executed instructions, calls or object memory while retaining
application behavior. Selected measured precedents show both opportunity and
limits; none predicts BusyBox/eBPFOS benefit.

| Prior measurement | Scope and implication |
|---|---|
| Synthetix: **7,039 → 5,220 cycles (26%)** for an 8 KiB read | Hot-cache HP-UX microbenchmark on a dual 96 MHz PA7100; relaxed-semantics variant excluded ([SOSP 1995, §4.1](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf)). |
| Tempo: **2×** application improvement | Signal-heavy application, distinct from packet-filter microbenchmarks ([TOCS 2001, §§4–5](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)). |
| Bhatia et al.: **about 13%** higher UDP throughput for packets labeled “1Kb” on a 700 MHz Pentium III; specialized code **up to 20× smaller** | Non-preemptible Linux 2.4.20; modified Netperf and remote specialization. UDP preparation took **285 ms warm-cache / 685 ms cold-cache** in the reported setup; smaller code is not a whole-kernel memory reduction ([LCN 2004, §IV, Figs. 4–6](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)). |
| PLTO: **6–8% faster `lseek`**, but **4% fewer `read` instructions** gave no noticeable timing gain | Linux binary specialization; copying dominated `read` ([WBIA 2006, §5](https://www.cs.arizona.edu/~debray/Publications/wbia-osspec.pdf)). |
| Lupine: NGINX connection throughput **1.33×** microVM for the application build, **1.29×** for the common build | One-vCPU tests; 19 added Kconfig options supported 20 tested applications. Authors attribute much of the gain over microVM to disabled security enhancements ([EuroSys 2020, §§4.1, 4.6, Table 4](https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf)). |
| UKL: **26%** higher Redis throughput, **22%** lower 99th-percentile latency | Bare-metal memtier test on Linux 5.14; optimized return/bypass mode plus a TCP shortcut requiring 10 Redis lines changed. Base UKL improved throughput **1.6%** ([EuroSys 2023, §5.5, Table 6](https://arxiv.org/pdf/2206.00789v2)). |
| Wayfinder: Nginx **1.24×**, Redis **1.14×**, SQLite **1.00×**, NPB **1.02×** | Linux 4.19 runtime-parameter search, 250 iterations over **3.5–5.2 hours**, relative to Lupine's common configuration. A separate three-hour compile-time search reduced QEMU-emulated RISC-V Linux memory **210 → 192 MB (8.5%, smoothed)**; these are configuration results ([EuroSys 2026, §§4.1, 4.4, Table 2](https://arxiv.org/pdf/2603.23425)). |
| Cassyopia: **2.6–4%** fewer copy cycles with multi-calls, **5.2–7.8%** with looped multi-calls | Linux 2.4.4-2 on a 266 MHz Pentium II; 4 KiB blocks, three file sizes (80K–2.28M), ten-run averages. This measures reduced crossings, not internal kernel-path fusion ([HotOS 2003, §2, Table 2](https://www.usenix.org/events/hotos03/tech/full_papers/rajagopalan/rajagopalan.pdf)). |
| AnyCall: **24%** faster shebang search; XRP: **up to 1.25×** WiredTiger throughput | Aggregation/storage offload, respectively; XRP's YCSB D/E showed little benefit ([PLOS 2021, §5](https://arxiv.org/pdf/2201.13160); [OSDI 2022, §6.4](https://www.cs.columbia.edu/~junfeng/papers/xrp-osdi22.pdf)). |
| Xkernel: **1.2×** RocksDB throughput | Changed native block-request batching from 32 to 1 on a 32 GB multiread-random workload; tuning benefit rather than partial evaluation ([OSDI 2026, §§2.1, 6.3](https://tianyin.github.io/pub/xkernel.pdf)). |
| J9 layout auditing: **0.0–0.5%** per-platform average slowdown versus the best tested execution mode; **4.3%** maximum reported slowdown | Twenty Java benchmarks, four platforms, heaps 4× each minimum, nine runs; statistically indistinguishable differences reported as zero. A separate `db/mtrt/db` experiment settled in **15–125 s**. These are placement/selection results, not field-migration costs ([ECOOP 2008, §§6–7.3, Table 3](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)). |
| Pistachio: **21–25 fewer IPC cycles**; touched TCB footprint **three → two cache lines** | 450 MHz Pentium III/32-byte lines; data caches deliberately flushed at entry, not a general application-speedup result ([MIKES 2007, §V](https://publikationen.bibliothek.kit.edu/1000027241/2058972)). |

**Demonstration.** Begin with a guarded 4 KiB request-size specialization in the
complete pipe closure. Mix request sizes and race capacity/packet-mode changes
through admitted exports; record guard cost and native-oracle outcomes.
Exercise 4,095/4,096/4,097-byte writes with competing writers and nearly full
pipes: Linux's 4,096-byte `PIPE_BUF` atomicity boundary still applies
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man7/pipe.7.html)).
At milestone one use the eBPF closure driver; descriptor sharing through
`dup`, `fork` and `SCM_RIGHTS`, and actual BusyBox pipelines, require the
corresponding minimal-kernel closures. Invalidating operations from another task
must drain/de-specialize affected execution before assumptions change.
Include a valid option change after specialization: rejecting it would change
the Linux contract. The LCN prototype rejected some changes; eBPFOS must retain
generic operation or safely invalidate before applying them
([LCN 2004, §II-B](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).

Measure feature removal, fusion and data relayout separately. For fusion hold
the application's syscall interface and completed work fixed; count internal
calls separately from user/kernel transitions. Application batching or custom
shortcuts require their own native comparison with the same interface changes.
Compare fused and unfused closures after the same ordinary LTO/inlining, retaining
source-function authority and whole-call version rules. Report whether gains
come from eliminated dispatch, repeated checks or data accesses; fewer internal
calls alone do not establish net benefit.
For relayout compare fixed generic, fixed optimized and live-switched execution,
updating every accessor; report object bytes, touched cache lines, pause/peak
memory and workload time. Run producer/consumer tests on one and separate vCPUs
to expose locality/coherence tradeoffs. A smaller object is not a speedup result.
Alternate small-message/bulk phases only if admitted code/layout variants favor
different phases. Compare online selection with fixed variants and a schedule
given phase boundaries. Report settling, wrong selections and total workload time,
including exploration and compilation/migration. Adaptive selection is prior work;
live Linux type/accessor evolution remains the proposed delta
([ECOOP 2008, §7.3](https://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf)).

Use both generic eBPFOS and separately run same-source native Linux baselines.
Also include one minimal Kconfig union for the whole BusyBox applet set, rather
than only a generic distribution kernel: Lupine's common-build result makes that
a meaningful specialization control. Match hardware options, mitigations and
application privilege; gains from dropping protection or crossing privilege
levels do not establish compiler specialization benefit. Include constant-only
and pooled-profile PGO controls with identical values and workload.
Compare against a configuration-tuned native baseline using the same workload
and search budget, fixing security options; Wayfinder shows that a common
minimal kernel can still leave substantial tuning gains
([EuroSys 2026, §§3.5, 4.1](https://arxiv.org/pdf/2603.23425)).
Report throughput, cycles/byte and total compile/admit/load/switch cost over the
application's lifetime. If preparation takes T seconds and each completed
operation saves d seconds relative to the matched baseline, T/d is the break-even count
when d > 0; report observed lifetime totals as well as this estimate.
Retain admission and semantic validation as separate
outcomes: a permitted but wrong return value can pass safety checks.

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
extension panic through its Rust kernel crate
([USENIX ATC 2025, §5.5](https://www.usenix.org/system/files/atc25-jia.pdf)).
Linux livepatch already provides state compatibility/restoration APIs, with
callbacks responsible for cleanup ([kernel documentation, accessed 2026](https://docs.kernel.org/livepatch/system-state.html)).
Linux devres already associates resources with a device and release function;
managed interfaces clean up on detach, and resource groups support rollback of
failed acquisitions. Concurrent resource use still requires caller synchronization
([kernel documentation, 2007 draft; accessed 2026, §§2–4](https://docs.kernel.org/driver-api/driver-model/devres.html)).
Linux BPF links give supported attachments reference-counted ownership and
link-specific cleanup; `BPF_LINK_UPDATE` delegates to supported link operations
([Linux v6.12 source, 2024, `bpf_link_free` and `link_update`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c)).
`struct_ops` link replacement requires matching operations types and a
subsystem-provided update method; map destruction waits for RCU and RCU-tasks
grace periods before freeing executable trampolines
([Linux v6.12 source, 2024, `bpf_struct_ops_map_link_update`/`bpf_struct_ops_map_free`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/bpf_struct_ops.c)).
Pins retain references independently of a loader's file descriptors
([Linux v6.12 source, 2024, `bpf_any_get`/`bpf_mklink`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/inode.c)).
Linux already supplies asynchronous drain primitives. `cancel_work_sync()`
requires absence of racing enqueues for its post-return guarantee;
`disable_work_sync()` also prevents queueing while disabled
([kernel documentation, accessed 2026](https://docs.kernel.org/core-api/workqueue.html)).
`timer_shutdown_sync()` drains a callback and prevents rearming, addressing a
timer/workqueue cycle that ordinary synchronous timer deletion cannot close
([kernel documentation, accessed 2026](https://docs.kernel.org/driver-api/basics.html)).
Cordis formalizes revertible effects and reactive dependencies. Its runtime
automatically tracks context-mediated effects, but inverse correctness and
coeffect commutativity are author obligations, unchecked by that runtime;
external emissions lie outside its recovery boundary
([arXiv preprint, 2026, §§5.1.1, 6.1; no conference venue asserted](https://arxiv.org/pdf/2608.25512)).
The candidate advance is **automatic discovery and version-lifetime handling
of persistent Linux effects**, integrated with admitted function/type replacement.
Discovery from unchanged source, complete reference coverage and safe handoff
under concurrent execution are the additional obligations. Undo logging,
managed resources and grace-period retirement already have precedents.

**Needs.** Sound discovery of registrations, object references, and asynchronous
effects; ownership by code version; cancellation/drain before retirement;
dependency-aware removal and coordinated rebinding. Separate the resource's
logical owner from the code version implementing its operations. Effects without
a valid inverse need a specified handoff or must block removal. Reversal must
preserve other versions' effects and state owned by surviving application objects;
calling paired APIs in reverse order does not establish that property.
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
includes `pipe_fasync`. Linux's `O_ASYNC` pipe notifications deliver signals when
input becomes available ([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man7/pipe.7.html)).
In Linux v6.12, `pipe_fasync` uses `fasync_helper` to update reader/writer lists;
`fasync_insert_entry` records a file and descriptor, while `kill_fasync` sends
signals through the file owner
([Linux source, 2024, `pipe_fasync`](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c),
[`fasync_insert_entry`/`kill_fasync`](https://github.com/torvalds/linux/blob/v6.12/fs/fcntl.c)).
This tests persistent application state, rather than establishing a separate
version-owned callback registration. Preserve subscriptions across replacement;
remove them on source-defined disable/close, without double cleanup. After
complete closure admission, race these operations, pending notifications,
blocked waits and application exit against switching and failed preparation,
migration or publication. Check source notification semantics, surviving file
state and eventual allocation/reference counts in the separate native oracle.
Pipes may therefore supply useful lifetime coverage without justifying teardown
as an independent paper headline.
Test timer/work cycles only where the admitted closure contains them, racing
rearming against retirement and abort. Require no retired callback after release
and preserved pending work after
handoff. Compare source cleanup with generated version cleanup under the same
race; the result must demonstrate automatic lifetime handling, not invention of
Linux's existing drain primitive.
Use separate native BPF-link attach/update/final-release runs as lifetime controls,
including a supported `struct_ops` update. Account for retained pins/references;
loader exit alone does not establish teardown. Only actual version-owned effects
inside an admitted closure support the stronger complete-teardown claim.

## 4. Static least write privilege per function

**Prior work and delta.** Proof-carrying packet filters restricted writes to
scratch memory before execution
([OSDI 1996, §3](https://www.usenix.org/legacy/publications/library/proceedings/osdi96/full_papers/necula/html/node11.html)).
SPIN enforced opaque interfaces and unforgeable typed pointers for Modula-3
extensions ([SOSP 1995, §3.1](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
Static access control within one address space is therefore a precedent.

Stock Linux also already enforces selected field-write policies at admission.
Linux 6.12's `bpf_tcp_ca_btf_struct_access` permits TCP congestion-control writes
to a fixed set of offsets/ranges, including `snd_cwnd`, and rejects other fields
or writes crossing an allowed member's end
([Linux v6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/bpf_tcp_ca.c)).
`check_ptr_to_btf_access` invokes this interface policy during verification;
it is not a runtime check on each store
([Linux v6.12 verifier source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/verifier.c)).
Static field restriction on live kernel objects is thus already possible for
supported BPF interfaces. That policy is hand-defined for an interface, rather
than inferred separately from every original Linux function's stores.

WIT inferred writable object sets per instruction in unchanged C/C++, checked
unsafe writes dynamically and elided statically safe checks; its implemented
points-to analysis did not distinguish fields within one object
([IEEE S&P 2008, §§3, 6](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
DFI inferred reaching definitions for uses and tracked last writers at runtime
([OSDI 2006, §§1–2](https://www.usenix.org/event/osdi06/tech/full_papers/castro/castro.pdf)).
Automatic source-derived access/flow restrictions are precedents. DFI's
last-writer relation is a different property from a field-write set; the latter
alone does not establish data-flow integrity.
XFI combined static binary verification with inline guards and byte permissions
([OSDI 2006, §§2–3](https://www.usenix.org/legacy/event/osdi06/tech/full_papers/erlingsson/erlingsson.pdf)).
BGI allowed unchanged Windows drivers direct writes to selected object fields
and delegated other writes through kernel operations, with dynamic checks
([SOSP 2009, §§3–5](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/BGI-SOSP.pdf)).
LXFI enforced write/call capabilities and object-associated principals inside
shared Linux modules using annotations and runtime checks
([SOSP 2011, §§2–5](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
Its `pci_enable_device` example requires the driver's owned object, rather than
any same-type or fabricated descriptor. Packet handoff revokes transferred
permissions from all principals, including ones holding delegated copies
([SOSP 2011, §§2.2, 3.3](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
Fine-grained in-object permissions and delegated writes are therefore not new.

O2C deploys eBPF runtime checks into running native Linux compartments, with
new native helpers and decision-tree classification of objects allocated before
tracking began. It tracks later allocations; learned type predictions are not
static proofs of object identity or authority
([arXiv preprint, 2024, §§4–7; no peer-reviewed venue asserted](https://arxiv.org/pdf/2401.05641)).
Live deployment of eBPF-based kernel protection therefore also has a precedent.

KSplit derives shared-field synchronization interfaces from Linux source; it
analyzed **354 drivers and validated isolation for 10**. Ixgbe required manual
changes to **53 of 2,476 generated IDL lines and 19 driver-source lines**.
Ambiguous pointers still require developer intervention
([OSDI 2022, §§7.1–7.2, Table 1](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf)).
Automatic sharing/interface discovery therefore also predates eBPFOS;
these isolation interfaces are not stock admission of each function's stores.
µSCOPE modeled privilege/performance tradeoffs from Linux instruction/object
profiles, rather than implementing static enforcement
([RAID 2021, §§5–8, 11](https://www.seas.upenn.edu/~andre/pdf/uscope_raid2021.pdf)).
Native kernel protection also includes modeled word-level MMP in Mondrix
([SOSP 2005](https://www.cs.utexas.edu/~witchel/pubs/witchel05sosp-mondrix.pdf)),
nested-kernel privileged-write mediation in PerspicuOS
([ASPLOS 2015](https://nathandautenhahn.com/downloads/publications/asplos200-dautenhahn.pdf)),
ARM pointer authentication/tagging in HAKC
([NDSS 2022](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf)),
and automated module isolation with PKS/ownership transfer in BULKHEAD
([NDSS 2025](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
HAKC uses developer-defined partitions and compiler-inserted runtime checks;
transfers re-sign/recolor argument pointers, while programmers must invalidate
lingering aliases. It does not solve general aliasing
([NDSS 2022, §§IV–V](https://web.mit.edu/ha22286/www/papers/NDSS22_2.pdf)).
The proposed delta is **fixed source-derived authority for each automatically
compiled Linux function, enforced statically independently of grouping**, rather
than new field protection or least privilege generally.

**Needs.** Sound alias/effect analysis and a stock-verifier-compatible writable
representation enforcing field, object, bounds, lifetime and call contracts.
The [write analysis](../idioms/kernel-writes.md) records exact original stores;
these reports grant no verifier authority. Existing pilots use checked private
storage, not general shared-object field permissions. A supported representation
remains unresolved. Adding function-specific checker policies or hand-written
field whitelists would not satisfy the automatic, policy-free design.

Source-derived means the source's possible stores, not semantically minimal
privilege. Unsupported aliases must fail rather than expand to whole-object
permission silently. Field restrictions do not identify which tenant's object
may be supplied, establish ownership or acquire a lock. Approved callees may
write fields their caller cannot directly modify: constrain target, arguments
and object authority separately. A local set does not bound all delegated effects
or prove valid sequencing of otherwise permitted operations.
Inlining combines constituents under the design's safety unit; unioning sets
alone cannot preserve each original body's separate permissions. Preserve store
origin if claiming those finer contracts. Replacement and regrouping must retain
fixed authority; a candidate must not authorize itself by reporting new writes.

**Benefit.** Reduce the reach of unauthorized writes while avoiding dynamic
permission checks. “Near-zero” concerns incremental authority cost, not total
compilation/JIT/kernel cost. Different enforcement scopes prevent a direct
performance prediction.

| Prior measurement | Scope |
|---|---|
| PCC: **no runtime checking**, **1–3 ms** proof validation | Hand-written DEC Alpha packet filters, not unchanged Linux ([OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking)). |
| WIT: **10% mean / 25% maximum** overhead | Nine SPEC CPU2000 programs on Windows/Phoenix; field-insensitive analysis ([IEEE S&P 2008, §7.1](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)). |
| DFI: **43% intraprocedural / 104% interprocedural** mean overhead | Nine SPEC CPU2000 programs on Windows XP/Phoenix; §4.1.1 values, different data-flow contracts ([OSDI 2006, §4.1.1](https://www.usenix.org/event/osdi06/tech/full_papers/castro/castro.pdf)). |
| BGI: **6.4% mean CPU overhead** | 16 Windows Vista extensions, normally without recovery; Xframe UDP-send throughput fell **10.26%** ([SOSP 2009, §8, Table 6](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/BGI-SOSP.pdf)). |
| LXFI: TCP throughput retained; UDP **35%** lower, CPU **2.2–3.7×** | Stressed network-driver test; unchanged throughput is not zero cost ([SOSP 2011, §8.4](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)). |
| µSCOPE: up to **500× (99.8%)** aggregate privilege reduction at **15%** kernel-time cost | Modeled PageTable+EPT profile, neither implemented overhead nor write-only privilege ([RAID 2021, §8.3](https://www.seas.upenn.edu/~andre/pdf/uscope_raid2021.pdf)). |
| HAKC: IPv6 request/transfer throughput **about 20% lower** for 100 KB payloads | Linux 5.10.24 on Raspberry Pi 4; ApacheBench, ten trials. Performance used PAC/MTE instruction analogs that perform no actual checks; correctness was evaluated with emulation. These are estimates, not measurements on enforcing PAC/MTE hardware ([NDSS 2022, §VI-A–B, Fig. 7](https://web.mit.edu/ha22286/www/papers/NDSS22_2.pdf)). |
| O2C: sampled lmbench overhead **−1.26% to +3.81%**, Apache-IPv4 **up to 7.23%**; full-IPv6 local throughput loss **roughly 20–35%** for 1/10 MB transfers, as reported in the body | Linux 6.1, Intel i9-13900HX, varying compartment sizes and ML activation. Whole-system tests differ from the protected IPv6 path; negative samples do not establish a speedup or a zero-cost bound ([arXiv preprint, 2024, §8.3, Table 7/Fig. 4](https://arxiv.org/pdf/2401.05641)). |
| BULKHEAD: **2.44%** average overhead; one NGINX setting **7.29%** | Phoronix tests with 160 isolated Linux 6.1 modules; mean is not a bound ([NDSS 2025, §VII-B, Table V](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)). |

**Demonstration.** Use a complete admitted pipe closure and a fixed original
function contract. Mutate a store to a neighboring valid field in the same live
object/component, then through an alias; require actual stock rejection.
Keep the original contract fixed during mutation. Recomputing authority from the
candidate would authorize the very write the experiment intends to exclude.
An out-of-bounds failure demonstrates ordinary memory safety, not field authority.
Add a valid-contract control that changes payload values without changing
permitted destinations, bounds or lifetimes. A resulting byte-stream mismatch
is a functional-correctness failure, separate from field-authority enforcement.
Also exercise a permitted field in two live same-type objects. State whether
the entry contract restricts which object can be supplied; admitting both does
not establish tenant/object isolation. If such a restriction is claimed, test
retained aliases after transfer or retirement, rather than only direct arguments.

As a separate native-host API control, load TCP `struct_ops` probes that write
one allowed member and one disallowed member, retaining the raw stock verdicts.
This establishes the existing interface restriction. The eBPFOS result must
also reject a write allowed by the containing component/interface but absent
from the selected original function's contract. No native API supplies the
implementation behind the eBPFOS closure test.

Include a valid delegated callee write that the caller cannot perform directly;
repeat with and without inlining and state the resulting safety unit. Test
unauthorized exports, pointer publication, regrouping and replacement with the
same fixed rights. Rejecting a valid delegated operation violates source behavior;
accepting a direct store after set union supports only the combined unit.

Measure permitted function/field pairs against a component-wide union, separate
direct and delegated effects, and list unresolved aliases. This is granularity,
not an exploit-prevention percentage. Compare identical admitted implementations
with and without the restriction: count added JIT instructions, steady-state
cycles, load/verification time and memory. A compiler refusal or emitted report
alone cannot establish static enforcement or near-zero overhead. Run valid source
cases against the separate native oracle; descriptor read-only flags and nominal
BTF names do not confer verifier permissions, object bounds or lifetime.

## 5. Per-application debloating: load only needed functions

**Prior work and delta.** Ordinary Linux already auto-loads modules through
`request_module`; callers must check that the requested service became available
([kernel API documentation, accessed 2026](https://docs.kernel.org/core-api/kernel-api.html#kernel-module-auto-loading)).
Its module loader/unloader manages existing module units
([Linux source, accessed 2026](https://raw.githubusercontent.com/torvalds/linux/master/kernel/module/main.c)).
Loading code only when needed is therefore also a basic kernel capability;
automatic per-function verified closures and state/effect retirement are the
proposed distinction. Quach et al.'s piece-wise toolchain already retains
compiler-derived function dependencies in ELF metadata for application-specific
load-time selection. Its userspace prototype loads whole libraries, disables
unused pages and overwrites unused functions; partial-page edits incur
copy-on-write costs. Dynamically computed library names require training
([USENIX Security 2018, §§3.2, 5](https://www.usenix.org/system/files/conference/usenixsecurity18/sec18-quach.pdf)).
Dependency-aware function loading itself therefore also has a compiler precedent.
BlankIt predicts library functions needed at each application call site, loads
them on demand and unloads them on return
([PLDI 2020, author abstract](https://compilerlab.cc.gatech.edu/publications/)).
K-Polarizer adds needed functions to shared-library page-cache contents on demand
from offline-reconstructed libraries, sharing code between processes while
limiting each process's visible code
([ICSE 2026, conference abstract](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/110/One-Size-Does-Fit-All-Kernel-Assisted-Fine-Grained-Debloating-and-Layout-Randomizati)).
Demand loading with cross-process code sharing therefore also has a precedent;
these systems target library code, not admitted Linux implementation closures.
MultiK already supported function/basic-block kernel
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
a reachable callee. Prepare dependencies before enabling a new entry/path.
The feasible first claim is loading a new entry/variant with its entire closure
before publication. Paging arbitrary callees out of an admitted program requires
an additional mechanism; entry replacement does not establish it.
Retirement must remove or rebind all callers and asynchronous references before
freeing code. Interrupt-context paths must retain their required admitted
closures rather than depend on a loader that may sleep.
Keep boot/hardware and shared-service requirements separate from application
traces. Cozart found up to **79% of observed kernel features** only during boot
in its study ([POMACS 2020, §§1.2, 7.1](https://tianyin.github.io/pub/cozart.pdf));
this is a coverage warning, not an eBPFOS missing-function estimate.

**Benefit.** Less resident text and fewer reachable unused implementations.
The piece-wise study's coreutils whole-process code reduction was **78.22%**
with localized scanning versus **81.42%** with static linking. On Ubuntu 16.04,
an i7-4790 and musl-libc, loader work added **20 ms per process on average**;
running all **106** coreutils concurrently incurred **49 ms per process**
([USENIX Security 2018, §§6.2.4–6.3, Table 8](https://www.usenix.org/system/files/conference/usenixsecurity18/sec18-quach.pdf)).
These are userspace code-exposure/startup results, not released physical memory
or an eBPFOS loading-cost estimate.
BlankIt's author abstract reports averages of **97.2% less exposed library code**,
**97.9% fewer ROP gadgets** and **18% runtime overhead** across SPEC CPU 2006
([PLDI 2020, author abstract](https://compilerlab.cc.gatech.edu/publications/)).
K-Polarizer's conference abstract reports **76.1% gadget reduction on musl-libc**
([ICSE 2026, conference abstract](https://conf.researchr.org/details/icse-2026/icse-2026-research-track/110/One-Size-Does-Fit-All-Kernel-Assisted-Fine-Grained-Debloating-and-Layout-Randomizati)).
Gadget/code-exposure counts do not establish freed pages or memory-safety proofs;
neither abstract supplies an eBPFOS benefit estimate.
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
more memory. Report freed physical JIT pages, retained executable bytes and
allocation fragmentation separately; removing an entry or execute permission
alone does not demonstrate freed storage.
Exercise a cold legitimate dependency without retiring another
tenant's still-referenced closure.
Request a new entry not observed during training, delay/fail preparation, and
check that existing pipes keep working while the unpublished entry cannot run.
Retry only after its whole closure is admitted and linked; then exercise it and
repeat load/removal with another application retaining shared callees.
Report both functions exercised by the workload and functions retained to close
its possible calls. Their difference measures the cost of conservative loading;
it is not evidence of removable code.

## 6. Different subsystem versions per container or tenant

**Prior work and delta.** MultiK ran application-specialized Linux text images
with shared original kernel data and evaluated Docker deployments
([arXiv preprint 2019, §3.2, appendix A.1; no conference venue asserted](https://arxiv.org/pdf/1903.06889)).
FACE-CHANGE switched application-specific minimized code views in one guest
([DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)); Drawbridge supplied
per-application OS personalities above a host ABI
([ASPLOS 2011](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/asplos2011-drawbridge.pdf)).
VINO replaced selected member functions for specified objects
([OSDI 1996, §3.4](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm));
DynAMOS proposed concurrent specialized subsystem editions for different
processes ([EuroSys 2007](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Linux livepatch permits old/new functions across tasks during transition toward
one patch state, rather than independent persistent tenant variants
([kernel documentation, accessed 2026, §3](https://docs.kernel.org/livepatch/livepatch.html)).

X-Containers ran Linux-derived LibOS instances per container on Xen PV, with
processes/LibOS at one privilege level and containers as isolation units
([ASPLOS 2019, §§1–2](https://people.csail.mit.edu/delimitrou/papers/2019.asplos.xcontainer.pdf)).
vKernel used private container code/data in Rust modules alongside the shared
host kernel; PID-namespace-associated inline hooks rebound replacement modules
without restarting containers
([IEEE Transactions on Computers 73(7), 2024, §§III–IV](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF provides tenant-specific eBPF dispatch and state views on Linux 6.12,
including resource-based interrupt attribution, compiler auditing of helper/kfunc
state writes, developer safety annotations and BTF-based state overlays
([OSDI 2026, §§4–5](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
It virtualizes native-hosted extension execution, rather than compiling complete
Linux subsystem implementations into statically admitted code.

Thus per-application kernels, object binding, private code/data and tenant-specific
extensions are precedents. The candidate delta is **independently admitted,
automatically compiled Linux subsystem implementations with fixed function/type
authority and state/effect retirement**. Two implementation editions alone are
not new; incompatible tenant layouts remain outside the present design.

**Needs.** Bind implementations to objects/resources, including their callbacks,
shared callees and direct-call dependencies, rather than only the current task.
Field-write authority alone does not establish which tenant's object may be
accessed. Preserve attribution through descriptor transfer, delayed work and
creator exit; define treatment of intentionally shared objects. A recipient does
not automatically relabel an existing object's implementation. Retiring its
creator or namespace is insufficient while references remain. Implementation
selection does not itself prove tenant confidentiality or resource isolation.

Retain common layouts **and semantic contracts** for shared fields/globals.
Equal BTF does not establish equal field meaning across Linux versions; a shared
type-layout update includes all users. Replacing a shared callee requires
coordinating every caller bound to that version, even with distinct tenant entries.
Independent incompatible layouts need
separate type identities and an explicit design extension. Privatizing shared
Linux globals changes behavior and requires a stated variant contract.
Preserve source identity tests: `get_pipe_info` in Linux v6.12 checks
`file->f_op == &pipefifo_fops`; creation associates both endpoints with the same
pipe, and buffer accounting adjusts `user_struct.pipe_bufs`
([Linux v6.12 source, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/pipe.c)).
Cloning ops tables without an identity argument can break valid operations.
`dup`/`fork` share open-file descriptions and `SCM_RIGHTS` transfers a reference
([Linux man-pages, accessed 2026: open](https://man7.org/linux/man-pages/man2/open.2.html),
[unix](https://man7.org/linux/man-pages/man7/unix.7.html)).
io_uring registrations retain files after descriptor close; tagged removal waits
for in-flight users ([liburing documentation, accessed 2026](https://kernel.googlesource.com/pub/scm/linux/kernel/git/axboe/liburing/+/refs/heads/master/man/io_uring_registered_files.7)).
Include those roots when configured; use the actual tested source's identity rules.

**Benefit.** Canary a compatible subsystem update for selected objects while
other applications retain the old implementation, with potentially less duplicated
state than separate kernels. Quantified precedents require scoped comparisons:

| Prior measurement | Scope |
|---|---|
| MultiK: **0.19% Apache overhead** | Specialization example, not eBPFOS dispatch/admission cost ([2019 preprint, abstract](https://arxiv.org/pdf/1903.06889)). |
| X-Containers: **8.8 MB X-LibOS** | Micropython kernel segments/stacks/page tables/slab allocations; one measured instance, not projected sharing savings ([ASPLOS 2019, §5.7, Figure 9b](https://people.csail.mit.edu/delimitrou/papers/2019.asplos.xcontainer.pdf)). |
| vKernel: **about 2.5 s** offline instance build | Default security profile; Alpine startup includes module loading but excludes this preparation ([IEEE Transactions on Computers 2024, §V-A](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)). |
| vBPF: **up to 3.9× lower lmbench latency; 29% higher PostgreSQL throughput** | sysdig in a different tenant namespace versus globally attached native eBPF. Irrelevant monitoring is bypassed; these are interference reductions, not Linux implementation speedups ([OSDI 2026, §§6.1, 6.4](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)). |

Measure cold compilation/admission separately from prebuilt reuse. Compare
interference with and without unrelated tenant instrumentation; a variant's own
optimization gain is a separate comparison. Density comparisons require total
memory and matched isolation contracts, not only extra text bytes.

**Demonstration.** At milestone one, construct two object cohorts through the
complete pipe closure's exports, bind compatible variants, and update one cohort
under concurrent load. Test independent pipes and a pipe shared across cohorts;
close the creator's reference while another user continues I/O. Exercise parked
waits/callbacks from a different executing context, proving that routing follows
the retained object binding. Rebind or release all entry/effect references before
retirement. Check stream data, return values, ops-table identity-dependent
capacity/splice lookup and aggregate buffer accounting through resize/release.
Measure unaffected-cohort tail latency, switch pause and text/state footprint.
These driver cohorts demonstrate binding, not complete container isolation.

On the minimal kernel run two BusyBox pipeline groups, transfer/inherit descriptors
through admitted `dup`/`fork`/`SCM_RIGHTS` closures, and test creator exit and
namespace/cgroup movement. When io_uring is fully admitted, retain an endpoint
as a registered file after descriptor close; switch with I/O pending, remove its
registration and check completion/tagged notification. Compare each variant with
its separate native oracle. A specialization of one Linux revision demonstrates
variants; claim cross-version coexistence only for two actual source revisions
with their shared layout/semantic contracts established.

## 7. Live component regrouping without changing authority (added)

**Prior work and delta.** Knit composed existing C systems components using
static linking specifications and could flatten programmer-selected groups for
cross-component inlining and ordinary compiler optimization. Its demonstrated
composition analyses checked declared constraints, not every memory access;
it explicitly targeted configuration-time composition rather than live updates
([OSDI 2000, §§1, 4, 6](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
Recovering optimization across component boundaries is therefore prior work.
FlexOS selects compartment mappings, protection mechanisms and sharing strategies
at build/deployment time, using shared-data annotations and generated call gates
([ASPLOS 2022, §§1–4](https://owl.eu.com/papers/flexos-asplos22.pdf)).
SPIN's dynamic linker could combine existing domains into aggregate namespaces,
without exporting additional symbols during resolution
([SOSP 1995, §3.1](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf)).
Runtime composition of groups is therefore also a precedent.
Click's Linux kernel driver hot-swapped router configurations: initialization
failure left the old configuration running, while successful installation
transferred state such as queued packets for element classes explicitly
supporting transfer. Element class definitions could also be loaded and removed
([ACM TOCS 18(3), 2000, §2.6](https://read.seas.harvard.edu/~kohler/pubs/click-tocs00.pdf)).
Live graph replacement with supported state transfer is therefore a direct
precedent. Changing a graph's behavior differs from regrouping an unchanged
implementation solely for optimization and update granularity.
LibrettOS switches an application's networking between a server and direct
SR-IOV access using NetBSD code. TCP state stays in the application; packets
without acknowledgements are retransmitted rather than drained before switching.
The prototype implements network mode switching; storage mode switching requires
further mechanisms
([VEE 2020, §§3.2–3.3](https://rusnikola.github.io/files/librettos-vee20.pdf)).
Live adaptation of an OS's service path therefore also predates eBPFOS.
CubicleOS separated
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
compiled Linux under fixed function authority, rather than selectable OS
modularity or live I/O-path adaptation generally.

**Needs.** Rebuild/link groups through ordinary LLVM passes, retain authority
and type contracts, and switch the resulting replacement closure. Inlining must
carry constituent authority and expand invalidation dependencies; previous
verification results cannot blindly be reused after code changes.
The compiler must preserve which source function authorizes each write through
inlining and optimization. Merging groups must not turn their combined write set
into permission for every member. Splitting a static subprogram into an
independently admitted entry also requires proving its actual caller/context
contract; a previous caller-specific admission does not establish that entry.

**Benefit.** Put frequently interacting functions in one optimization unit to
recover inlining, or split cold functions for smaller future updates. There is
no cited speedup for this exact capability; optimization may instead increase
load cost or text size.
Knit's Clack IP-router flattening reduced packet traversal from **2,411 to
1,574 cycles** on 200 MHz Pentium Pro machines; only the router was flattened
([OSDI 2000, §6, Table 1](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/)).
This is a static composition result in an OSKit-derived kernel, not live Linux
regrouping or an eBPFOS speedup forecast.
Click reported installing a **50-element** configuration in **less than 0.1 s**
on a 700 MHz Pentium III; this is installation time, not a bound on packet pause
([ACM TOCS 18(3), 2000, §2.8](https://read.seas.harvard.edu/~kohler/pubs/click-tocs00.pdf)).
Its later three local optimizations together reduced forwarding-path CPU time
**1,657 → 1,101 ns (34%)**, using the same processor model and modified Linux
2.2.16; the measurement excludes device interactions and does not isolate fusion
([ASPLOS 2002, §§8.1–8.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
CubicleOS's SQLite partition experiment reported **4.1× native-Linux query time
with three cubicles and 5.4× with four**, separating RAMFS from the virtual file
system in the latter configuration
([ASPLOS 2021, §6.5](https://www.doc.ic.ac.uk/~lvilanov/publications/files/asplos21_cubicleos.pdf)).
That measures a protection-domain partition change across deployments, not live
regrouping or an expected eBPFOS speedup. Compare optimization gains with the
cost of rebuilding/admitting the larger update closure.
LibrettOS measured **56 ms server → direct and 69 ms direct → server** switching
with Nginx at concurrency 20, spending half the test in each mode, on Xen 4.10.1
and 10GbE hardware
([VEE 2020, §5, Table 3, §5.5](https://rusnikola.github.io/files/librettos-vee20.pdf)).
These are network-mode handoff costs, not code-regrouping costs or a prediction
for eBPFOS.
The current [partition diagnostic](../../experiments/m2-busybox-set/PARTITION.md)
has 972 source groups and 63.24% cross-group calls among mapped ftrace-visible
calls. That motivates measuring locality; omitted inlined/notrace calls prevent
treating it as all-call frequency or a predicted optimization gain.

**Demonstration.** Build the complete pipe closure in two legal groupings, one
favoring a measured hot edge and one allowing a smaller cold-path update.
Switch under load with unchanged layouts and service paths; retain buffered data
and operation progress through regrouping. Report instructions/cycles, rebuilt
functions, verification time, text bytes, and repeated unauthorized-write
rejections. Include a write that only another group member may perform, checking
rejection before and after inlining; ordinary out-of-bounds rejection does not
demonstrate unchanged field authority. Compare fixed merged, fixed split, and
live-regrouped closures under matched LLVM settings: faster merged code alone
demonstrates inlining, while
live regrouping must justify its preparation cost against the fixed choices.
Fail preparation before publication and check that the original grouping,
buffered data and entry bindings remain usable; repeat successful and aborted
regrouping without accumulating old code or registrations.
This is an optional extension after the main switch demonstration.

## 8. Instrumented variants of any function on demand

**Prior work and delta.** KernInst instrumented almost any instruction of an
unmodified running Solaris kernel; instrumentation was privileged/trusted, with
broader safety checking left as future work
([OSDI 1999, §5](https://www.usenix.org/legacy/events/osdi99/full_papers/tamches/tamches_html/tamches.html)).
DTrace provided dynamic kernel/user instrumentation, **zero disabled-probe
effect** and about **30,000 kernel points** even on small systems
([USENIX ATC 2004](https://www.usenix.org/conference/2004-usenix-annual-technical-conference/dynamic-instrumentation-production-systems)).
Linux Kprobes covers most kernel code with exclusions
([kernel documentation, accessed 2026](https://docs.kernel.org/trace/kprobes.html));
KCOV supplies compiler-inserted per-task coverage/comparison operands, with
annotations for remote kernel-thread/softirq coverage
([kernel documentation, accessed 2026](https://docs.kernel.org/dev-tools/kcov.html)).
Dynamic ftrace selects functions and patches out disabled calls; `tracing_on=0`
only stops recording and can retain overhead
([kernel documentation, accessed 2026](https://docs.kernel.org/trace/ftrace.html)).
KCSAN has runtime controls/report filtering, and Linux Runtime Verification
has model-based monitors with enable/disable controls
([kernel documentation, accessed 2026: KCSAN](https://docs.kernel.org/dev-tools/kcsan.html),
[Runtime Verification](https://docs.kernel.org/trace/rv/runtime-verification.html)).

Bento installed provenance tracking through safe Rust filesystem live upgrade
([FAST 2021, §§3.4, 5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
Split Kernel built hardened/unhardened Linux functions and selected a partition
for trusted/untrusted processes at runtime
([CCS 2014, authors' abstract](https://research.ibm.com/publications/a-tale-of-two-kernels-towards-ending-kernel-hardening-wars-with-split-kernel)).
PartiSan generated Linux-application function variants at build time and selected
sanitized execution using indirection/background policies; it did not switch
within an active invocation
([RAID 2018, §§3, 8](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
Runtime selection between instrumented implementations is therefore prior work.
The incremental opportunity is **admitting an instrumented Linux implementation
under fixed source-function authority, then retiring its code and effects through
the common switching contract**. On-demand observability itself is not new.

**Needs.** Generic compiler insertion, bounded telemetry, context-correct calls
and epoch retirement. A diagnostic helper owns its buffers and is reached through
a typed, declared export; admit its full closure. Instrumentation cannot grant
the original function new direct kernel-field or telemetry-buffer write rights.
“Any function” means admitted units, including inlined callees, in demonstrated
contexts; NMI/entry and verifier/runtime instrumentation need separate evidence.

Specify the observable invariant, source-synchronized snapshot and required
history. Linux's `wip` monitor documents an interrupt-induced inconsistency
between a preemption-state change and its trace event
([kernel documentation, accessed 2026](https://docs.kernel.org/trace/rv/monitor_wip.html)).
PartiSan explicitly excludes effective selective ThreadSanitizer coverage when
one conflicting access is uninstrumented
([RAID 2018, §8](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
An observer installed after object creation cannot recover earlier allocation,
initialization or access history from switchability alone. Include necessary
producer/consumer instrumentation and valid metadata, or report coverage only
since activation. Diagnostic checks supplement static admission; they cannot
admit unsafe code. Removal drains observers and releases their state.

O2C's transition classifier addresses this pre-existing-object problem with
inference ([arXiv preprint, 2024, §§4, 6](https://arxiv.org/pdf/2401.05641)).
For eBPFOS, retain exact allocation/lifetime facts from bootstrap or establish
the required metadata at a justified quiescent point. A classifier's measured
accuracy cannot supply stock admission or a migration root/lifetime proof.

**Benefit.** Diagnose internal behavior or permitted-field logical faults without
permanent whole-kernel instrumentation. PartiSan's SPEC integer geometric-mean
ASan overhead fell **103% → 33%**, UBSan **59% → 14%**, with matched PGO profiles
and a **1% estimated sanitization budget**, using median reference runs of three
trials. Partitioning alone cost **2%**; ASan bookkeeping without checks still
cost **27%**. These sampled user-program results do not establish complete
detection or eBPFOS overhead
([RAID 2018, §6, Table 3](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
Measure enabled, recording-disabled and fully retired variants separately;
zero disabled-probe cost already has precedents.

**Demonstration.** Switch the complete pipe closure to read/write variants
recording internal branches and occupancy, then retire them under load. Compare
stream/poll/block semantics, dropped telemetry, enabled overhead and performance
after retirement. Install on new and already-live partly filled pipes; test
metadata initialization during concurrent writes and event counts against the
driver's operation stream. Stop recording, disable execution and fully retire
in separate controls; only the last demonstrates code/effect removal.
Once authority is enforced, the same unauthorized store must fail admission in
ordinary/instrumented variants. Optionally monitor a source-synchronized pipe
invariant, with a separately labelled, admitted permitted-write logical mutation.
Report detection, misses and false alarms under valid concurrency; verifier
checks remain enabled. Scope coverage to the exercised closure, not every function.

## 9. Profile-guided re-optimization while code runs

**Prior work and delta.** KernInst profiled, repositioned and replaced running
Solaris 7 TCP code, including re-optimization of installed versions
([Workshop on Binary Translation 2001, §§2–3, 6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus automatically specialized Linux-hosted eBPF network IR with verifier
admission ([ASPLOS 2022, §§4–6](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Linux documents production profiling, profile merging and AutoFDO rebuilding
([kernel documentation, accessed 2026](https://docs.kernel.org/dev-tools/autofdo.html)).
BOLT optimizes linked `vmlinux`, updates code metadata including ORC unwind
information, and requires repackaging/rebuilding the boot image
([LLVM documentation, accessed 2026](https://github.com/llvm/llvm-project/blob/main/bolt/docs/OptimizingLinux.md)).
Online commodity-kernel optimization and strong native offline optimization both
exist. The delta is **a complete automatically compiled Linux closure with fixed
function/type authority and safe publication/retirement**; PGO alone should not
define the paper. Code-layout optimization does not migrate data layouts.

**Needs.** Profiling, retained LLVM IR, standard LLVM optimizations, stock BPF
codegen/verifier/JIT and epoch publication. No project-specific JIT or code cache.
Preserve contracts: profile likelihood is not a correctness assumption. Confirm
that the emitted stock-JIT code retains the intended optimization; profile
metadata alone is not evidence of better native layout. Native BOLT is a baseline,
not a route to rewriting admitted BPF or replacing the JIT. Discard stale profiles
and unprofitable variants. For equal work, include profiling, compilation,
admission, publication and interference costs in total elapsed time. A phase
shorter than break-even should retain the generic implementation.

**Benefit.** Adapt to workload phases without restarting applications. Published
results show opportunity and preparation costs, not BusyBox/eBPFOS predictions:

| Prior measurement | Scope |
|---|---|
| KernInst: **36.0 → 33.6 s** Web-client benchmark; **6.6 → 5.44 μs** `tcp_rput_data` plus callees | UltraSPARC Solaris online optimization ([WBT 2001, §6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)). |
| Morpheus: **2× Router throughput**; Katran preparation **569 ms analysis/instrumentation/optimization/map reading + 151 ms bytecode generation**, injection **6.1 ms** | Router: high-locality, single-core, 64-byte traffic; separate Katran worst-case preparation ([ASPLOS 2022, §§6.1, 6.3, Table 3](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)). |
| Linux BOLT: **2% TAO QPS**, **2.5% RocksDB `db_bench fillseq`** gains on top of PGO; about **30% fewer retired near-taken kernel branches** | Developer measurements; counter reduction differs from application speedup ([Linux Plumbers Conference 2024, slide 14; not a peer-reviewed evaluation](https://lpc.events/event/18/contributions/1921/attachments/1465/3154/BOLT%20for%20Linux%20Kernel%20LPC%202024%20Final.pdf)). |
| *One Profile Fits All*: **8.02% pooled-profile versus 10.03% application-specific average end-to-end speedup** | Eight data-center applications, Linux 5.11/LLVM 13; code layout, not live publication ([ACM SIGOPS OSR 56(1), 2022, §§2.1, 4](https://meugur.github.io/files/one-profile-fits-all-osr-22.pdf)). |

The pooled-profile result motivates a strong shared baseline before attributing
gains to application-specific profiles. Steady-state gains exclude online
preparation/retirement costs unless those are explicitly measured.

**Demonstration.** Alternate small-message/bulk pipe phases. Collect profiles,
rebuild the complete closure and switch under load without changing layouts.
Compare generic, pooled-profile offline PGO, application-specific offline PGO and
online PGO with matched settings. Add fixed variants trained separately for each
phase as an offline phase-informed control; run them on the opposite phase to
expose regressions. Measure workload time, cycles, tail latency, text size,
instruction-cache/branch behavior, pause, compile/admit cost and break-even.
Charge profiling/background compilation CPU even on separate cores. Test phase
lengths above/below break-even, with generic execution as a control; include
old/new text coexistence and retirement costs. Use the closure driver at the
first milestone. On the minimal BusyBox kernel repeat through actual pipelines
and include separately booted native PGO/BOLT controls where supported; report
unsupported configurations. A faster hot loop alone is insufficient.

## 10. Live kernel data-layout diversification (added)

**Prior work and delta.** A MINIX-based system already permuted structure
members and migrated live state between differently randomized OS-process
variants, uniformly per structure type, excluding packed/unsafe layout-dependent
cases ([USENIX Security 2012, §§5–6](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
SALADS compiled selected Linux structures into self-randomizing objects, using
per-instance offset records, instrumented accesses and spinlock synchronization.
It supported independent layouts for same-type instances and restored fields or
objects before incompatible pointer/API uses
([ESORICS 2015, §§3–4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
SALADSPlus changed instrumented programs' protected-type whitelist at run time
and waited for concurrent instrumented accesses before each relayout cycle
([Cybersecurity 1(3), 2018, “Dynamic data structure layout randomization”](https://link.springer.com/article/10.1186/s42400-018-0003-x)).
Linux RANDSTRUCT randomizes selected structures at compile time
([Linux v6.12 source, 2024, `security/Kconfig.hardening`](https://github.com/torvalds/linux/blob/v6.12/security/Kconfig.hardening)).
Live Linux field-layout diversification and automatic instrumentation therefore
already have direct precedents. eBPFOS would combine relayout with stock
static admission of every accessor and coordinated state-preserving type epochs.
Its single-layout-per-type contract provides less instance diversity than SALADS;
the ledger must also preserve live effects across each replacement. Treat this
as another use of verified migration, rather than a new security primitive.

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
SALADS's Linux 2.6.23.1 evaluation selected **23 structures**, used an access
threshold of **5**, and reported **6.7–28.8% lmbench overhead (16.7% average)**,
including **6.7% for its pipe test**. Its boot-time memory-use measurement averaged
**8.6% extra over three boots**
([ESORICS 2015, §§4.2–4.4, Table 4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
These are costs of different mechanisms, not eBPFOS forecasts. Any security
benefit needs a threat outside the established admission guarantees and its own
evaluation. Under eBPFOS's proposed field authority, rejection of a wild write
belongs to admission; an authorized function writing the wrong logical value is
not repaired by moving that field. Neither supplies a diversification result.

**Demonstration.** After the complete pipe closure switches correctly, generate
several supported internal field reorderings from the same unchanged source.
Cycle epochs with live data, poll users, and blocked calls. Compare exported
behavior and retained field values with the native oracle, not raw bytes between
different layouts. Report changed offsets, migration/pause distributions, text
and object bytes, and retained aliases. This demonstrates diversification's
mechanism; it does not establish an attack-prevention rate.
Compare unchanged layout, one-time relayout and periodic eager relayout at
several frequencies. Separate steady-state field-access cost from recompilation,
admission and migration; inspect whether accesses retain fixed offsets per epoch.
This tests a possible cost distinction from per-instance offset instrumentation,
without assuming the stock JIT preserves an optimization or that lazy migration
has the same access cost.
Include a compiler control with an unsupported layout-dependent access and
confirm that the original layout remains selected. Report which types and
accessors can actually change; do not infer universal relayout from one movable
structure.

## 11. Function-granular fault containment and micro-reboot

**Prior work and delta.** Microreboot restarted JBoss components or dependent
groups, keeping important state outside them; safe retries required idempotence,
rollback or compensation ([OSDI 2004, §§2, 3.2, 7](https://www.usenix.org/legacy/events/osdi04/tech/full_papers/candea/candea_html/index.html)).
Nooks isolated/restarted Linux extensions
([SOSP 2003](https://nooks.cs.washington.edu/nooks-sosp.pdf)); shadow drivers
preserved service using class-specific configuration recording, stand-in request
handling and state reconstruction
([OSDI 2004, §§3–4](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html)).
SafeDrive used Deputy annotations, static analysis and inserted per-pointer
checks for existing Linux C drivers, then restarted failed drivers without
restoring their state or sessions
([OSDI 2006, §§2–4](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Thus, language-based Linux containment and transparent restart both have precedents.

Novković and Golub's FreeBSD 14.0-CURRENT sandbox uses developer-written policies,
LLVM instrumentation and per-CPU page tables for SMP subsystem separation.
Its prototype halts on an isolation violation and excludes dynamically allocated
kernel memory; the design's process-termination illustration is not evidence of
implemented local recovery
([Computers & Security 127, 2023, §§4–5, 8](https://doi.org/10.1016/j.cose.2023.103104)).
This further separates two obligations for eBPFOS: admission must protect live
objects at function/field granularity, and recovery must restore service after a
failure that admission does not prevent.

Akeso added request-level rollback to Linux core code using compiler-inserted
state logging and cross-thread dependency tracking. Its **132 changed/added
source lines** exclude that compiler infrastructure; fault detection is supplied
separately, and device/user-space consistency remains limited
([ASPLOS 2009, §§3, 5–7](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
Membrane restarted Linux 2.6.15 ext2/ext3/VFAT, retaining application sessions
through checkpoints, operation replay and intertwined-stack unwinding. It favors
transient fail-stop faults; wild writes can defeat recovery without stronger
isolation. Repeated deterministic failures return `-EIO`. Filesystem changes
were **1–5 added lines each**, plus **4 JBD lines**; the checkpoint-enabled
kernel framework added **5,369 lines and modified 89**
([FAST 2010, §§3.2, 4.4, Table 7](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
These are direct stateful recovery precedents for existing monolithic Linux,
not only recovery of extension policies.

CuriOS kept client-specific server state in client-associated, client-inaccessible
memory, granting write access during protected calls; server-supplied recovery
methods reconstructed state after restart
([OSDI 2008, §§3–4](https://www.usenix.org/events/osdi08/tech/full_papers/david/david.pdf)).
RedLeaf uses safe Rust domains, isolated private heaps and shared references
whose ownership/immutable borrows are tracked across domain calls. Generated
proxies capture continuations and return typed errors; driver-specific shadows
record/replay initialization for restart. The microkernel, device crates and
compilation environment remain trusted
([OSDI 2020, §§3–4.4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
Zero-copy language-based containment and transparent recovery are thus
precedents; RedLeaf does not automatically admit original Linux functions.
VampOS reboots Unikraft components using message-passing calls, interaction
logging/replay, checkpoints and Intel MPK isolation. Its fault model excludes
deterministic bugs/permanent failures and does not recover root-cause components
that caused another component to fail
([DSN 2024, §§II-B, IV–V](https://dsn2024uq.github.io/Proceedings/pdfs/DSN2024-6rvE3SSpzFYmysif75Dkid/410500a015/410500a015.pdf)).
State placement, recoverable interfaces and actual reconstruction are mechanisms
that eBPFOS must supply; field ownership and an effect ledger alone do not supply them.

Rex removes a panicking extension, its maps and extensions sharing those maps;
this is crash-stop containment, not state-preserving restart. Its watchdog defers
termination inside helpers and cannot interrupt extensions already running in
hard-interrupt/NMI contexts
([USENIX ATC 2025, §§5.5–5.7](https://www.usenix.org/system/files/atc25-jia.pdf)).
kSFS ports FUSE NTFS/exFAT implementations to in-kernel WebAssembly with a
FUSE-derived interface, runtime memory protection and preemptible termination.
It trusts AOT instrumentation rather than verifying code at kernel load. Its
four fault-module mount tests terminated the faulty sandboxes without kernel
crashes/stalls; they do not demonstrate state-preserving restart. Data loss on
the sandbox's own partition is outside its guarantee
([USENIX Security 2026, §§3.2–3.3, 7.5](https://www.usenix.org/system/files/usenixsecurity26-peng-dinglan.pdf)).
Jia et al. demonstrated a crash through an unchecked nested NULL helper argument
and **800-second** nested `bpf_loop` execution holding RCU
([HotOS 2023, §2.2](https://sigops.org/s/conferences/hotos/2023/papers/jia.pdf)).
These historical examples do not establish current unfixed vulnerabilities.
The proposed delta is automatically derived, fixed per-source-function authority
and stock admission throughout a Linux closure, combined with safe retirement
and a demonstrated recovery protocol. Do not claim the invention of kernel recovery.

**Needs.** Static rejection of unsafe code, plus a separate detector, recoverable
state, lock/reference repair and defined client-visible recovery. Valid writes
can corrupt abstract state; hardware faults remain outside static prevention.
The recovery set follows shared-state/dependency obligations, rather than the
failed function or component name. Recovery code must remain usable outside
that set. Waiting for a failed call to drain does not recover a call that cannot
finish. Ledger cleanup does not restore buffered data or undo committed I/O;
recovery after another thread consumed a write needs a dependency/commit protocol,
logging or another justified reconstruction mechanism, with measured costs.
Repeated deterministic failures require correction, request rejection or a stated
failure outcome, rather than claiming that the same-version restart cured them.
Component membership is not a recovery heap boundary: objects referenced by
surviving functions cannot be reclaimed merely because their allocating component
restarts. Establish object/reference lifetimes separately from field authority.
Per-call proxies/continuations as used by RedLeaf would require an explicit
change to the present direct-call/quiescence contract, rather than following
automatically from static admission
([OSDI 2020, §3.1.4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).

A bounded step does not bound total CPU time or a lock/RCU lifetime across
re-entries. Require context-correct scheduling and quiescence that preserve
source ordering; releasing a lock early is not a generic recovery transformation.
State the remaining KOperation contracts. Compiling the runtime does not itself
prove availability or restoration of service invariants.

**Benefit.** Limit disruption when state and dependencies permit local recovery.
Microreboot measured **411–825 ms** for an individual EJB/dependent group versus
**19,083 ms** for JVM/JBoss, averaged over ten trials with 500 concurrent clients
([OSDI 2004, §5.2, Table 3](https://www.usenix.org/legacy/events/osdi04/tech/full_papers/candea/candea_html/index.html)).
Membrane preserved application operation and filesystem consistency/usability in
**47 targeted fault tests**. Its controlled recovery experiment measured
**8.6 ms** with empty tracked state, **22.0 ms** with 800 open sessions, and
**25.2 ms** with 100,000 operation-log records. Failure-free VFAT sequential
writes took **18.5 → 20.2 s** (**9.2%**, calculated from Table 4); the numerical
table does not support a blanket claim of at most 2% overhead
([FAST 2010, §5, Tables 3–6](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).

VampOS measured component reboot times **up to 48 ms** after 1,000 Nginx GETs,
over ten trials. Its Nginx rejuvenation test recorded **0/255 failed requests**
versus **64/255** with full Unikraft reboot; this proactive test is not a random
fault-recovery rate. Four application benchmarks reached **1.46× execution time**;
its Redis full-reboot baseline enabled synchronous AOF/`fsync`, so its Redis
speedup is not a matched durability-cost comparison
([DSN 2024, §§VII-B–D](https://dsn2024uq.github.io/Proceedings/pdfs/DSN2024-6rvE3SSpzFYmysif75Dkid/410500a015/410500a015.pdf)).
Akeso's Linux runtime ratios were **1.08× bzip2, 1.26× gcc and 5.6× Postmark**
versus SVA without recovery, not native Linux; recovery latency was not reported
([ASPLOS 2009, §6, Table 4](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf)).
These results motivate recovery while showing its state-dependent costs; none
predict eBPFOS latency, overhead or protection rates.
RedLeaf's in-memory block-driver test crashed the driver every second during
continuous 4K file I/O. Writes fell **423 → 356 MB/s (reported 16%)** and reads
**2,164 → 2,062 MB/s (reported 5%)**. These include repeated recovery, not solely
failure-free isolation overhead or arbitrary shared-state restoration
([OSDI 2020, §5.4, Fig. 11](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).

kSFS NTFS sequential-write throughput was **1,220 MiB/s**, versus **1,005 MiB/s
FUSE and 1,501 MiB/s Linux NTFS**: about 21% above FUSE and 19% below Linux.
The one-thread fio test used 4 MiB writes, a 128 GiB file and `fsync` every 64
writes; medians cover ten runs on an EPYC 7443P with patched Linux 6.1.38
([USENIX Security 2026, §§7.1–7.2, Table 4](https://www.usenix.org/system/files/usenixsecurity26-peng-dinglan.pdf)).
This compares different filesystem implementations/interfaces, not isolated
sandboxing overhead, recovery cost or a near-zero overhead guarantee.

The FreeBSD sandbox's protected dummy syscall took **2.083 → 2.810 µs**
(**34.90% latency overhead**), on an Intel i3-4130, with matching kernel
configurations and KPTI enabled, over 30 runs. This measures its paging-based
protection entry/exit, not recovery or a whole-kernel overhead bound
([Computers & Security 127, 2023, §6.1, Table 2](https://doi.org/10.1016/j.cose.2023.103104)).

**Demonstration.** Separate three results: unsafe variants rejected before
execution; allocation/service errors handled without restart; and actual
post-failure state recovery. For the last, inject a declared transient fault
leaving permitted pipe state inconsistent, detect it, and reconstruct the stated
service invariant while another pipe serves requests. Keep stock admission and
fixed authority. Measure open-descriptor preservation, lock/reference balance,
lost/duplicated bytes, failed operations and recovery latency. Discarding buffered
bytes or removing dependents counts as interrupted service/lost state.
Keep mount/entry-time containment separate from recovery after successful calls
have created live state and clients depend on it.

Include a second consumer that already acted on the affected write; report the
full dependent recovery set and unsupported failures. Contrast same-version
restart with a corrected replacement for a deterministic permitted-write bug.
Keep a surviving caller's references to shared objects across failure; check
outstanding references, allocations, lock/reference balance and eventual
reclamation.
Measure failure-free recovery-support cost separately from outage and replay cost.
Successful code retirement alone is not recovery. Until reconstruction exists,
label the milestone as prevention, error handling or replacement, as appropriate.
For resumable closures, run a long legitimate operation while another pipe
makes progress and an update is requested. Measure re-entries, competing-operation
latency and quiescence with carried lock/RCU state. A finite successful run does
not prove universal freedom from hangs. Repeat applicable tests through BusyBox
on the minimal all-eBPF kernel; keep native Linux as the separate oracle.

## 12. Architecture-portable kernel components

**Prior work and delta.** LLVA-OS already ported Linux 2.4.22 to a virtual ISA
with abstract kernel operations. Its x86 prototype replaced assembly with C or
LLVA-OS calls by hand; both GCC and LLVM versions booted to multi-user mode.
Memory safety was outside its scope; its evaluation used only x86
([WIOSCA 2006, §§I, IV–V](https://llvm.org/pubs/2006-06-18-WIOSCA-LLVAOS.pdf)).
SVA added typed kernel/application execution and abstract privileged operations,
combining static type checking with runtime bounds/indirect-call checks
([SOSP 2007, §§3–5](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
Virtual-ISA execution of an existing Linux kernel therefore has a direct
precedent; the proposed delta requires automatic unchanged-source lowering,
stock static admission and stateful replacement contracts together.
Transkernel's ARK dynamically translated unmodified stateful Linux
suspend/resume code from ARMv7-A to ARMv7-M, with stateless-service emulation
and native fallback for cold paths. Its OMAP4460 prototype shifted the kernel
address range and excluded devices with unrouted interrupts. Cross-ISA kernel
execution therefore also predates eBPFOS; this is a DBT/emulation system, not
stock static admission of complete replaceable closures
([USENIX ATC 2019, §§3, 6, 7.5](https://www.usenix.org/system/files/atc19-guo_0.pdf)).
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
Cross-ISA offloading additionally needs compatible shared-memory addressing,
cache/coherence and interrupt routing, with target-supported stock execution.
Bytecode portability alone supplies neither those facilities nor transfer of
live execution contexts; the two-target experiment below tests separate kernels.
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
LLVA-OS's 4 MB pipe-transfer test with 4 KB buffers fell from **264.17 to
200.84 MB/s (23.97%)** on a 550 MHz Pentium III. This comparison used native
and LLVA-ported Linux compiled with GCC, isolating the interface overhead;
the LLVM virtual-ISA build was not performance-compared
([WIOSCA 2006, §V, Table VI](https://llvm.org/pubs/2006-06-18-WIOSCA-LLVAOS.pdf)).
It motivates measuring hardware abstraction and user-copy cost separately from
bytecode/JIT cost, not predicting eBPFOS overhead or a portability speedup.
ARK reported a **2.7× average busy-execution cycle-count ratio** (Cortex-M3/A9)
with a warm translation cache; an M3 cycle was **6× longer**. Its **34% lower
device-suspend/resume energy** on OMAP4460 combines measured core energy with
modeled DRAM/IO energy. Neither number is a whole-kernel latency or energy bound
([USENIX ATC 2019, §§7.1, 7.3–7.4](https://www.usenix.org/system/files/atc19-guo_0.pdf)).
This illustrates a prior energy use case for heterogeneous execution, not an
eBPFOS benefit estimate or a supported offloading mechanism.

**Demonstration.** Admit and exercise the same pipe-source closure under real
x86-64 and arm64 KVM with corresponding native oracles. Claim byte-identical
reuse only after testing the same object on both targets with compatible
layout/ABI/context contracts and instruction support; otherwise report target
builds. Distinguish source reuse, target recompilation and unchanged bytecode,
accounting separately for target-specific KOperations/assembly dependencies.
Use both cold and reused load/admission cases, including JIT preparation in
total cost. Executing an already prepared object alone hides deployment cost.
Repeat switching and atomics/ordering tests on each. Use a 4 MB pipe workload
with several buffer sizes to expose copy/entry costs; report per-target native
ratios rather than interpreting different CPUs' absolute throughput as a compiler
speedup. A host cross-build or software-emulated boot is a diagnostic. Reusable
logic atop two adapters does not establish portability of hardware entry,
privileged operations or the complete kernel.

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
| Application specialization | Generic/specialized admitted closures; shared minimal Kconfig baseline; matched native settings/privilege; constant-only and pooled-profile PGO controls; code-only/layout-only variants | Net application benefit and which transformation pays, including preparation and guard/invalidation costs |
| Complete effect teardown | Matched registration workload and repeated replacement/removal with live subscriptions; separate native BPF-link lifetime control | Correct retained subscriptions, drained retired registrations, cleanup cost, and coverage beyond a supported attachment |

A generated field reorder alone supports layout migration, not a real
cross-Linux-version upgrade. Code-only specialization supports that narrower
claim; it does not demonstrate optimized live data layouts. If specialization
does not repay preparation within the measured application lifetime, report the
mechanism and cost rather than headline a net speedup. These distinctions matter
because the close live-update and specialization precedents above already
establish the individual mechanisms.
In particular, DynAMOS's pipefs adaptation predates the proposed pipe milestone
([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf));
the subsystem choice alone supplies no novelty. Show the automatic compilation,
admission, type/accessor coordination and effect retirement that distinguish it.

The distinguishing claim should be scoped to **automatically compiled Linux
closures that have actually been admitted and run**. A pipe result supports one
complete subsystem; it does not establish a verified whole kernel, arbitrary
cross-version migration, incompatible tenant layouts, or general fault recovery.

At milestone one, use an eBPF driver that constructs objects through the
closure's exports and reproduces BusyBox-relevant operations. Report this as a
closure test. Actual BusyBox syscall execution requires the minimal all-eBPF
kernel; native Linux runs separately as the oracle.

The [closure census](../../experiments/m2-busybox-set/STATUS.md), at commit
`995c0717`, reports **50/21,462 configured-image functions closure-complete**
in checked private caller contexts, **zero complete subsystem admissions and
no KVM switching result**. Its saved matching BTF/IR and recorded ELF denominator
are not a fresh census of the changed persistent `vmlinux`. Private capacity/RTC
pilots and the [corrected pointer-slot recheck](../idioms/component-switching.md#corrected-pointer-slot-rule-replay-2026-10-07)
provide restricted admission/execution evidence, not general per-CPU handling,
shared-state authority or admission in pipe callers. The recheck adds no fresh
paired execution or source closure.

[Default](../idioms/component-switching.md#declared-integer-defaults-migration-prerequisite-2026-10-07),
[rename](../idioms/component-switching.md#declared-retained-field-identity-through-renaming)
and [widening](../idioms/component-switching.md#declared-integer-widening-and-partial-reverse-projection)
migration pilots establish private representation prerequisites. Their native
guests run generated algorithms, not Linux subsystem oracles. Widening's reverse
projection can refuse a current value outside the old range; it is not
unconditional rollback. Live-root discovery, semantic cross-version migration,
concurrent publication and the compiled switching runtime remain obligations.
The host-only switching model assumes quiescence and supplies no KVM result.

The [candidate census](../../experiments/m2-busybox-set/MILESTONE.md) recommends
pipes with a **3,066-name** construction/lifecycle envelope, including assembly
dependencies; this is not an exact admitted closure. Resolve missing bodies,
[indirect targets](../../experiments/m2-busybox-set/CALL-TARGETS.md),
[assembly dependencies](../../experiments/m2-busybox-set/ASSEMBLY-CALLS.md),
caller contexts and complete layout users before claiming that milestone.
The [partition](../../experiments/m2-busybox-set/PARTITION.md) and
[copy/reference censuses](../idioms/component-switching.md#callback-declaration-spans-copied-through-memory)
still contain unresolved access and code-address holders. Counts of declarations
or ledger records do not establish complete live-reference retirement coverage.

For each executed experiment preserve real KVM output under `results/<run>/`,
compiler/verifier identities, raw rejections, source revisions, and the full
admitted call closure. Measure steady-state cost separately from compilation,
verification, quiescence, migration, and retirement. Check data preservation,
cross-version calls, stale effects, and failed-switch rollback under concurrent
load. These are proposed measurements; this research lane ran no KVM experiment.
