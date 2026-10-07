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
  rejected; the design's migration-generator theorem is an obligation. The
  update set includes transitive containing layouts and allocation/stride/copy
  constants, even where a function never names a changed field; a direct
  read/write census is insufficient ([switching analysis](../idioms/component-switching.md)).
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
contexts with justified telemetry authority; provenance and race diagnostics
require broader mechanisms.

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
x86-32 Linux security patches, with its common automatic case excluding persistent-state
semantic changes ([EuroSys 2009, §6](https://ksplice.oracle.com/doc/ksplice.pdf)).
K42 supported manual/lazy object conversion
([USENIX ATC 2007](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/)).
LUCOS changed Xen-Linux IRQ data and thirteen accessors using manual patches,
transfer functions and VMM write traps
([VEE 2006, §§4–5](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf)).
DynAMOS already resized live Linux pipefs through a manual handler; its prototype
lacked SMP support ([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
Ginseng supplied C updateability analysis and generated lazy transformers
([PLDI 2006](https://www.cl.cam.ac.uk/~pes20/group_papers/ginseng.pdf));
PROTEOS relocated typed allocations and interior pointers, with annotations for
integer-encoded pointers/unions and an event-loop update model
([ASPLOS 2013, §5](https://download.vusec.net/papers/asplos-2013.pdf)).
UpStare migrated active C frames, but lacked shared-memory/in-transit-data updates
and automatic semantic safety analysis
([USENIX ATC 2009, §§3–4](https://www.usenix.org/event/usenix09/tech/full_papers/makris/makris.pdf)).
Bento replaced Rust filesystems with filesystem-defined state transfer
([FAST 2021, §3.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
Linux livepatch adds per-object state in an address/id-indexed shadow hash table,
leaving parent layouts intact and synchronization to callers
([Linux 6.12 documentation, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/Documentation/livepatch/shadow-vars.rst)).
Its author-defined state identifiers/versions reject incompatible patches; callbacks
and state changes can make return to older code unsafe
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/livepatch/system-state.html)).
Livepatch checks sleeping stacks and switches tasks at kernel exits; a transition
can remain incomplete indefinitely. Fake signals are sent every **15 seconds** to
remaining blocking tasks. Administrative force permanently disables patch-module
removal because old frames may remain
([Linux 6.12 documentation, 2024, §3](https://docs.kernel.org/6.12/livepatch/livepatch.html)).
Automatically retiring an implementation while an operation remains blocked therefore
needs the proposed continuation protocol; publishing new entries alone is insufficient.
Adding state to running native Linux therefore has a precedent; the distinction is
automatic coordinated relayout and its admission/retirement contract.
Linux's Live Update Orchestrator (LUO) preserves selected file resources across
kexec using explicit preserve/freeze/retrieve handlers; freeze failure unfreezes
previously frozen resources and cancels the reboot
([Linux LUO documentation, accessed 2026-10-07](https://docs.kernel.org/core-api/liveupdate.html)).
Kexec HandOver uses a versioned serialization contract for preserved data,
but compatibility requires support for the same ABI version
([Linux KHO ABI documentation, 2026](https://docs.kernel.org/core-api/kho/abi.html)).
Its memfd handler preserves contents, size, position and supported seals; it
does not preserve `FD_CLOEXEC`, rejects hugetlb memfds, and documents an unstable API
([Linux memfd preservation documentation, 2026](https://docs.kernel.org/mm/memfd_preservation.html)).
Resource preservation across kernel versions is therefore a native Linux precedent;
it does not establish transparent continuation of arbitrary subsystem objects.
CO-RE already adapts BPF instruction offsets/immediates to target field/type/enum
information at load time
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/bpf/llvm_reloc.html)).
Offset adaptation alone does not establish live-object migration or an accessor-epoch
protocol; these are additional eBPFOS obligations.
BullFrog switches a PostgreSQL logical schema while migrating accessed rows lazily,
with exactly-once concurrency tracking. Added constraints can require synchronous
validation; pure lazy execution may discover invalid records only after publication
([SIGMOD 2021, §§2–3](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
Its §3.5 abort/recovery handling is described but marked unimplemented in the
prototype; do not treat the successful-run evaluation as failure-recovery evidence
([SIGMOD 2021, footnote 5](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
Logical switching with deferred physical conversion is therefore also a precedent;
kernel pointers, contexts and code retirement are additional obligations here.
The delta is the **combined automatic unchanged-Linux compilation, complete stock
admission, coordinated function/type evolution, preserved live state and effect
retirement inside the continuing kernel**. Function/data replacement alone is old.

**Needs.** Semantic migration rules with explicit preconditions, not just BTF field
matching; complete live-object/alias discovery and publication closure, including
all inlined owners, callbacks, parked continuations, cold objects and construction/free
races. Preserve pointer identity contracts, locks, references and operation progress.
A sleeping source operation can cross versions at typed restart points; do not
replay its committed prefix or claim that the entire syscall used one version.
In Linux 6.12, a pipe writer carries its advanced iterator and positive byte count
across waits; a pending signal returns that count when progress exists, rather than
`-ERESTARTSYS`. Loss of readers sends `SIGPIPE`, with `-EPIPE` only when no bytes
were written. A read can remove a zero-length buffer and wake writers before waiting
without returning bytes ([Linux 6.12 source, 2024, `pipe_write`/`pipe_read`](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c)).
Thus byte count alone is not the continuation state: preserve iterator position,
wait registration and owed notifications. An internal switch wakeup must not become
an application-visible interruption or an early short return.
Rollback before publication must preserve the old state; reverse updates after new
work require a new migration and may refuse out-of-range values. Lazy migration
additionally needs exactly-once conversion, compatible aliases and post-publication
failure handling. Infallible/non-sleepable accessors require reserved conversion
resources or an admitted nonallocating/non-sleeping conversion; the update must not
add an allocation error or sleep to their source contract. Keep required conversion
code/metadata until every remaining old representation can be handled, including
objects destroyed without ordinary access. Stock admission proves converter safety,
not abstract meaning.

External holders matter: pipe poll exports embedded wait-queue addresses retained
by epoll ([Linux 6.12 source, 2024: pipe](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/pipe.c),
[eventpoll](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/eventpoll.c)).
DMA buffers require device completion before streaming unmap; CPU quiescence is
insufficient ([Linux 6.12 DMA API guide, 2024](https://docs.kernel.org/6.12/core-api/dma-api-howto.html)).
Refuse unsupported roots or semantic transitions rather than weaken admission.

**Benefit.** Maintenance without losing descriptors, queued data or client progress.
LUCOS's IRQ update applied in **215,921 ns**, median of five OSDB trials on
3 GHz Pentium IV/Linux 2.6.10/Xen 2.0.5; its suite degradation was **<1% versus
Xen-Linux**, not native Linux or end-to-end preparation cost
([VEE 2006, §5.2](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf)).
Bento measured **about 15 ms** filesystem unavailability for provenance support
([FAST 2021, §5.4](https://www.usenix.org/system/files/fast21-miller.pdf)).
KUP preserved **32 GB** memcached state across Linux **3.17-rc7→4.1** with **3 s**
whole-kernel checkpoint/restart downtime
([USENIX ATC 2016](https://www.usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)).
DynAMOS's same-capacity pipe adaptation cost **3.23%**, with no reported benefit
from different pipe sizes ([EuroSys 2007, §5.5](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf)).
These establish opportunities and controls, not eBPFOS latency predictions.
BullFrog's 1.5-million-row TPC-C customer-table split took **about 80 s eagerly**
on PostgreSQL 11.0/eight-core 2.5 GHz i7/16 GB. Lazy throughput was unaffected at
**450 transactions/s**, but degraded at the saturated **700 transactions/s**;
without background work it did not finish within the experimental window
([SIGMOD 2021, §4.1](https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf)).
This supports measuring headroom and total conversion, not predicting kernel latency.

**Demonstration.** Inspect actual revisions spanning pipe wait-queue split
`0ddad21d3e99` ([Linux commit, 2020](https://git.zx2c4.com/wireguard-linux/commit/?id=0ddad21d3e99c743a3aa473121dc5561679e26bb)).
Admit the entire accessor/reference closure and justified generic migration.
Retain partially filled and untouched pipes, exported poll registrations, sleeping
readers and prefix-writing blocked writers. Switch, abort preparation and reverse
update after new work. Check bytes, progress, wakeups, aliases and concurrent close
against each revision's separate native oracle. Wake a retained reader only after
old storage/code retirement. With epoll configured/admitted, retain and delete a
watch across relocation. Measure preparation, pause, completion, peak memory and
unrelated-workload stalls separately. On the minimal kernel, keep the same BusyBox
processes and open descriptors throughout; restarting them and restoring selected
data tests a weaker handover claim. No LUO downtime estimate is assumed here.
Inject failure after a strict subset of objects
has migrated, then verify restored layouts/aliases and resumed old operations; failure
before any state mutation tests only preparation cleanup. Where shadow state can express
the selected change, compare a separately run native livepatch, including manual code,
lookup/storage cost and rollback behavior. A generated reorder is not a Linux-version
upgrade. A separate unchanged-layout control is `f6dd975583bd`, which changed
mergeability from ops identity to a flag; it needs semantic transfer and every
buffer producer/consumer ([Linux commit, 2020](https://github.com/torvalds/linux/commit/f6dd975583bd8ce088400648fd9819e4691c8958.patch)).

Hold a reader blocked on an empty pipe and a writer whose request exceeds capacity,
blocked after a positive prefix. Retire old code before supplying data/space; compare
received bytes, final byte count and completion timing with fixed-version controls.
On the minimal kernel, race real signal delivery and final-reader close with the
switch, using the selected revision's native behavior as oracle. Include the
zero-length-buffer cleanup case. Report wait duration and retirement time separately;
a switch that waits for the application to complete the operation does not demonstrate
retirement of blocked frames. The first closure driver needs admitted wait/scheduler
exports and observable continuation progress; simulated host waits do not suffice.

Use eager migration for the first milestone. Once a lazy conversion closure is
admitted, compare eager/lazy variants while varying population and touched fraction.
Keep cold pipes across publication, race first accesses, exhaust allocation resources,
and close untouched objects. Report publication pause, first-access tail latency,
remaining old objects, conversion work and retirement time/memory separately;
a short publication pause does not establish completed migration or zero downtime.

Later, test a configured DMA driver's complete closure with outstanding requests,
fixed hardware descriptors and a justified stop/drain/handoff; check exactly-once
completion and refuse active-buffer relocation without device safety. Another
later test is VMA rbtree/cache/list→Maple index evolution
([Linux patch series, 2022](https://lists.openwall.net/linux-kernel/2022/07/20/258)).
The rbtree-removal commit already maintained Maple in its parent, so choose revisions
before introduction and after the complete series
([Linux commit `524e00b36e8c`, 2022](https://git.zx2c4.com/linux-rng/commit/mm?id=524e00b36e8c547f5582eef3fb645a8d9fc5e3df)).
Rebuilding index topology requires a semantic rule beyond field copying. A helper
beside BusyBox should retain fragmented mappings, exercise faults/mmap/munmap/mprotect/fork,
and inject index-allocation failure; preserve mapping identity/content and compare
lookup/gap allocation with native behavior. Neither later test follows from pipe pilots.

## 2. Specialize kernel paths and data for one application

**Prior work and delta.** Synthesis generated object-specific routines and proposed
layer fusion ([Computing Systems 1(1), 1988](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf));
Synthetix used guarded invariants ([SOSP 1995](https://faculty.cc.gatech.edu/~calton/publications/6A-sosp-95.pdf));
Tempo partially evaluated OS code ([ACM TOCS 19(2), 2001](https://imagine.enpc.fr/~marletr/LaBRI/papers/TOCS01-McNamee-et-al.pdf)).
Linux TCP/IP already supported live application-constant specialization with manual
invariant handling ([LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
That prototype rejected certain `setsockopt` changes and used an application-supplied
send-size invariant. Applications requested/invoked specialized calls through a token
interface; unchanged application calls and normally valid option changes are stronger
requirements ([LCN 2004, §§II.B, III](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
L4Ka::Pistachio automated profile-guided field reordering in a source-to-source
kernel build, including symbolic-offset assembly; fixed-layout types were excluded
([MIKES 2007, §§I, III](https://os.itec.kit.edu/729.php)).
PacketMill reordered FastClick metadata and repaired accesses; field removal was
proposed, not implemented in that pass
([ASPLOS 2021, §3.2.2](https://packetmill.github.io/docs/packetmill-asplos21.pdf)).
Morpheus specialized and reverified native-hosted eBPF IR, including table layout,
size and lookup-algorithm selection. Control-plane changes use a program-entry guard;
mutable maps use lookup-site guards, with downstream constant propagation/dead-code
elimination suppressed because those guards do not protect the resulting changes
([ASPLOS 2022, §§4.3.4, 4.3.6, 5.1](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Runtime data-structure specialization itself is therefore also a precedent; the
proposed extension covers live Linux objects and every affected source-type accessor.
Xkernel tunes unchanged native Linux constants over dependent-work spans
([OSDI 2026, §§3–4](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf)).
Unikraft already composes application-specific OS images from selected libraries/APIs
([EuroSys 2021](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf)).
Linux already resizes a live pipe's descriptor ring with `F_SETPIPE_SZ`, copying
occupied descriptors and adjusting indices without changing their type layout
([Linux 6.12 source, 2024, `pipe_resize_ring`/`pipe_fcntl`](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/pipe.c)).
Capacity tuning and ring relocation therefore do not establish new layout specialization.
Linux's `splice`/`tee`/`vmsplice` interfaces already transfer pipe-backed data while
generally avoiding payload copies through reference-counted pages; `splice` avoids
kernel/userspace copying, but `SPLICE_F_MOVE` is only a hint and has been a no-op
since Linux 2.6.21 ([Linux man-pages 6.19, 2026](https://man7.org/linux/man-pages/man2/splice.2.html)).
Zero-copy transfer is therefore a native control, not a consequence of function fusion.
The stronger delta is **live admitted Linux implementation specialization, including
persistent layout/accessor evolution and retirement**, rather than constants alone.

**Needs.** Generic LLVM partial evaluation, elimination, fusion and relayout passes;
semantic validation, justified invariants and invalidation. Valid option/input changes
must invalidate specialization rather than become unsupported. Guards preserve
semantics; they do not substitute for static safety. A semantic fallback selects
another admitted compiled variant. A profile is not an invariant, and a guard check
does not freeze mutable shared state: preserve source synchronization and cover every
mutator/alias that can invalidate the assumption, including other applications.
Revalidate unguarded dependencies before publication if they change during preparation.
All users of a shared type change together. Removing a field requires proving it
unnecessary for every permitted future operation or reconstructing its state before
changing invariants; invalidation cannot
recover discarded information. Preserve authority provenance, faults/partial progress,
ordering and required copies. Fusion alone removes neither syscalls nor user copies.
Layout selection needs object alignment and CPU read/write-sharing profiles, not
field frequency alone. Linux documents lock/data false sharing and the memory/TLB
cost of padding; locality and cross-CPU sharing can favor different layouts
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/kernel-hacking/false-sharing.html)).
Exclude fixed user/device/storage representations. For example, io_uring returns
ring offsets and maps ring/SQE pages; recompiling kernel accessors does not update
existing userspace offsets or mutable-input ordering
([Linux 6.12 source, 2024: setup/protocol](https://raw.githubusercontent.com/torvalds/linux/v6.12/io_uring/io_uring.c),
[mapping](https://raw.githubusercontent.com/torvalds/linux/v6.12/io_uring/memmap.c)).

**Benefit.** Less executed work or footprint. The Linux TCP/IP prototype reported
**about 13% UDP throughput improvement** for “1Kb” packets, **up to 20× smaller
specialized code**, and **285 ms warm/685 ms cold preparation** on Linux 2.4.20/
700 MHz Pentium III ([LCN 2004, §IV](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
Pistachio's reordered thread object reduced destination-object cache lines **3→2**
and cut IPC fastpath cost by **21–25 cycles** on a 450 MHz Pentium III/32-byte cache-line
pingpong test. The test flushed data caches with `WBINVD` at IPC entry; it is not
a warm-cache application speedup or a live-update result
([MIKES 2007, §V](https://os.itec.kit.edu/729.php)).
Linux's `page_counter` field reorder changed `malloc1` per-process operations
**+8.9% at half-thread load/−0.1% at full-thread load** on a 2-socket/48-core/
96-thread machine against 5.11-rc1
([Linux commit `802f1d522d5f`, 2021](https://github.com/torvalds/linux/commit/802f1d522d5f.patch)).
PacketMill gained **up to 6.8%** router throughput from LTO plus reordering, with
reordering contributing one third, on a single-core 3 GHz Xeon Gold 6140/DPDK
campus-trace test ([ASPLOS 2021, §4.1](https://packetmill.github.io/docs/packetmill-asplos21.pdf)).
Xkernel's RocksDB multiread-random case gained **1.2×** by tuning request count
32→1 on a 32 GB dataset/io_uring Direct I/O/NVMe
([OSDI 2026, §2.1](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf)).
These do not predict live-layout gains. Avoid attributing pushdown savings to internal
fusion: Userspace Bypass translated app instructions between syscalls and improved
Redis GET **4.4–10.8% for 1 B–4 KiB**, but lost **3.7% at 16 KiB** in its KPTI VM
([OSDI 2023, §§3–4, 6.2](https://www.usenix.org/system/files/osdi23-zhou-zhe.pdf)).

**Demonstration.** Specialize a justified 4 KiB pipe path, mixing other sizes, valid
capacity/option changes, copy faults, competing writers and interrupted waits.
Preserve Linux's **4,096-byte PIPE_BUF atomicity**
([Linux man-pages, accessed 2026](https://man7.org/linux/man-pages/man7/pipe.7.html)).
Separate constant-only, feature-removal, fusion and relayout variants. Compare fixed
generic, fixed optimized and live-switched eBPF execution with matched native minimal
Kconfig, mitigation/privilege, constants, LTO and pooled PGO. Hold application work and
syscall interface constant. Report allocated bytes/cache traffic, not just struct size;
measure another application's cost under the shared layout. Exercise a cold operation
needing a removed field. Charge compilation/admission/migration/invalidation over app
lifetime and sweep phase lengths; report negative net gains.
Delay specialization preparation while a second holder changes a pipe's capacity or
options through admitted exports. Require unguarded candidates with invalidated
assumptions to be discarded or rebuilt before publication; verify ordinary operations
against the native oracle. Include
rapidly alternating phases and report rejected work and generic-execution time;
phase-change overhead belongs in the net benefit, even when each fixed variant is faster.
For relayout, compare same-CPU and cross-CPU producer/consumer placement, competing
pipes and warm/cold working sets. Report cache-line transfers and actual allocated
memory; padding that improves throughput can increase footprint. Use fixed native
builds with each layout as controls for the live eBPF transition.

Include a native `F_SETPIPE_SZ` control with matched actual capacity, write sizes and
resource limits; distinguish ring descriptors, payload pages and changed type layouts.
Exercise wrapped occupied rings, shrink refusal and allocation failure. The API may
round requests upward and reports the actual capacity; shrinking below occupied space returns
`EBUSY` ([Linux man-pages 6.19, accessed 2026](https://man7.org/linux/man-pages/man2/F_GETPIPE_SZ.2const.html)).
For a supported internal descriptor relayout that changes extent, exercise array
indexing, allocation and bulk copying on an occupied wrapped ring. Deliberately omit
a size/stride-only user or a containing-layout user from the proposed update and
require refusal before publication. Updating named-field readers alone must not pass.

On the minimal kernel, retain a helper's mapped io_uring queue across an internal-only
relayout, delayed consume, wraparound and mutable SQEs. Refuse exposed-offset changes
while ordinary operations continue. That needs io_uring's full closure and is additional
to the pipe milestone.

For an application-facing result on the minimal kernel, keep the same BusyBox binary
and enabled applets in native, fixed-eBPF and live-switched runs. In BusyBox 1.36.1,
plain `cat` uses `bb_copyfd_eof`; with `FEATURE_USE_SENDFILE` it tries `sendfile` and
falls back to read/write on failure. Its default copy buffer is **4 KiB**, which does
not imply every request has that size
([BusyBox source, 2023: caller](https://github.com/mirror/busybox/blob/1_36_1/libbb/bb_cat.c),
[copy loop](https://github.com/mirror/busybox/blob/1_36_1/libbb/copyfd.c),
[configuration](https://github.com/mirror/busybox/blob/1_36_1/libbb/Config.src)).
BusyBox's `tee` applet reads into userspace and writes each output; it does not call
Linux `tee(2)` ([BusyBox 1.36.1 source, 2023](https://github.com/mirror/busybox/blob/1_36_1/coreutils/tee.c)).
Exercise `cat input | cat | wc -c` and, with file operations admitted,
`cat input | tee copy | wc -c`; check counts, copied bytes and applet statuses.
Sweep small/large inputs, slow consumers and competing pipelines. Record actual
transfer APIs, request sizes and short returns; hold sendfile/copy-buffer configuration
fixed within each comparison. A separate splice-based helper is a native transfer-API
control, not the unchanged-BusyBox result. Report total application time and CPU,
pipe-path contribution and net lifetime cost; a kernel microbenchmark gain need not
improve a pipeline limited by userspace processing or downstream I/O.

## 3. Temporary kernel capabilities with complete teardown (added)

**Prior work and delta.** VINO paired accessor/undo operations per transaction
([OSDI 1996](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm));
Nooks tracked resources ([SOSP 2003](https://nooks.cs.washington.edu/nooks-sosp.pdf));
SafeDrive used compensation wrappers ([OSDI 2006](https://www.usenix.org/event/osdi06/tech/full_papers/zhou/zhou.pdf)).
Devres manages device resources ([Linux documentation, accessed 2026](https://docs.kernel.org/driver-api/driver-model/devres.html));
BPF links own supported attachments ([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/syscall.c)).
Linux livepatch pairs optional patch/unpatch resource callbacks, supplied by authors
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/livepatch/callbacks.html)).
Linux already provides terminal timer shutdown that prevents rearming and work-item
disabling that prevents queueing while disabled
([Linux 6.12 source, 2024: `timer_shutdown_sync`](https://github.com/torvalds/linux/blob/v6.12/kernel/time/timer.c),
[`disable_work_sync`](https://github.com/torvalds/linux/blob/v6.12/kernel/workqueue.c)).
Cordis formalizes revertible effects/dependencies, with inverse correctness and
commutativity obligations ([arXiv preprint, 2026, §§5–6](https://arxiv.org/pdf/2608.25512)).
The delta is **automatic discovery and version-lifetime rebinding/removal of persistent
Linux effects after successful calls**, not undo logging or managed resources alone.

**Needs.** Complete registrations, code/payload references, inverses or justified
handoffs, producer shutdown and dependency-aware drain. Preserve application-owned
resources and owed work; do not release twice or undo committed I/O. Execution
quiescence, reader quiescence and callback completion differ: `synchronize_rcu()`
does not drain queued callbacks; `rcu_barrier()` does, but need not wait a grace
period when none are queued. SRCU needs the matching instance/barrier
([Linux 6.12 RCU documentation, 2024](https://docs.kernel.org/6.12/RCU/rcubarrier.html)).
Include unlinked objects awaiting destruction and callbacks that enqueue more work.
Drain before payload relayout or establish compatible code/payload handoff.
`flush_work()` covers the last queueing instance; `cancel_work_sync()` requires no
racing enqueues for its idle-on-return guarantee. Ordinary timer deletion does not
prevent concurrent rearming
([Linux 6.12 source, 2024: workqueue contracts](https://github.com/torvalds/linux/blob/v6.12/kernel/workqueue.c),
[timer contracts](https://github.com/torvalds/linux/blob/v6.12/kernel/time/timer.c)).
Break producer cycles before draining; a list of paired APIs or reverse creation order
does not establish complete retirement. Terminal teardown and reversible replacement
need different protocols: canceled owed work must survive handoff, and abort must
restore the old version's ability to queue/arm work.

**Benefit.** Temporary features without stale callbacks or leaked resources. VINO's
four small grafts aborted in **36–50 µs** on 120 MHz Pentium, with **10–20 ms**
resource-hoarding timeout: invocation recovery, not version retirement
([OSDI 1996, §4, Table 7](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm)).
Devres bookkeeping is **16/24 bytes on 32/64-bit**, debugging disabled
([Linux documentation, accessed 2026, §5](https://docs.kernel.org/driver-api/driver-model/devres.html)).
Neither is a ledger estimate. System-wide callback barriers can delay local retirement
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/RCU/rcubarrier.html)).
Measure publication pause, deferred drain and retained memory separately.

**Demonstration.** Preserve pipe fasync subscriptions through notification, close,
replacement and abort; they are application subscriptions, not independent version-owned
registrations ([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c)).
For a real version-owned effect, finish the creating call before replacement, hand
owed work to the replacement, and drain final removal; check allocation/reference
balance and absence of retired targets. On the minimal kernel with dcache/reclamation
admitted, exercise pending `__d_free`/`__d_free_external` from BusyBox create/remove,
including long names ([Linux 6.12 source, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/dcache.c)).
Verify callbacks are actually queued before switching, exactly-once destruction and
abort with cleanup still owed. Later, with the complete timer/work closure admitted,
retain a version-owned timer that schedules work which rearms that timer; Linux documents
this cycle as requiring shutdown before workqueue destruction
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/time/timer.c)).
Race rearming against removal, and abort after producers were disabled; verify final
removal leaves no future target, while abort/replacement preserves owed completions.
Compare with separately run native cleanup under the same producer races.
Without genuine version effects, keep this within the
update protocol rather than headline a separate capability.

## 4. Static least write privilege per function

**Prior work and delta.** PCC admitted hand-written filters without runtime checks
([OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking)).
TCP BPF already enforces an interface field whitelist, including the congestion-control
private area; this policy belongs to the TCP program interface, rather than being
inferred separately for each original Linux function
([Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/bpf_tcp_ca.c)).
WIT inferred writable objects but used field-insensitive analysis/runtime checks
([IEEE S&P 2008](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf));
LXFI enforced annotated object write/call capabilities and API integrity
([SOSP 2011](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf));
KSplit derived shared-field interfaces with manual ambiguity handling
([OSDI 2022](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf)).
BULKHEAD provides native Linux page-granular PKS isolation
([NDSS 2025](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
The delta is **fixed original-function source field authority, automatically derived
and enforced by stock admission**, independent of component grouping.

**Needs.** A verifier-recognizable permission representation for live aliased objects;
write-set/BTF annotations alone enforce nothing. The general representation remains
open in [kernel-writes.md](../idioms/kernel-writes.md). Prevent replacements from
self-granting fields; preserve original-function provenance through inlining/fusion.
Static BPF subprogram calls copy the caller's argument register states into the callee
([Linux 6.12 verifier source, 2024, `check_func_call`/`set_callee_state`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/verifier.c)).
Therefore a subprogram boundary alone does not establish narrower field authority.
Private fixture admission likewise does not establish rights over shared live objects.
Handle packed/union/RMW accesses at actual store granularity. Direct-store confinement
does not bound writes requested through callees; typed calls do not establish
object-specific delegation or permitted-value correctness. Report these claims separately.

**Benefit.** Restrict writes without dynamic permission tests; “near-zero” remains
unmeasured incremental enforcement cost. WIT's nine SPEC CPU2000 cases cost
**10% mean/25% maximum** on Windows/Phoenix
([IEEE S&P 2008, §7.1](https://conferences.computer.org/sp/pdfs/sp/2008/3168A263.pdf)).
LXFI's Linux 2.6.36/i3-550 e1000 test changed 16 KiB TCP transmit **836→828 Mbit/s**
but CPU **13→48%**; 64-byte UDP transmit lost **35% throughput**
([SOSP 2011, §8.3, Figure 12](https://pdos.csail.mit.edu/papers/lxfi%3Asosp11.pdf)).
BULKHEAD averaged **2.44% Phoronix overhead**, 160 compartmentalized modules but
**18.46 active compartments on average**, on Linux 6.1/i7-12700H
([NDSS 2025, §VII-B](https://www.ndss-symposium.org/wp-content/uploads/2025-s328-paper.pdf)).
Different scopes supply no static field-enforcement prediction.

**Demonstration.** Give two original pipe functions disjoint permitted fields in one
live allocation. Mutate A to store to B's field, which B must still legitimately write;
test aliases, bounded bulk writes, static subprogram calls, and inlining/regrouping.
Require stock-verifier rejection of A under its fixed contract; OOB rejection,
making the whole allocation read-only, or compiler refusal is insufficient.
Keep permitted controls and legal-but-wrong values to expose the semantic limit.
Test callee-mediated mutations separately with interface rights. Compare field
contracts with component unions; isolate added instructions/cycles, memory and admission
cost from BPF lowering/spills and switching. No dynamic checks does not prove zero cost.

## 5. Per-application debloating: load only needed functions

**Prior work and delta.** Piece-wise compilation/loading pruned library dependencies
([USENIX Security 2018](https://www.usenix.org/system/files/conference/usenixsecurity18/sec18-quach.pdf)).
Kernel tailoring rebuilt reduced Kconfig selections from traces/dependencies
([NDSS 2013](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
FACE-CHANGE dynamically loaded per-application native kernel views, recovering
unprofiled functions from the full view on execution traps
([DSN 2014, §III](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
KRAZOR restricted native functions per process security context through Kprobes;
hot functions remained unrestricted and violations logged or caused an oops
([DIMVA 2014, §4](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-dimva14.pdf)).
KASR revoked unused kernel code pages' execute permissions and activated used pages
by execution phase from a trusted hypervisor; it retained the code in memory
([RAID 2018, §§2–4](https://arxiv.org/pdf/1802.07062)).
SHARD specialized application/syscall views with a resident CFI-hardened fallback
([USENIX Security 2021](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
Hacksaw deleted modules and patched built-in bodies, retaining address-taken functions
([CCS 2023](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/07/hacksaw-ccs23.pdf)).
The delta is **loading/retiring complete statically admitted Linux implementation
closures with state/effect lifetimes**, not demand loading or application restriction.

**Needs.** Conservative reachability under supported applets/options/inputs/devices,
including interrupts, cleanup and cold errors. Every published entry retains all
reachable admitted callees; arbitrary on-demand callee eviction is another mechanism.
Trace coverage is not request completeness. Drain async roots before text reclamation.
Distinguish global physical removal from tenant reachability restrictions; another
application's globally callable text defeats private exposure claims.
Account for stock JIT allocation granularity: Linux 6.12 packs images into 64-byte
chunks and frees a pack's backing memory only when its allocation bitmap becomes
empty. Freeing one packed image can therefore create reusable space without returning
physical pages ([Linux 6.12 source, 2024, `bpf_prog_pack_alloc`/`bpf_prog_pack_free`](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/core.c)).
Use the stock allocator; no custom code cache or post-JIT compaction is needed for
this measurement.

**Benefit.** Lower resident text or exposure, measured separately. Tailoring reduced
`vmlinux` file size **56% LAMP/52% NFS**, with similar HTTPERF/BONNIE++ performance,
on Ubuntu 12.04/Linux 3.2.0-26
([NDSS 2013, §IV, Table I](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf)).
FACE-CHANGE cost **5–7% in UnixBench**, mainly pipe context switching, in a
2 GB Linux 2.6.32 i386 guest on an i7-3.10 GHz/8 GB host; this measures view
switching overhead, not verified-code replacement or reclaimed global text
([DSN 2014, §IV-B](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf)).
KRAZOR reported roughly **30–80% attack-surface reduction** across four server
processes/groupings on Linux 2.6.32-131; five-run LMBENCH averages included **0.8%
open/close, 14% fork/exec, 75% file-create overhead** on Xeon E5440
([DIMVA 2014, §5](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-dimva14.pdf)).
KASR reduced executable pages **2,227→808 (64%)** for SPECint, not resident memory.
Its SPECint overhead was **0.23% mean/1.47% maximum**, and httperf **0.90% mean/1.94%
maximum**, relative to unmodified Xen 4.8.2. The Linux 4.4.0-87 guest had four vCPUs
and 4 GB on an eight-core Xeon E5620/2.40 GHz host
([RAID 2018, §6, Table 1](https://arxiv.org/pdf/1802.07062)).
SHARD's **181× average exposed-code reduction** excluded hardened fallback code;
views/tables occupied **78.4–82 MB**, including 8 MB unrestricted text
([USENIX Security 2021, §§9–10](https://www.usenix.org/system/files/sec21-abubakar.pdf)).
None measures eBPFOS freed runtime pages.

**Demonstration.** On the minimal kernel load the conservative union for chosen BusyBox
applets and system services; prepare/admit a new entry before publication. Fail or delay
preparation while existing pipelines continue. Exercise untrained allocation failures
inside an already published entry using retained error/cleanup callees. Remove one
variant while another retains shared callees. Report reachable/retained/resident code,
JIT/BTF/ledger memory, physical pages freed and old/new peak overlap against a matched
native trimmed configuration. Removing execute permission is not freeing memory. The
first pipe closure can test retirement, not whole-kernel savings.
Keep another admitted image in the same JIT pack while retiring a variant; then retire
the remaining image after its users drain. Report retired image bytes, reusable chunks
and released pack backing memory separately, including allocation order and surviving
images. Fewer reachable source functions alone establishes none of these savings.

## 6. Different subsystem versions per container or tenant

**Prior work and delta.** K42 selected/replaced per-resource implementations
([USENIX ATC 2005](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)).
Linux already selects TCP congestion-control implementations per socket and network
namespace. Changing a socket's algorithm clears its private congestion-control state;
updating the registry replaces the listed implementation, rather than migrating every
existing socket
([Linux 6.12 source, 2024, `tcp_set_default_congestion_control`/`tcp_reinit_congestion_control`/`tcp_update_congestion_control`](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/tcp_cong.c)).
Linux livepatch permits old/new code during a per-task transition that converges to one
patch state; this is not persistent independent tenant versioning
([Linux 6.12 documentation, 2024, §3](https://docs.kernel.org/6.12/livepatch/livepatch.html)).
Graphene supplied cooperating per-process Linux library OS instances, coordinating
shared POSIX abstractions with RPC; its prototype lacked shared post-fork seek cursors
and inter-instance shared memory
([EuroSys 2014, §§2, 4.2](https://www.chiachetsai.com/files/eurosys14.pdf)).
MultiK masked unneeded text while sharing unchanged kernel data and retaining the
original text's virtual-address layout for shared function pointers
([arXiv preprint, 2019, §3.2](https://arxiv.org/pdf/1903.06889)).
vKernel supplied selected private container code/data in dynamically loadable and
updatable Rust modules while sharing the remainder with the host
([IEEE Transactions on Computers 73(7), 2024, §§I, III](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF supplies tenant-specific native-hosted eBPF dispatch/state, propagating namespace
sets through block-request split/merge attribution
([OSDI 2026, §§4–5](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
The delta is **independently admitted unchanged-Linux closures with compatible shared
contracts and retirement**. Incompatible simultaneous layouts of one type per tenant
are outside the present design; code compatibility also requires shared field meaning.
Private/customized code alone therefore establishes neither a new per-tenant capability
nor independent Linux-release subsystem versions; the latter requires actual revisions
and demonstrated shared-contract compatibility.

**Needs.** Bind retained objects and callbacks, not just current tasks; coordinate
shared direct callees and preserve source ops identity/accounting. Queued SCM_RIGHTS
messages retain files outside process fd tables, and MSG_PEEK duplicates references
without consuming the message
([Linux 6.12 source, 2024: SCM](https://raw.githubusercontent.com/torvalds/linux/v6.12/net/core/scm.c),
[UNIX sockets](https://raw.githubusercontent.com/torvalds/linux/v6.12/net/unix/af_unix.c)).
Creator exit cannot authorize retirement or cancellation of a valid app-owned transfer.
Splice/tee also carry buffer ops and extra references into another pipe
([Linux 6.12 source, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/fs/splice.c)).
Multi-object operations need a compatible whole-call closure; refuse unsupported updates
rather than break valid transfers. Tenant confidentiality/instance isolation is separate.
A canary is not a fault domain: permitted writes and shared callees may affect other
cohorts. Define object attribution and shared-state compatibility before promising
limited regression exposure.

**Benefit.** Canary updates and different compatible implementations on one host.
K42 updated **100 dummy objects in 20 ms** on four 1.2 GHz POWER4+ processors
([USENIX ATC 2005, §5.1](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)).
Graphene's LMbench 2.5 `fork+exit` took **490 µs with reference monitoring**, versus
**67 µs native**, on a four-core 3.40 GHz Core i7/4 GB, Ubuntu 12.04/Linux 3.5 host
([EuroSys 2014, §6, Table 6](https://www.chiachetsai.com/files/eurosys14.pdf)).
This process-creation result supplies no eBPFOS routing-cost estimate.
MultiK needed **about 8 MB per customized kernel**
([arXiv preprint, 2019, §6.4.1](https://arxiv.org/pdf/1903.06889)).
vKernel's default-profile instance build took **about 2.5 s offline**, excluded from
its Alpine startup measurement, which included loading a prebuilt instance. Evaluation
used Linux 6.0-rc7 on a dual-Xeon 2.30 GHz/128 GB server
([IEEE Transactions on Computers 73(7), 2024, §V-A](https://www.researchgate.net/publication/379678807_vKernel_Enhancing_Container_Isolation_via_Private_Code_and_Data)).
vBPF reported **up to 3.9× lower lmbench latency/29% higher PostgreSQL throughput**
by bypassing another tenant's sysdig: interference reduction, not subsystem optimization
([OSDI 2026, §6](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf)).
No density or routing-cost prediction follows; charge compilation/admission as well
as publication when measuring a new tenant's time to use its variant.

**Demonstration.** Bind two admitted pipe cohorts to compatible variants; update one,
retaining preexisting/new objects, shared pipes, sleeps and creator-exit references.
Transfer whole/partial buffers with splice/tee, close source first, and check destination
release compatibility and page balance. On the minimal kernel use BusyBox groups with
dup/fork and a helper for SCM_RIGHTS after full UNIX/SCM admission. Queue a pipe fd,
exit sender before receive, then exercise retirement; repeat with a retained MSG_PEEK
alias and with receiving-socket close before delivery. Compare object binding, bytes,
EOF and final release with native behavior; measure retirement delay/memory separately
from pause. Use actual Linux revisions for the version claim. Cohorts alone are not
container isolation, and compatible code variants do not establish divergent layouts.
After the candidate commits work, switch back while preserving those completed bytes
and live references; restoring a pre-canary snapshot would discard valid application work.
Measure unaffected-cohort errors/tail latency as well as candidate performance. Later,
with regular-file support admitted, check shared post-fork/dup seek cursors against native
Linux; passing isolated per-process tests does not establish shared Linux semantics.

## 7. Live component regrouping without changing authority (added)

**Prior work and delta.** Knit composed/flattened configured components
([OSDI 2000](https://www.usenix.org/legacy/events/osdi2000/full_papers/reid/reid_html/));
Click generated direct calls and supplied combined elements
([ASPLOS 2002](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
Click also hot-swapped configurations after successful initialization, transferring
queued packets/state for element classes that explicitly supported it; initialization
failure left the old router running
([ACM TOCS 18(3), 2000, §2.6](https://pdos.csail.mit.edu/papers/click:tocs00/paper.pdf)).
The delta is **live regrouping/relinking of unchanged-Linux functions while retaining
fixed function/type authority, state and the retirement contract**. Live graph changes
and state-preserving modular reconfiguration already have precedents.

**Needs.** Standard LLVM rebuild/linking plus coordinated replacement of every
containing inlined owner and affected direct caller. Grouping cannot grant the union
of members' rights to each original function. Preserve semantic/source provenance.
A regrouped entry needs its complete closure admitted; nominal membership is insufficient.
Preserve each original function's authority through inlining, rather than assigning
the resulting body every member's rights. Rebind persistent effects to their semantic
owners across merge/split. A smaller named group does not necessarily produce a smaller
update: direct callers and duplicated/inlined bodies can expand the replacement set.

**Benefit.** Recover hot-edge inlining or reduce future replacement scope. Click's
combined-element, fast-classifier and devirtualization optimizations together reduced
forwarding-path cost **1,657→1,101 ns** (34%), excluding device costs, on 700 MHz
Pentium III/Linux 2.2.16 with 64-byte UDP packets. Optimizations overlapped; their
individual improvements cannot be added
([ASPLOS 2002, §§8.1–8.2](https://read.seas.harvard.edu/~kohler/pubs/click-asplos02.pdf)).
This is a combined optimization result, not a regrouping-only gain or update latency.
Click reported **<100 ms** to hot-install a 50-element configuration on 700 MHz
Pentium III; installation cost is not a measured packet-processing pause
([ACM TOCS 18(3), 2000, §2.8](https://pdos.csail.mit.edu/papers/click:tocs00/paper.pdf)).

**Demonstration.** Merge/split the complete pipe closure under retained data and
waits, keeping authority unchanged. Compare matched native LTO, fixed partition and
live regrouping; inspect actual inlining/call edges, cycles, text and recompilation/pause.
Attempt the same unauthorized store before/after regrouping. Report original source
functions and JIT bodies separately. After each partition, replace one helper while
other entries still share or inline it; check that every affected body is updated and
drained. Measure rebuilt/admitted functions, text overlap and retirement separately
from nominal group count. Abort a failed regrouping while preserving queued bytes and
owed notifications. No observed gain is a valid result.

## 8. Instrumented variants of any function on demand

**Prior work and delta.** KernInst inserted running Solaris instrumentation
([OSDI 1999](https://www.usenix.org/legacy/events/osdi99/full_papers/tamches/tamches_html/tamches.html));
DTrace's probe framework was nonblocking, separated tracing-variable/buffer writes
from arbitrary kernel-state writes, and counted records dropped for insufficient space
([USENIX ATC 2004, §§3.1–3.3](https://www.usenix.org/legacy/events/usenix04/tech/general/full_papers/cantrill/cantrill.pdf)).
Split Kernel selected hardened kernel functions per process
([CCS 2014](https://research.ibm.com/publications/a-tale-of-two-kernels-towards-ending-kernel-hardening-wars-with-split-kernel));
PartiSan mixed instrumented/uninstrumented variants
([RAID 2018](https://people.cs.kuleuven.be/~stijn.volckaert/papers/2018_RAID_PartiSan.pdf)).
KMSAN tracks initialization with shadow bytes and origins, propagating metadata
through calls and copies. Its documentation warns that uninstrumented functions can
supply incorrect stack/parameter metadata and cause false positives
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/dev-tools/kmsan.html)).
The delta is **admitted Linux implementation variants under the same field/type and
state/effect-retirement contract**. On-demand tracing and hardening are old capabilities.

**Needs.** Generic admitted instrumentation and context-valid telemetry exports,
including all sites needed by the diagnostic. Preserve original function authority:
inserted global counters cannot grant themselves new field rights. Diagnostic storage
needs separately admitted exports with justified call rights, or another supported
static permission representation. Include every telemetry callee in the admitted
closure and prevent recursive instrumentation of its dependencies. Bounded buffers
need an explicit overflow policy that preserves kernel-operation semantics; telemetry
must not introduce sleeping into non-sleepable contexts. Race/provenance claims need histories and
metadata beyond branch recording, including allocation, copy and release paths.
For pre-existing objects, initialize metadata from established invariants or explicitly
report unavailable history; current payload bytes cannot reconstruct their origins.
Shared metadata must remain valid until its last consumer finishes, including accesses
after recording stops. Full NMI/IRQ coverage cannot follow from task-only admission.

**Benefit.** Observe internal behavior without restarting workloads. KCSAN documents
**5.0× boot slowdown**, **2.8× from its fast path alone**, with eight CPUs
([Linux 6.12 documentation, 2024](https://www.kernel.org/doc/html/v6.12/dev-tools/kcsan.html)).
KFENCE's default pool is **2 MiB/255 objects with 4 KiB pages**, sampled rather than
complete coverage; guarding is selected on allocation, so enabling sampling does not
retroactively guard old objects
([Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/dev-tools/kfence.html)).
These are diagnostic-specific costs, not bounded telemetry or eBPFOS predictions.
DTrace's FBT reported **over 25,000 entry/return probes** even on its smallest
systems: broad function coverage is already a precedent, not a performance estimate
([USENIX ATC 2004, §4.1](https://www.usenix.org/legacy/events/usenix04/tech/general/full_papers/cantrill/cantrill.pdf)).

**Demonstration.** Switch the complete pipe closure to branch/occupancy recording and
retire under load. Compare ordinary, recording-disabled, enabled and retired execution;
report events/drops, semantic differences, cycles and reclaimed metadata. Retain a consumer
holding buffered events through retirement. Unauthorized writes must still be rejected.
Pause the consumer until the recording buffer fills, then confirm declared drop counts,
pipeline progress and unchanged bytes/errors. Refuse publication if a telemetry callee
is unadmitted; verify fixed original-field rejection still holds with recording enabled.
For history-dependent diagnostics distinguish known postactivation from unavailable earlier
history. Keep one pipe from before activation and create another afterwards; both may
yield occupancy observations, but only recorded creations have an observed allocation
history. Stop recording before closing the pipes and retain queued events through close;
test address reuse without attributing an old event to a new object. Report observed
lifetime coverage, metadata retained after code retirement and missing history separately.
Race tests need all conflicting accessors. No report is not race freedom.

## 9. Profile-guided re-optimization while code runs

**Prior work and delta.** KernInst profiled/repositioned/replaced running Solaris TCP
([Workshop on Binary Translation 2001](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus optimized/reverified running BPF IR
([ASPLOS 2022](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
Linux AutoFDO samples then rebuilds; enabling it without a supplied profile changes
DWARF but not runtime performance
([Linux documentation, accessed 2026](https://docs.kernel.org/dev-tools/autofdo.html)).
BOLT optimizes linked vmlinux and repackages the boot image
([LLVM documentation, accessed 2026](https://github.com/llvm/llvm-project/blob/main/bolt/docs/OptimizingLinux.md)).
The delta is **complete compiled Linux closures with fixed authority and live retirement**,
not online optimization itself. This should not define the paper.

**Needs.** Version-correct profiles/IR, standard LLVM passes and stock verifier/JIT;
no custom JIT/cache. Attribute samples before retired PCs are reused. Establish KVM
hardware sampling or use admitted counters and charge their cost. Likelihood cannot
justify unsafe assumptions. Inspect emitted code, discard stale candidates and charge
profiling/preparation/interference/coexistence, even on background cores.
LLVM branch weights are optimization metadata
([LLVM 18.1 documentation, 2024](https://releases.llvm.org/18.1.1/docs/BranchWeightMetadata.html));
the x86 BPF JIT computes native offsets and converges instruction sizes across passes
([Linux 6.12 source, 2024, `do_jit`/`bpf_int_jit_compile`](https://raw.githubusercontent.com/torvalds/linux/v6.12/arch/x86/net/bpf_jit_comp.c)).
Consequently, annotations alone do not establish the intended native layout or gain.
Distinguish compiler inlining/block placement from placement of separate JIT images;
neither nominal component grouping nor fewer BPF instructions proves hot-code locality.
Use the stock compiler/JIT route; BOLT remains a native baseline, not permission to
rewrite admitted bytecode or JIT output.

**Benefit.** Adapt to changing phases. KernInst's Web-client time fell **36→33.6 s**
([WBT 2001, §6](https://research.ac.upc.edu/pact01/wbt/tamches.pdf)).
Morpheus Katran preparation took **569 ms analysis/map work +151 ms codegen +6.1 ms
injection**; low-locality NAT lost **about 6% throughput** through invalidation
([ASPLOS 2022, §§6.3, 6.5](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)).
One Profile Fits All measured **8.02% pooled/10.03% app-specific average speedup**
on eight apps/Linux 5.11/LLVM 13, without live publication
([ACM SIGOPS OSR 56(1), 2022](https://meugur.github.io/files/one-profile-fits-all-osr-22.pdf)).
A pooled native baseline can capture much of the available benefit.

**Demonstration.** Alternate pipe workload phases, profile/rebuild/switch without
layout change. Compare generic, pooled offline PGO, app-specific offline PGO and online
PGO, plus collection-only and unchanged-code replacement. Sweep phases shorter/longer
than preparation; report discarded variants, total workload time, tail latency, background
CPU, emitted layout, text and break-even. Repeat via BusyBox on the minimal kernel and
separate native PGO/BOLT boots. A fast hot loop excluding preparation is insufficient.
For matched generic/profiled builds, inspect IR transformations, BPF and final native
branches/calls/spills. Report optimized candidates refused by stock admission and continue
the admitted generic variant; unchanged verifier limits are part of this comparison.

## 10. Live kernel data-layout diversification (added)

**Prior work and delta.** MINIX-based variants permuted fields and migrated live
OS-process state ([USENIX Security 2012](https://www.usenix.org/system/files/conference/usenixsecurity12/sec12-final181.pdf)).
SALADS independently randomized selected Linux object layouts through instrumented
accesses ([ESORICS 2015](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf));
SALADSPlus changed protected-type selection at runtime
([Cybersecurity 1(3), 2018](https://link.springer.com/article/10.1186/s42400-018-0003-x)).
The delta is **stock-admitted regenerated accessors and coordinated state/effect epochs**.
One shared layout offers less instance diversity than SALADS; this is a migration use.

**Needs.** Generic relayout, complete aliases/accessors and semantic field/authority
preservation. Exclude fixed ABIs and unsupported raw-offset dependencies. Shared types
change globally. State the residual threat model; authorized logical corruption persists.

**Benefit.** Refresh representation without lost state. SALADS's selected 23 structures
at access threshold 5 incurred **6.7–28.8% lmbench overhead, 16.7% average**, and
**8.6% average extra boot memory over three boots**
([ESORICS 2015, §4](https://www.cs.purdue.edu/homes/dxu/pubs/ESORICS15.pdf)).
Fixed offsets within epochs could reduce access cost; no eBPFOS cost or prevention rate
is established.

**Demonstration.** Periodically reorder admitted internal pipe fields under live data,
poll and waits. Compare unchanged, one-time and repeated relayout with native abstract
state; measure access cost, preparation, pause and peak memory. Refuse unsupported
layout-dependent accesses. This demonstrates a mechanism, not universal relocation or
security effectiveness.

## 11. Function-granular fault containment and micro-reboot

**Prior work and delta.** Nooks/shadow drivers isolated/reconstructed Linux extensions
([SOSP 2003](https://nooks.cs.washington.edu/nooks-sosp.pdf),
[OSDI 2004](https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html)).
Microreboot used surviving state stores and separated components
([OSDI 2004](https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html)).
CuriOS refactored services around persistent client state
([OSDI 2008](https://www.usenix.org/legacy/events/osdi08/tech/full_papers/david/david_html/index.html)).
Akeso rolled back Linux-core requests but excluded device interaction and could kill
clients for consistency ([ASPLOS 2009](https://llvm.org/pubs/2009-03-ASPLOS-Recovery.pdf));
Membrane restarted Linux filesystems using checkpoint/replay/unwinding, favoring
transient faults ([FAST 2010](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
Otherworld rebooted the whole Linux kernel and resurrected application resources,
with optional application recovery procedures; automatic pipe/TCP/UDP resurrection
remained future work
([EuroSys 2010, §§3, 7](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf)).
RedLeaf combined safe Rust domains, tracked shared-reference ownership, proxy
continuations and driver-specific reconstruction
([OSDI 2020, §§3–4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
Its interfaces return `RpcResult<T>` after failed calls, prohibit borrowing mutable
cross-domain references, and move their ownership explicitly. Borrowed immutable
arguments can survive a crash for retry
([OSDI 2020, §§3.1.4, 3.2](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).
MOAT/SafeBPF isolate extensions; SafeBPF's MTE violation handling panics the kernel,
so spatial isolation does not establish availability
([USENIX Security 2024](https://www.usenix.org/system/files/usenixsecurity24-lu-hongyi.pdf),
[ACM CCSW 2024](https://tfjmp.org/publications/2024-ccsw.pdf)).
The delta needs **static original-function authority plus retirement and actual Linux
state recovery**. Pre-execution rejection and recovery are separate results.

**Needs.** Detection, reconstructable state, commit/dependency handling and lock/reference
repair. Components are groups, not restartable heaps; surviving references forbid blanket
reclamation. Valid writes can break invariants; a ledger cannot undo consumed data or
committed I/O. Stalled calls
need recovery continuations beyond ordinary drain. Same-version restart cannot cure a
deterministic bug. Bounded steps do not prove global progress. Static containment assumes
sound analysis, faithful lowering/JIT and KOperation contracts; compiling the verifier
does not prove its analysis sound.
Post-admission instruction/memory corruption is a separate fault model, not prevented
by verification of the original code. Field authority also needs an instance/dependency
argument before a function's recovery can be confined to one client's objects.
Recoverable state must survive outside the specified fault set or have sufficient
independent reconstruction information. Retrying a call after it changed a shared
object or delivered bytes requires its commit/progress state. RedLeaf's interface
discipline is a precedent, not an automatic mapping to Linux's existing signatures,
mutable aliases and return conventions. A generic recovery lowering must preserve
those contracts; making every call return a new error type would change them.

**Benefit.** Local service recovery when the fault/state model supports it. Microreboot
recovered stateless session EJBs in **411–601 ms**, versus **19,083 ms JVM/JBoss restart**,
ten trials/500 clients ([OSDI 2004, Table 3](https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html)).
CuriOS recovered **95% of manifested networking bit-flip faults**, but **45% of those
recoveries terminated a client's TCP connection**
([OSDI 2008, §6.1](https://www.usenix.org/legacy/events/osdi08/tech/full_papers/david/david_html/index.html)).
Membrane recovered in **22 ms with 800 sessions/25.2 ms with 100,000 log records**;
its VFAT failure-free sequential writes cost **9.2% (18.5→20.2 s, calculated)**
([FAST 2010, §5](https://www.usenix.org/event/fast10/tech/full_papers/sundararaman.pdf)).
Otherworld's Linux 2.6.18 prototype preserved data in **97–97.75% of 400 crashing
trials per application** across five applications, using a 2-vCPU/1 GB VM. Each trial
injected 30 faults; noncrashing trials were excluded. Separate physical dual-core/4 GB
tests measured **53 s shell/64 s MySQL/68 s Apache service interruption**. Its optional
user-memory protection cost **3.4% MySQL/4.8% Apache/11.6% Volano**
([EuroSys 2010, §6, Tables 3, 5–6](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf)).
Preserved data, client continuity and short outage are distinct benefits.
These specific models do not predict eBPFOS recovery.
RedLeaf crashed its **in-memory block-device driver every second** while an Rv6
program read/wrote files in **4 KiB blocks**. Throughput changed **2,164→2,062 MB/s
for reads (5%)** and **423→356 MB/s for writes (16%)**, as reported, on bare-metal
CloudLab. This measures recovery-supported throughput, not a crash-outage bound or
physical-device recovery ([OSDI 2020, §§5, 5.4](https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf)).

**Demonstration.** Separate unsafe rejection, ordinary error handling and actual
post-failure reconstruction. Inject a specified transient permitted-state fault in one
pipe while another runs, retaining descriptors and consumers that already observed bytes.
Check invariant repair, dependent recovery set, locks/references, duplicates/loss and client
continuity. Require unread bytes, waiters and completed-operation progress to survive
reconstruction; restarting with an empty pipe is not transparent recovery. Keep harness
fault injection separate from product compilation/admission and identify its fault model.
Count injected/manifested/detected/system-recovered/client-preserved outcomes
separately. Compare same-version restart with corrected replacement; report steady-state
support overhead and outage. Until reconstruction works, claim prevention/replacement only.
Identify the surviving source of truth before injection; a harness restoring a saved
pipe snapshot is not kernel recovery. Repeat with a dependent pipe sharing page
references via admitted splice/tee paths and with an independent pipeline. Report the
actual affected object/client set, including any clients terminated for consistency,
and peak reconstruction memory. Replay only the uncommitted suffix; a retry that
duplicates data already observed by a consumer fails the transparency claim.

## 12. Architecture-portable kernel components

**Prior work and delta.** LLVA-OS manually replaced Linux assembly with a virtual ISA/
abstract operations, without safety claims
([WIOSCA 2006](https://llvm.org/pubs/2006-06-18-WIOSCA-LLVAOS.pdf));
SVA ported Linux with static and dynamic checks
([SOSP 2007](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
ARK executed unmodified Linux suspend/resume across ARMv7-A/M using DBT and native
cold-path fallback ([USENIX ATC 2019](https://www.usenix.org/system/files/atc19-guo_0.pdf)).
hXDP ran unmodified XDP programs on FPGA with a compiler translating BPF bytecode
to its extended VLIW ISA and device implementations of maps/helpers; it explicitly
did not provide transparent offloading
([OSDI 2020, §§2.1, 2.4, 3–4](https://www.usenix.org/system/files/osdi20-brunella.pdf)).
Popcorn migrated app threads using per-ISA binaries, excluding active kernel services/
kernel threads ([ASPLOS 2017](https://popcornlinux.org/publications/asplos2017.pdf)).
BPF requires only the `base32` conformance group; `base64` and atomic groups are
optional, and instruction immediates/offsets use host-dependent endianness
([IETF RFC 9669, 2024, §§2.4, 3.1](https://www.rfc-editor.org/rfc/rfc9669.html)).
The delta is **automatic unchanged-Linux lowering, stock admission and stateful
replacement contracts**, not virtual-ISA or cross-ISA execution itself.

**Needs.** Supported target JIT/context/ISA groups, compatible representations/constants
or target recompilation, memory ordering and target assembly/KOperation proofs. Linux
arm64 supports 4/16/64 KiB page configurations; equal BTF cannot justify different
compiled page assumptions ([Linux 6.12 Kconfig, 2024](https://raw.githubusercontent.com/torvalds/linux/v6.12/arch/arm64/Kconfig)).
Stock arm64 JIT emission selects LSE atomics or LL/SC according to CPU capability;
its LL/SC fetch-add uses an exclusive-load/store retry loop followed by `DMB ISH`
([Linux 6.12 JIT source, 2024](https://github.com/torvalds/linux/blob/v6.12/arch/arm64/net/bpf_jit_comp.c)).
One BPF instruction therefore need not be one native instruction or have fixed
latency. Bounds/admission and equal layouts do not establish Linux memory ordering.
Preserve each source operation's ordering through lowering and target emission;
acquire/release operations cannot generally substitute for a full barrier
([Linux 6.12 memory-barrier documentation, 2024](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html)).
Offloading additionally needs coherence, interrupts and execution-state handoff.
Device-local packet/map execution does not establish compatible access to arbitrary
shared Linux objects. hXDP's custom executor and bytecode transformations are a
comparison, not a permitted implementation route here.

**Benefit.** Reuse compiler rules/component logic rather than predict a speedup. SVA's
port changed **288 architecture-independent/4,778 architecture-dependent lines**; its
SVA-Safe 64k pipe test lost **66.5% bandwidth** from 574 MB/s on 800 MHz Pentium III,
with several kernel areas uninstrumented during execution
([SOSP 2007, Tables 4, 7–9](https://llvm.org/pubs/2007-SOSP-SVA.pdf)).
UNIFICO's common x86-64/ARMv8 app representations cost **<6% average execution time/
about 10% binary size** on NAS workloads, not kernel migration latency
([CC 2024](https://www.pure.ed.ac.uk/ws/portalfiles/portal/416254222/UNIFICO_MAVROGEORGIS_DOA23122023_AFV_CC_BY.pdf)).
hXDP's 156.25 MHz NetFPGA firewall achieved **6.53 Mpps**, **12% below** one
3.7 GHz Xeon E5-1630 v3 core/Linux 5.6.4; Katran was **38% below** that core,
with default 64-byte, single-flow tests. Its approximately **10× lower forwarding
latency** avoided PCIe crossings; tests sending packets to the host were excluded
([OSDI 2020, §§4.3, 5.2](https://www.usenix.org/system/files/osdi20-brunella.pdf)).
These packet-only results predict neither whole-kernel speedup nor shared-state
component offload performance.

**Demonstration.** Execute/switch the same pipe-source closure in real x86-64 and arm64
KVM against each target's native oracle. Separate source reuse, target rebuilding and
byte-identical object reuse; prove actual representation/context compatibility for the
last. Vary supported page configurations and boundary-crossing transfers, place
producer/consumer on different CPUs, and switch with queued payload and blocked calls.
Inspect emitted synchronization and compare contention costs for available arm64
atomic implementations; repeated stress is not an ordering proof.
A later admitted watch-queue closure can exercise a specific source pairing:
`post_one_notification` publishes the initialized buffer through a release store to
`head`, read with acquire by `pipe_read`
([Linux 6.12 producer, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/watch_queue.c),
[consumer](https://github.com/torvalds/linux/blob/v6.12/fs/pipe.c)). This is notification
publication, not the ordinary pipe-write locking protocol.
Report target work, admission/JIT cost and native performance ratios. Cross-build/emulation is diagnostic;
two separate kernels do not demonstrate live cross-ISA migration or complete-kernel portability.
Any later device-offload experiment must include host crossings and state synchronization;
replaying a packet-only benchmark cannot demonstrate this stronger claim.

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
ledger, objects and code references. Resolve allocator/scheduler dependencies without a
permanent native updater. Preserve stock semantics; code admission does not establish
correctness of a replacement verifier/JIT, which cannot certify its own correctness.

**Benefit.** Maintain the maintenance machinery without losing applications. Theseus's
joint update took **65.6 ms total**, including loading/relocation/state transfer/cleanup;
this is not downtime or an eBPFOS verifier/JIT estimate
([OSDI 2020, Figure 2(c)](https://www.usenix.org/system/files/osdi20-boos.pdf)).

**Demonstration.** First replace an admitted layout-compatible runtime bookkeeping function,
then switch pipes with retained objects/waits; fail preparation and confirm old updates
still work. Later replace the complete runtime under BusyBox and perform another admission/
subsystem update. Verifier/JIT replacement needs its own complete closure and correctness
argument. Report transactions, pause, progress and retired references; host-driver changes
are not this result.

## Recommended paper story and evidence

Recommend **stateful Linux-version replacement** and **live application specialization
including coordinated data evolution**. Add **complete effect teardown** only for a
closure with substantive version-owned registrations. These are proposed combinations;
LUCOS/DynAMOS already establish Linux data/accessor or pipe adaptation, and Linux TCP/IP
already establishes live constant specialization
([VEE 2006](https://www.usenix.org/event/vee06/full_papers/p35-chen.pdf),
[EuroSys 2007](https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf),
[LCN 2004](https://faculty.cc.gatech.edu/~calton/publications/lcn-04.pdf)).
The distinguishing evidence must cover automatic compilation, stock admission,
state/accessor coordination and retirement together.

| Claim | Necessary controls | Report |
|---|---|---|
| Stateful version upgrade | Native runs of both actual revisions; fixed eBPF revisions and live switch; unrelated workload | Preserved state/progress, pause, preparation, retirement and remote stalls |
| Application specialization | Matched native minimal configuration/privilege/LTO/PGO; constant-only, fused and relayout controls; second app | Net lifetime benefit, transformation contributions, memory and invalidation costs |
| Effect teardown, conditional | Genuine version-owned registrations persisting after creating calls; native cleanup; repeated abort/removal | Owed work, retained subscriptions, stale-target absence and deferred drain/memory |

The first milestone is a **KVM closure test with an eBPF driver constructing objects
through admitted exports**. Actual BusyBox syscall execution requires the minimal
all-eBPF kernel. One subsystem does not establish arbitrary migration, recovery or a
whole verified kernel. Constant-only speedup cannot establish live layout optimization;
preparation that never amortizes cannot support a net performance claim.

The committed [M2 census at `484e7558`](../../experiments/m2-busybox-set/STATUS.md)
records **63/21,462 configured-image functions** admitted in private-fixture caller
contexts, **zero complete subsystems/KVM switches**, and untested all-eBPF BusyBox boot.
Its saved matching IR/BTF and recorded ELF denominator avoid the changed persistent
vmlinux discrepancy. This is prerequisite evidence, not any capability result above.
Consult that census and its linked raw audits for evolving pilots rather than treating
this pinned snapshot as current universal coverage. Migration/conditional symbolic
lemmas do not establish abstract-state preservation or concurrent switching
([switching](../idioms/component-switching.md), [migration values](../idioms/migration-values.md)).

Execution claims require real KVM output under `results/<run>/`, honest compiler/verifier
identities and raw failures. Separate steady-state cost from collection, compilation,
admission, migration, publication and retirement. **This research lane ran no KVM experiment.**
