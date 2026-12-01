# W2 and W3 source preparation (RQ2)

Question: which source users must change together for the assigned request
deadline and tenant kernel-memory policies, and which parts can the frozen
cohort actually exercise?

Setup: the sole c6426300d kernel checkout and the restored tree's
kernel.config, read on 2026-11-24. No image, Native or compiler-tool build
was run. Source-only component compilations are recorded below. The producer remains
runtime.link.source_proposal; multi-file changes use the existing
runtime.link.source_projection adapter. `components.csv` names the original
source functions and the shared state crossing each boundary. This is a
source preparation record, not a new product architecture or benchmark plan.

| Observed input | Consequence |
|---|---|
| CONFIG_CGROUPS=y; CONFIG_MEMCG=y | Task scope and memory ownership exist in the cohort |
| CONFIG_NUMA unset | A two-node QEMU topology does not supply a two-node kernel allocator in this image |
| sched_entity.deadline and sched_dl_entity.deadline already have scheduler meanings | They are not spare storage for an application's request deadline |
| sock.sk_txtime_deadline_mode already implements SO_TXTIME behavior | It cannot simply be repurposed for the complete receive-to-response policy |
| slub alloc_from_pcs only treats a requested node as NUMA placement when CONFIG_NUMA is enabled | Changing an argument in this UMA cohort cannot demonstrate W3 placement |

W2 retains the assigned receive, wakeup, scheduling, page-cache, block,
writeback and response boundaries. A TCP packet, a recvmsg call and an HTTP
or database request are different units. The existing explicit request lease
used by the request experiment is the relevant source of application request
identity; treating every packet or wakeup as a new request would measure a
different policy. Stream reassembly, shared folios, merged/split bios and
background writeback still need a common identity with a defined lifetime.
Existing scheduler and socket fields keep their original meanings.

The frozen shared-data design already describes added fields in side tables
and publication of all affected users together. Existing layout_update and
object_side code are implementation references, not evidence that this W2
object population has been prepared or retired. No new metadata schema,
runtime check, kernel hook or separate state implementation is installed by
this preparation. W2 replacement C and its complete ownership/retirement
protocol remain outstanding; the source inventory is not a completed policy.

For W2, `request-deadline-block.patch` prepares the value-marker portion of
the block path. bio and request each gain a monotonic-nanosecond deadline and
an explicit request identity. Zero deadline means no request deadline.
bio_init and the common reused-request constructor clear the marker; the bio
clone path (also used by bio_split), bio-to-request conversion and request
clone carry it. Successful request/bio merges use one common inline helper
to retain the earliest nonzero deadline and that deadline's identity. Equal
deadlines retain the earlier request's marker. Per-bio markers remain on the
linked bios; the aggregate names the most urgent constituent, not every
constituent. Existing merge decisions, IO priorities, accounting and ownership
transfers are unchanged.

Completion and transfer now use one common aggregate recomputation helper.
After blk_update_request advances the request's bio chain and performs its
existing endio calls, only the remaining req->bio chain is walked. The helper
never follows a pointer retained to a completed bio, which endio may have
freed. A partially completed bio keeps its original marker; an empty chain
clears both aggregate fields for ordinary requests. Flush-sequence requests
retain their original aggregate through the data and postflush stages. Their
existing saved bio and marker remain owned until blk_flush_complete_seq
restores the request for final ordinary completion. The earlier 1513 Source
input lacked that retention; its lowering result is not a successful flush
semantics test and remains retained as a separate source revision.

blk_kick_flush now computes the shared flush request's earliest marker from
the pending request list, under the already held mq_flush_lock, after the
existing blk_rq_init. Its batch membership, tags, sequence flags, pending
timeout, callbacks and issue order are unchanged. Constructor reset still
clears the reusable flush request before the next batch. No callbacks are
added; the full callback lifetime protocol is not proved by this source step.

blk_steal_bios keeps each transferred bio's marker unchanged and clears the
now-empty request aggregate through the same helper. It does not substitute
the current resubmitting worker's identity. Recomputing scans the remaining
chain once per completion call; its cost has not been measured. No new lock,
callback, refcount, runtime safety check or admission exception is installed.

The logical teardown source now clears the value-only bio marker at the end
of bio_uninit, after its existing auxiliary cleanup. The request constructor,
aggregate recomputation and final __blk_mq_free_request use one common clear
helper; final clearing occurs before either driver or scheduler tag is returned
for reuse. blk_mq_free_request retains its existing finish/qos/refcount order,
including the final-reference decision. These clears do not free side storage
or prove that all aliases/operations have drained.

The physical lifecycle is different: caller-embedded bios pair bio_init with
bio_uninit; pooled bio_free subsequently returns its allocation to the bio
mempool. blk_mq_free_rqs clears mappings and invokes exit_request, while actual
request pages are freed later by blk_mq_free_tags_callback after tags_srcu.
Standalone flush allocations have their own blk_free_flush_queue lifetime.
Those physical owners still need the existing added-field adapter and complete
population/alias plan. In particular, no shadow storage is freed at a logical
tag return or at blk_mq_free_rqs merely because those names contain "free".

The block source patch adds no independent registry, callback or reference
count. Its new fields are component source input for the existing added-field
layout mechanism, not an in-place expansion of frozen runtime objects. Side
storage first-use/free ownership and all source users still need preparation
before compilation/publication. The explicit lease-to-bio origin adapter,
socket/scheduler/cache/writeback propagation, dispatch policy and complete
completion/flush ownership are outstanding. The marker alone changes no IO ordering and does
not implement the full end-to-end deadline policy. No deadline is inferred
from a TCP packet, PID or an unrelated scheduler timestamp.

The next block source input consumes the marker in the existing scheduler
batch comparator. Hardware-queue grouping remains the primary key; within
one hctx, marked requests precede unmarked requests and earlier nonzero
deadlines precede later ones. Zero/zero and equal-deadline comparisons return
zero, retaining the existing stable list-sort order without subtracting u64
timestamps. The single-hctx batch now invokes the same existing synchronous
sort as the multi-hctx path. The callback was already present; it neither
escapes nor creates new work. Dequeue selection, budget ownership, driver
tags, busy-dispatch handling and resource retry code are unchanged.

This only orders the batch already dequeued by an elevator. It does not
select requests still held by that scheduler, alter the no-elevator dispatch
path, preempt an issued request, implement starvation control, or establish
device/flush ordering for a complete deadline policy. The restored config
has neither mq-deadline nor kyber; source lowering alone cannot show this
path executing. Request-origin propagation remains missing, so the marker
would remain zero without an origin adapter. Only the newly changed
block/blk-mq-sched.c translation unit is selected for this lowering step;
no installed object layout or guest scheduling is changed.

For W3, `tenant-placement.patch` supplies the allocation
preference portion: route the existing buddy/bulk/no-lock allocator node arguments
and the slab entry/cache/slow-entry node arguments to node 1. It preserves the existing allocation
calls, GFP flags, nodemask, initialization, accounting and lifetime code.
It adds no check or helper. It is an experimental component input only and
has not been applied to the kernel checkout or run. The slab entry
is inline, so its containing holders must be discovered and versioned through
the existing component machinery; replacing one out-of-line allocator alone
does not replace its inlined users.

The ordinary slab bulk entry bypasses its local sheaf extraction and falls
through to the existing refill/error path. Refill prefers node 1 for partial
slabs and newly allocated slab pages; the existing debug/tiny bulk loop also
passes node 1. The no-lock page entry retains its original GFP restrictions
and trylock behavior. No new node or owner checks are inserted. This closes
the directly observed bulk-cache bypass in the proposed source, but previously
filled or shared sheaves still need an ownership and transition protocol.
The source manifest includes the no-lock and sheaf/refill containing roots
so their emission status is explicit in the next producer run.

The explicit sheaf prefill entry now obtains an empty sheaf through its
existing allocator instead of taking an already populated per-CPU spare or
barn sheaf. Its original refill, pfmemalloc retry, failure cleanup and oversize
paths remain. This directs newly filled objects through the proposed refill
node preference without adding a node check, lock or ownership registry.
It may allocate where the original could reuse cached objects; its cost and
allocation-failure behavior have not been measured. Existing nonempty sheaves
can still satisfy kmem_cache_refill_sheaf without refilling, and the original
return path can still place unused objects in shared pools. Publication
transition, previously held sheaves and shared-object ownership remain open.
Only mm/slub.c needs another component lowering for this source step; the
adapter's --unit selection leaves unchanged allocator compilation alone.

The migration target source now also passes node 1 through the existing
alloc_migration_target callback, including its hugetlb and ordinary-folio
allocation paths. It keeps the original nodemask, GFP adjustments, order,
fallback and folio transfer protocols. An existing nodemask can still
exclude node 1; this remains a preference input rather than a placement
guarantee. Other private get_new_folio callbacks are not replaced by changing
this common callback, and worker execution scope is not object ownership.

CONFIG_MIGRATION is absent and the restored build has no mm/.migrate.o.cmd.
The manifest therefore lists this file explicitly under projection_only,
with its uncompiled function and missing input reason. The existing adapter
projects that source alongside the others and records it separately from
the units it lowers. No migration recipe, configuration or image is created,
and successful allocator lowering does not count this callback as compiled.

Those hunks express a preferred node, not strict placement of every kernel
object: existing fallback, emergency reserves, cached/bulk slab paths,
asynchronous allocation, reclamation, migration, shared objects and pinned
objects remain in the inventory. Ordinary bulk/cache and no-lock entry paths now have
source changes, while shared pools, emergency paths and all containing
holders still need closure. No strict placement or performance result
is claimed. The current frozen image has no node 1 allocator; this input is
not submitted to that image and the image is not rebuilt to add NUMA.

Both source patches pass git apply --check against the sole c6426300d checkout;
neither was applied to that checkout. This preparation runs no
guest, image build or toolchain build. It does not install
the added fields or connect a new check to the pipeline.

The first Source attempts 1485/W2 and 1486/W3 stopped before C compilation:
the existing GNU patch --fuzz=0 projector did not accept several hand-written
short-context hunks despite successful Git preflight. Their full projection
diagnostics and queue receipts stay in projection-failures/. The adapter now
uses a separate temporary Git index against the same kernel HEAD to re-emit
standard diff context, then calls the unchanged shared projector. It creates
no checkout, branch or source tree and does not change the kernel's index.
It does not increase fuzz or weaken context matching. Source compilation is
still a separate result and does not establish runtime layout installation.

| Source job | Existing producer result | Limits |
|---|---|---|
| W2 1487, trial 1795555647970671623 | All three translation units completed; bio_init, __bio_clone, blk_mq_rq_ctx_init and the three merge roots emitted compiled objects | blk_mq_bio_to_request did not emit separately; blk_rq_prep_clone is absent with CONFIG_BLK_MQ_STACKING unset |
| W3 1488, trial 1795555648770173383 | Both translation units completed; every requested root emitted a compiled object | UMA input only; this establishes neither two-node placement nor admission |
| W2 1493, trial 1795555914986807023 | All three translation units completed; reset/reuse roots and blk_mq_submit_bio emitted compiled objects | The helper remains inlined into its containing submit root; the disabled stacking clone remains absent |
| W3 1495, trial 1795556067235395397 | Both translation units completed; page no-lock, slab bulk, no-lock kmalloc and sheaf entry roots emitted compiled objects | refill_objects does not emit separately; its containing __kmem_cache_alloc_bulk root does. NUMA execution remains unavailable |
| W2 1513, trial 1795557279811275693 | All three translation units completed; blk_update_request and blk_steal_bios emitted compiled objects alongside earlier roots | Host lowering only; partial-completion semantics, flush lifecycle and runtime ownership remain untested |
| W2 1514, trial 1795557427728965094 | All four translation units completed; updated completion root and flush_end_io, blk_flush_complete_seq, blk_insert_flush emitted compiled objects | blk_kick_flush does not emit separately; its containing sequence/insert roots do. No flush runtime semantics or layout installation is established |
| W3 1515, trial 1795557545756743123 | Shared zero-fuzz projection succeeded for all three changed files; lowering_performed=false | Migration callback source was projected, not compiled. No repetition of unchanged allocator compilation or new recipe/configuration |
| W2 1517, trial 1795558630836427726 | All four translation units completed; bio_uninit, __blk_mq_free_request and blk_mq_free_request emitted compiled objects alongside earlier roots | Host lowering only; same helper/disabled-root non-emissions remain explicit. No side-field allocation or physical-release proof |

`source-results.csv` records every requested root, including the two W2
non-emissions. The adapter's unit-level `lowered` status means all returned
units compiled; it must not be read as a claim that every requested function
was emitted. Retained JSON and queue return codes are in source-results/.
These are host C/eBPF lowering results, not normal verifier or KVM evidence.
The next Source input includes the bio-to-request helper's containing
blk_mq_submit_bio root. Explicit bio_reset and blk_rq_init stores clear the
new marker independently of the original memset extent; bio_reuse preserves
the same payload's request marker across its existing bio_reset call.
This matters for added-field side storage, which cannot be assumed to be
cleared by a memset of the original runtime layout. No side storage is
installed or exercised by this Source compilation. The adapter now records
requested_not_emitted explicitly without classifying it as verifier refusal.

Conclusion: the cross-component inventory, W2 block marker source and expanded
W3 allocation source hunks are prepared. Executable W2, the remainder of W3, normal
admission, scoped publication and application measurements are open. Runs
remain after the timed cohorts and higher-priority agent/container work.

Focused source results: W3 job1521/trial1795560789777976029 returned0
with mm/slub.c lowered, including kmem_cache_prefill_sheaf and
kmem_cache_refill_sheaf; refill_objects was not independently emitted.
The unchanged mm/page_alloc.c unit was not recompiled. W2
job1522/trial1795560873600382817 returned0 with block/blk-mq-sched.c
lowered: sched_rq_cmp and blk_mq_sched_dispatch_requests were emitted;
__blk_mq_do_dispatch_sched was not independently emitted. This is frontend
and BPF lowering only: no binding, ordinary/site admission, layout install,
publication, guest execution or timing. All three built-in elevator configs
(mq-deadline, kyber and BFQ) are unset, so the new scheduler-batch source
does not supply an executable frozen-image policy. Source projections,
per-unit diagnostics and queue receipts are retained in source-results/W3-1521
and source-results/W2-1522, with raw paths in source-results.csv.

The explicit sheaf return source now also uses the existing unused-object
flush and empty-sheaf free path for regular sheaves, after preserving the
original special-capacity/pfmemalloc cleanup branch. It no longer donates
the sheaf to a per-CPU spare or barn, and no longer refills objects merely
to return the sheaf. Objects already handed to callers are outside the
unused size range and remain live under the original release protocol.
This adds no lookup, lock, callback, registry or allocation on return; it
changes cache reuse and thus may change performance. Callers already holding
a sheaf, calls executing outside the proposed scope, and existing shared slab
freelists still need an ownership/transition protocol. It does not migrate
objects or supply strict NUMA placement. Only the changed slub TU needs
another focused source lowering.

W3 return-source job1525/trial1795561093514907333 returned0: mm/slub.c
lowered and kmem_cache_return_sheaf was emitted alongside the prefill/refill
roots. refill_objects remains not independently emitted. This validates only
the source frontend/BPF lowering step, with no binding/admission, layout
installation, guest or NUMA/performance claim. Diagnostics and exact inputs
are retained in source-results/W3-1525 and raw W3-placement-source-20261124.

The no-elevator batch source now also sorts the local rq_list immediately
after the existing blk_mq_flush_busy_ctxs and before its original
blk_mq_dispatch_rq_list(..., true). It uses the same existing comparator:
hctx first, earliest nonzero deadline next, stable zero/equal order.
This consumes only the batch already collected by the original path and
retains the existing budget acquisition, tags, resource handling and retry
list lifetime. It adds no lock, allocation or escaping callback. The busy
one-request context loop, residual dispatch list and direct-issue path
remain unchanged; it is therefore a partial source policy rather than a
complete block deadline scheduler. Unlike the previous elevator-only batch,
this source path is configured in the frozen image, but compilation is not
a runtime execution witness and markers still need their explicit origin.

The inspected existing rule ABI (include/uapi/linux/bpf_kernel_rule.h) carries
scalar task/cgroup/object/binding/epoch selection identities, not an
application request ID or deadline. The HTTP request experiment's lease is
a controller-held worker/cgroup choice across one request. Its client serial
number is an observation, not metadata delivered to the kernel. A rule
generation or a recvmsg invocation therefore cannot supply W2 request identity.

The next source input prepares that missing value boundary without inventing
an origin: task_struct gains application_request_deadline_ns and
application_request_id, separate from scheduler deadline fields. The fork
path clears both after the architecture task copy so a new worker does not
inherit an active application lease. submit_bio copies those explicit values
only when a bio is not already attributed; a bio carrying another origin
keeps it across resubmission/worker handoff. Existing accounting, ioprio and
submission calls remain in order. No packet/PID/timestamp-derived request
identity, setter ABI, state registry, lock, reference or callback is added.

These are uninstalled added-field component inputs. Current/initial tasks,
new-task side storage and all type users need the existing layout population
protocol before publication; a native task copy does not copy side fields.
The explicit application lease producer must set/clear both values at a
genuine no-operation boundary before any task-to-bio use. It is not present
in the frozen request-rule ABI, so no executable receive-to-bio origin is
claimed. Background writeback and other async submitters still need the
original request's object marker rather than their current worker's identity.
The two changed TUs and earlier changed scheduler TU can be compiled as
source diagnostics after the current task-time pair.

Focused W2 job1529/trial1795561861797290885 returned0 after1527 finished:
kernel/fork.c emitted copy_process and dup_task_struct; block/blk-core.c
emitted submit_bio; block/blk-mq-sched.c emitted sched_rq_cmp and
blk_mq_sched_dispatch_requests. __blk_mq_do_dispatch_sched was not emitted
independently. Thus the explicit task-marker input, noninheritance on fork,
lease-to-bio value transfer and no-elevator batch source all pass the existing
frontend/BPF lowering step. This does not validate side-layout mapping or an
executable origin producer. Existing-task initialization, lease set/clear,
receive/socket, wakeup/CPU scheduling, cache/writeback ownership, physical
population/retirement and normal admission/publication remain open. No
image/kernel/compiler-tool build or guest was performed for this step.
Exact projection, per-unit logs and queue evidence: source-results/W2-1529.

The network source step adds a value-only urgency aggregate to sk_buff,
separate from socket SO_TXTIME and scheduler timestamps. skbuff_clear now
explicitly clears deadline/id after its existing memsets; an original-layout
memset is not assumed to initialize added side fields. The common existing
__copy_skb_header copies both scalar values, covering clone/copy callers
without a new callback or ownership reference. The fields remain before the
original tail/end group; existing header memcpy boundaries are unchanged.

After tcp_sendmsg_locked has accepted positive payload into an skb, it folds
the explicit current task lease into that skb with the same earliest-nonzero
rule as the block marker. Zero and equal deadlines preserve the old aggregate.
No ID is derived from packets, stream sequence, PID, time or rule epoch.
Original copy/zerocopy/splice errors, accounting, TCP sequence updates, push
conditions and callbacks keep their order. The setter remains missing, so
this source input does not fabricate an executable application request origin.

The aggregate names the most urgent input, not every byte's owner. Common
header copying also serves segmentation, so these values alone cannot prove
per-byte provenance for a child segment. skb_split/shift/coalescing, partial
ACK/trim, cross-namespace scrubbing, receive/reassembly, all inlined holders
and physical side-storage population/retirement still need closure before
publishing a complete policy. No socket/packet-layout installation or runtime
claim is made. Only the two newly changed TUs need focused lowering after the
current timing pair; prior successful1529 results remain a separate source
revision.

Network source1546/trial1795563773383554788 failed after both C frontends
succeeded: the restored units extractor aborted with invalid source function
declaration type before function extraction/BPF lowering. Both source
bitcodes contain the common extern inet_ehashfn with pointer base
DW_TAG_typedef inet_ehashfn_t (inet_hashtables.h378). The restored host
extractor dates from November20; the repository's already committed
2e9746f4f0 generic reader fix unwraps function typedefs/qualifiers and was
used for host-unit preparation on November23. No C-source compile or normal
verifier rejection is inferred from this extractor error. Full failures are
retained in source-results/W2-1546 before retrying any output.

The active todo rules45--57 explicitly allow correcting experiment tools
for observed failures while freezing image/kernel/Native and settings.
Updating only the existing host units target to its already committed
correctness fix is therefore planned through the existing toolchain command,
with no new compiler-source edit or performance tuning. The prior workstream note
calling every producer tool frozen was too broad. Existing Ninja dry-run
shows one host CXX object/link and the existing libbpf make check, with no
image/kernel/Native target. Exact command: units-refresh.json.

Host extractor refresh1553/trial1795564193672253292 returned0. The existing
canonical CMake/Ninja target compiled one host units CXX object, linked one
host executable and atomically installed the same named tree/compiler/units
output. The log also records the existing libbpf make check. Native/image
CC/LD/AR were0/0/0; this was a host-tool correctness update, not a component
or kernel/image build. No source, budget or BPF codegen/JIT/verifier setting
was changed for performance. Source-results/units-refresh-1553 retains the
actual command/log/receipt, and units-refresh.json records the installed file
size/mtime. The network component must still pass its own focused retry.

Network retry1554/trial1795564314817513585 is submitted with the same
source/producer command after1553. At the observed host availability of
about10GiB it is waiting in the existing memory_workers12288MiB reserve
loop before starting a fresh frontend. Its empty worker log and the old
23:43 frontend logs are not evidence of a repeated extractor failure.
The reserve and worker policy are unchanged; no atime guest is started
while this memory condition remains. The workstream stops until the actual retry
can run, rather than changing settings or polling the wait.

The next uncompiled source step carries explicit writeback-work urgency
across its existing worker handoff. Private wb_writeback_work gains deadline/id
values and one common setter. Explicit sync/superblock/cgroup work captures
the caller's already explicit task lease; periodic/background/start-all
constructors set zero. Direct writeback_inodes_wb captures its invoking
context. Heap and fallback-stack work clones explicitly copy the values
after native struct assignment, which cannot be assumed to copy side fields.
All observed constructors/clones remain in the same original TU.

The common wb_writeback entry saves the flusher's previous values, supplies
the work's deadline/id before the existing plug/body, and restores the
previous values after blk_finish_plug and before its single return. This
covers both queued work and direct background/periodic calls; zero-marked
background work cannot borrow an older task lease. wb_do_writeback keeps
its original trace/call/finish sequence. The
completion helper clears the logical marker before the original optional
free/completion decrement. Queue order, wb locks, refcounts, completions,
callbacks, page counts and flush conditions remain. No new registry or
callback and no fabricated worker identity is introduced. Existing submit_bio
source can then consume the work-origin value rather than the flusher's PID.

This is urgency of a requested writeback batch, not proof that every written
folio belongs to that request. Folio/cache ownership, no-data-integrity
wakeup-only branches, direct inode paths, root coverage, explicit lease
set/clear and physical task/work side-storage population still need closure.
Task scalar save/restore also does not adopt a version configuration or
prove an existing worker executes this component scope. Source only, no
publication. This tracked input is prepared without changing1554's already
projected network inputs; do not run another projection in its shared output
while that job remains pending.

Network retry1554/trial1795564314817513585 completed0 at23:58:46 after
memory recovered. Both TUs lowered with the corrected existing host units:
net/core/skbuff.c emitted allocation/build/NAPI-clear/clone/copy/morph and
__copy_skb_header roots; pskb_copy did not emit independently. net/ipv4/tcp.c
emitted tcp_sendmsg_locked. This resolves the observed1546 extraction error
for the same requested network source input; the old failure is retained.
No checker or verifier grant, installed skb/task side layout, application
lease setter, byte-range ownership or live deadline policy follows from
Source lowering. Exact normalized inputs, per-unit logs and queue receipts
are retained in source-results/W2-1554. Native/image CC/LD/AR remain0/0/0;
the two component C frontends are separate work, not a kernel/image build.

Source review before compilation moved task value save/restore from the
queue loop to the common wb_writeback body. The queue-only draft would
have left direct background/periodic callers outside that handling. The
common entry has one return after blk_finish_plug, so all its existing
break/continue paths restore previous values. The trace before the call
remains in its original caller context. No runtime safety check, callback,
lock or queue-order change is added by this correction.

Writeback Source1569/trial1795565091928092130 returned0: fs/fs-writeback.c
lowered and emitted wb_writeback, wb_workfn, writeback_inodes_wb,
__writeback_inodes_sb_nr, sync_inodes_sb, bdi_split_work_to_wbs and
finish_writeback_work. cgroup_writeback_by_id and the three background
helpers/wb_do_writeback were not independently emitted; their absence is
not a verifier refusal or proof of independent roots. This confirms frontend
and BPF lowering of the common save/restore path and work value transfer
source, with no application lease setter, side-layout install, per-folio
identity, version adoption or actual writeback-policy execution. All inputs
and focused diagnostics are in source-results/W2-1569. Native/image
CC/LD/AR0/0/0; one component C frontend is recorded separately.

The restored kernel config explicitly has CONFIG_BLK_CGROUP unset, so the
cgroup-writeback entry not emitted in1569 is kept separate from helper
inlining/non-emission; no configuration is added to supply it. The queued
and direct writeback roots actually emitted remain the scope of the Source
result.

Read-only layout readiness review distinguishes the existing strategies.
The generic side-fields pass iterates matching initialized mutable static
globals; it does not supply dynamic task/bio/request/skb/work storage merely
because those C structs have new scalar members. A possible init_task static
case would not establish storage for other tasks. The cached object-fields
route expects the original owner's slot, initializer, lifetime, exclusion
and complete users. Its supplied object_side adapter needs the unavailable
klp_shadow API. The owned-epoch route also expects actual complete original
populations and alias/ownership adapters. No layout pass was run here, so
this is source-scope analysis, not a compiler refusal or runtime verdict.

layout-readiness.csv records the five object classes and their distinct
logical/physical lifetime inputs. In particular, an executing writeback work
item has already left work_list: enumerating that list under work_lock alone
would miss the worker-local pointer. Stack fallback work and embedded/stack
bios also have caller storage lifetimes. These observations keep the new
Source successes separate from installed dynamic layouts. They neither add
a publication gate nor prove every alternative unavailable. No extra registry,
runtime check, layout-tool build or guest was introduced by this review.

The next W2 source step closes two observed buffer-transfer gaps:
skb_split assigns the existing aggregate deadline/id to its new piece,
covering tcp_fragment and tso_fragment; skb_shift merges that aggregate
into its target only on the original successful nonzero shift path. All
original early returns, byte lengths, checksum/refcount work and ordering
remain. GSO segment/list roots are included for lowering because they reuse
__copy_skb_header. This is conservative aggregate urgency: splitting or
trimming may retain an earlier lease after its originating bytes left. It
is not per-byte ownership, request completion accounting or receive-side
attribution. No scrub/xnet policy is invented. Dynamic layout installation
and an explicit application lease setter remain open. Compilation pending.

Source1606 completed0: skb_split, skb_shift, skb_segment and
skb_segment_list were emitted with the prior allocation/copy roots;
pskb_copy remains not independently emitted. The existing C frontend and
BPF lowering accepted these requested roots. source-results/W2-1606 retains
normalized inputs, projection, per-unit diagnostics and the actual queue
receipt. Native/image CC/LD/AR0/0/0; one component frontend is separate.
This run installed no layout and executed no live deadline policy.

## Receive, wakeup and dispatch boundaries (W2), source layer

`request-receive-wakeup.patch` adds the boundaries the block layer alone
cannot reach. A socket gains an explicit request lease the application sets;
`tcp_data_queue` attaches it to bytes entering the receive queue and
`tcp_try_coalesce` carries the absorbed segment's lease onto the segment that
now owns those bytes, so queue ownership follows the bytes. `tcp_recvmsg_locked`
reads the lease of the segment it copies from and makes it the reading task's
lease, so block and page-cache work started from that read inherits the request
identity. `try_to_wake_up` gives the woken task the waker's lease when the
woken task has none; `pick_next_task_fair` does the same on a runqueue
handoff. `__tcp_transmit_skb` attaches the socket's current lease to the
transmitted segment, so a clone, retransmission or TSO split keeps it. All of
these move one value pair; no scheduler key, ordering decision, socket
option, merge decision or byte length changes, and an absent lease leaves
every path as it was.

The layer is a delta on `request-deadline-block.patch`, which declares the
task, skb and request fields; `prepare.py` applies both patches in order.
Lowering through the existing producer gave 5 lowered translation units and
one partially emitted: `net/core/sock.c` produced no entry for
`sk_init_common`, a `static` helper the frontend does not emit on its own. The
observable change in that unit is the two-field clear, which
`sock_init_data_uid` performs through its call; the omission is recorded, not
worked around. Net/image CC, LD and AR were 0. No layout was installed, no
policy was published and no guest ran, so nothing here is a W2 deadline
measurement.


## Tenant placement across allocation, reclaim and migration (W3), source layer

Source correction, 2026-11-26: the earlier scope claim below is superseded.
The old migration expression passed a concrete `folio_nid(src)` into a helper
that immediately returns concrete requests, so the tenant declaration was never
consulted there. Reading the current worker's declaration would also identify
the wrong owner. The source now preserves an explicit migration target; only
an unspecified target reads the source folio's memcg declaration under RCU,
then falls back to the original folio node. `folio_memcg_check` accepts folios
without a charged memcg; the folio/objcg stability follows migration's existing
source isolation, and no reference escapes the RCU section. This is source
reasoning, not execution evidence or installed memcg field/lifetime proof.

The old `shrink_node` `__GFP_THISNODE` assignment does not reorder reclaim and
changes allocation flags. It and `tenant_reclaim_nid` are removed. Reclaim is
now unchanged, and a tenant-aware reclaim preference remains unimplemented.
Existing allocation preference source is retained; no eligibility, GFP mask,
nodemask or fallback is changed by this correction. Frozen non-NUMA and absent
MIGRATION settings still prevent placement runs; migration remains projection
only. The old lowering records remain historical, not evidence of the corrected
migration body. See `w3-reclaim-owner-plan.json` for the focused source proof. Job1837 completed0: shrink_node compiled; balance_pgdat was requested but not independently emitted. Projected vmscan.c is byte-identical to the pinned source. Corrected migration source was projected only, not compiled or executed. Full records are in source-results/W3-1837.


`tenant-reclaim-migration.patch` adds one declared node per memory cgroup and
honours it at the boundaries that decide where a tenant's kernel memory lives:
page allocation (`__alloc_frozen_pages_noprof`, `alloc_pages_bulk_noprof`,
`alloc_frozen_pages_nolock_noprof`), slab allocation (`slab_alloc_node`, which
carries the node into the partial lists and the sheaf), the allocation reclaim
itself performs (`shrink_node`) and the migration target
(`alloc_migration_target`). A caller that named a node keeps it; only an
unspecified `NUMA_NO_NODE` is redirected, so every existing node-specific
caller behaves as before, and an undeclared tenant keeps the original
behaviour exactly. Which pages are eligible, scan balance, reclaimed counts,
slab cache choice and refcounts are untouched; the declaration only moves
where the memory comes from.

Lowering through the existing producer gave all three buildable translation
units lowered — `mm/vmscan.c` 1 entry (`balance_pgdat` stays inlined into its
caller), `mm/page_alloc.c` 3 entries, `mm/slub.c` 15 entries — with no
requested-but-missing function. `mm/memcontrol.c` is projection-only: the
two-field initializer sits in the static `mem_cgroup_alloc`, which the
frontend does not emit as its own entry. `mm/migrate.c` is projection-only
for the previously recorded reason (no `build/mm/.migrate.o.cmd`).

This closes the source scope of W3, not its measurement. `CONFIG_NUMA` is
unset in the frozen configuration, so the whole cohort has one node: setting
a tenant's node there changes nothing observable. A run needs a two-node
topology and a kernel that has the NUMA paths enabled, which is an image
change and therefore outside the frozen set. The three translation units are
ready for that image; nothing was published and no guest ran here.


## The explicit lease setter (W2)

The receive and block layers move a value pair but nothing wrote it from a
program, so the earlier note "an explicit application lease setter remains
open" is now answered in source: `request-lease-setter.patch` adds
`PR_SET_APPLICATION_REQUEST` (arg2 = monotonic deadline in nanoseconds, arg3 =
the application's own identity, zero clears; args 4 and 5 must be zero). It
writes exactly the two task fields the other layers read, and nothing else:
no scheduling key, no socket option, no policy. It lowers through the existing
producer as one entry, `__x64_sys_prctl`, with headers and units taken from
the layer it builds on.

This is the piece that makes the W2 story runnable without guessing: an
application marks the request it is serving, the receive path attaches that
mark to the bytes it consumes, the block and writeback paths carry it, and the
scheduler and wakeup handoffs pass it on. What is still open is the installed
dynamic layout for task/skb/bio/request and the measurement itself.


## What the existing layout path says about the W2 task fields

The two task fields are the one place W2 must add storage: the receive layer
writes them, the block and writeback layers read them. Running the existing
classifier on the real pinned source pair for `kernel/sched/core.c`
(`layout-types` with an explicit `task_struct=task_struct`, then
`side-fields` and `core-fields`) gives one answer, independent of where the
fields sit:

| Placement | old bytes | new bytes | Strategy | Reason |
|---|---:|---:|---|---|
| after `ptrace`, as the patch does | 2560 | 2624 | `epoch` | changed representation or removed field |
| at `randomized_struct_fields_end` | 2560 | 2624 | `epoch` | same |

`side-fields` returns 0 with zero accesses and zero storage rows, and
`core-fields` returns `unsupported: opaque field representation requires
migration`. The struct is 64-byte aligned, so adding two `u64` fields grows
`sizeof(task_struct)` wherever they are placed. CO-RE offsets and static side
storage therefore cannot carry them; the epoch strategy is the classifier's
choice, and an epoch needs the complete original population/ownership adapters
for every task — the gap the 2026-11-24 review already recorded.

This is the concrete reason W2 is not yet runnable, stated from the tool's own
output rather than from expectation. It does not disprove other strategies: a
different storage choice (for example a per-task side object allocated at
`dup_task_struct`) could avoid the size change, but that is a design decision
outside the frozen layout path and was not built here. No layout was installed,
nothing was published and no guest ran. Full record:
`layout-verdict-task-1624.json`.


## The page-cache wait boundary (W2)

`request-pagecache.patch` closes the two remaining page-cache boundaries.
`struct wait_page_queue` carries the waiting task's lease, and
`wake_page_function` hands that lease to the task it wakes when that task has
none; `handle_mm_fault` was reviewed and needs no change of its own, because a
fault taken while serving a leased request already runs on the task that holds
the lease, and the folio wait it may enter is where the handoff rides. The
wait protocol, the bit tests, wake ordering, `WQ_FLAG_*` transitions and the
reference handling are untouched; only the value pair is added and copied.

Lowering: `mm/filemap.c` gives 2 entries (`wake_page_function`,
`folio_wait_bit_common`), none missing. Net/image CC, LD and AR were 0; no
layout was installed and no guest ran.

Three W2 boundary rows remain `not_prepared`, and each has a stated reason
rather than a gap: `submit_bio_noacct` and `blk_mq_submit_bio` only route,
while the marker is attached one level up in `submit_bio` and carried by the
request conversion; `blk_mq_free_tags_callback` releases tag pages, which hold
no request marker. So the W2 boundary set is now complete in source. What W2
still lacks to run is installed storage: `layout-verdict-task-1624.json`
shows the classifier calling the task fields an epoch change.


## What the layers actually write

A mechanical read of the four patch layers (`patch-writes.json`) lists every
assignment the added lines make. Each one targets a lease field and nothing
else:

| Layer | Added/removed lines | Assignments |
|---|---|---|
| request-deadline-block | +150 / -3 | `tsk`, `current`, `skb`, `skb1`, `new`, `bio`, `rq`, `work` lease fields |
| request-lease-setter | +16 / -0 | `me->application_request_deadline_ns`, `me->application_request_id` |
| request-pagecache | +26 / -0 | `wait_page` lease fields, `waiter` task lease fields |
| request-receive-wakeup | +79 / -0 | `current` and `p` task lease fields, `sk` socket lease fields |

The three removed lines in the block layer are the original single-expression
`sched_rq_cmp` return and the two `!req->bio` / merge-comparison lines those
hunks restructure; the comparison result is preserved in each case. This says
what the patches touch, not that the policy is correct or measured — that is
the epoch plan and the missing run.


## Which W2 classes the frozen layout path can install

The classifier distinguishes the classes, and the distinction is not the one
the earlier note assumed (`layout-classes-w2.json`):

| Class | Strategy | sizeof | Why |
|---|---|---:|---|
| `sk_buff` | **side** | 208 -> 224 | retained representations unchanged, added fields are integers |
| `task_struct` | epoch | 2560 -> 2624 | classifier says changed representation |
| `bio` | epoch | 96 -> 112 | same |

Placement does not change this for `task_struct`: a single trailing `u64`
inside the existing 15-byte tail padding gives 2560 -> 2560 and the classifier
still returns `epoch` with "changed representation or removed field", and the
same holds for a trailing pointer. So the size change is not the reason; the
classifier's complete-source-record comparison is.

`side-fields` is the pass that could install static storage, and it iterates
*initialized static globals* only. On the two dynamic-class translation units
it reports 0 storage rows and 0 accesses, and on `init/init_task.c` — the one
static `task_struct` — it refuses with "field relocation needs named complete
byte-aligned members". Hence:

- `sk_buff` can be installed by the existing side-storage path;
- `task_struct` and `bio` need the epoch strategy, whose missing input is the
  per-task (and per-bio) population/ownership adapter.

Nothing was installed, published or run here; this is tool output over the
pinned source IRs.

## The task epoch's population half, and one more placement result

The field the adapter uses is a single `struct ebpfos_task_lease *` placed
right after `randomized_struct_fields_end`, i.e. inside the struct's existing
tail padding. That keeps `sizeof(task_struct)` at 2560, and the classifier
still returns `epoch` — because it compares the complete source record and a
pointer is not "an added integer field". So the epoch is required regardless of
placement or size, and the adapter below is the missing half.

`task-lease-epoch/task_lease_epoch.c` is a per-task population and ownership
adapter written on the existing `rt_epoch_snapshot` API: `prepare()` walks
`for_each_process_thread` into one stopped transaction, `commit()`/`restore()`
write and roll back the converted records, `task_lease_allocate()`/
`task_lease_release()` own the payload's lifetime, and three `__bpf_kfunc`
wrappers expose the entry points through one `btf_kfunc_id_set`. It compiles
against the pinned headers in all four combinations of {frozen header,
field-patched header} x {config off, config on} — 0 errors except the expected
"no member named 'task_lease'" when the config is on and the field is absent.

What it does not do is recorded in its README: nothing calls the birth/free
hooks yet, the build switch `CONFIG_LINK_MIGRATION` is not in the frozen
configuration, and no epoch was built, published or run. So W2's remaining gap
is no longer "no plan"; it is "one config-enabled build, the two hook call
sites, and the run".

## A real defect in the W3 patch, found by reading its own zero-fill

`mem_cgroup` comes from `kmem_cache_zalloc`, so a new cgroup's
`tenant_preferred_nid` starts at 0. `NUMA_NO_NODE` is -1, so the first
version's "undecided" test (`!= NUMA_NO_NODE`) read every zero-filled cgroup
as "the tenant declared node 0" — every cgroup pinned to node 0, i.e. the
default silently became a policy.

Fix: store the declaration as `nid + 1` and treat 0 as "not declared". The
accessor, the reclaim preference and the migration target all decode it the
same way, and the explicit `mem_cgroup_alloc` initializer hunk is no longer
needed (zero already means undeclared), so it was dropped rather than left as
a redundant write.

Re-verified after the fix: `mm/vmscan.c` 1 entry, `mm/page_alloc.c` 3,
`mm/slub.c` 15, all lowered (`source-results-W3b-1627.json`). This is a
correctness fix to my own experiment source, not a change to any frozen input.

Every W2 boundary row now carries a terminal state: 38 `source_patch` (the
patch layer that changes it is named in `patch_layer`) and 3 `no_change_needed`
with the reason written into the row — `submit_bio_noacct` and
`blk_mq_submit_bio` only route, because the lease is attached in `submit_bio`
and copied in `blk_mq_bio_to_request`, and `blk_mq_free_tags_callback` frees
tag pages, which carry no request lease. So the boundary inventory has no
unexplained gap; what remains for W2 is installed storage and a run, not
another source site.


## A defect found by reading the W2 package's own stores

The W2 package (8 entries over 6 units, built 05:20Z) was read back
instruction by instruction before it was ever run. Two problems, both real:

**1. Nothing in the package writes a lease.** The carriers read and copy the
values, but the explicit setter (`__x64_sys_prctl`, from
`request-lease-setter.patch`) was not among the packaged units, so no program
would ever establish a lease. Every carrier would have carried zeros and the
arm would have measured a no-op. The package now includes that unit: 9 entries
over 7 units, and `__x64_sys_prctl` is one of them.

**2. The task-side field does not land where the source thinks it does.** The
candidate's `try_to_wake_up` stores to `*(u64 *)(r9 + 0x978)` — offset 2424.
In the frozen image, `task_struct`'s last member ends at 2545 and there are 15
bytes of tail padding, but 2424 is inside
`struct thread_struct thread` (2376, 152 bytes), at `thread.gsbase`
(2376 + 48). Writing there would corrupt the target task's saved `gsbase` — a
field the kernel restores on a context switch. The BPF bodies are otherwise
identical to the original compiled object: the old fields resolve to native
offsets (`__state` at 0x18 = 24, as in the image), so only the added field is
misplaced, because the header patch put it after `ptrace` and shifted
everything from that point on.

Consequences, and the decision taken:

- A single 8-byte field placed in the tail padding would have fixed the
  offsets, but the task side needs **two** 8-byte values (deadline and
  identity) and the padding holds one.
- So the task lease becomes a task-owned object: `task_struct` carries one
  `struct task_lease *task_lease` in that padding, and the adapter's
  `task_lease_read()`/`task_lease_write()` are the only accessors. Nothing
  else in `task_struct` moves, no epoch is needed for the task type, and the
  payload's lifetime is the task's own (created at fork, freed at final
  release).
- The skb, bio, request and wait-entry fields stay inline in their own types,
  which do not shift `task_struct`.

The lowered units must be rebuilt against this placement before the W2 arm is
run: the current package's 8 carriers still use the shifted layout. That
rebuild is the next step, and the run queued behind 1646 must read the rebuilt
package, not this one.

### The layout, measured rather than assumed

The first placement (a field after `ptrace`) shifted every later member by 16
bytes and, at offset 2424, landed inside `thread_struct` — `thread.gsbase`.
Rather than guess a replacement, the frozen image's own `task_struct` was
dumped with pahole and the patched layout's DWARF read from the lowered unit,
member by member:

| | |
|---|---|
| members in the image | 168 |
| members in the patched layout | 179 |
| members shared by both | 168 |
| **shared members whose offset moved** | **0** |
| added fields | `task_lease_deadline_ns` at 720, `task_lease_request_id` at 2552 |
| struct size | 2560 in both |

The image has a 48-byte hole between `sched_class` (712) and
`sched_statistics` (768) — `CONFIG_SCHED_CORE`, `CONFIG_CGROUP_SCHED` and
`CONFIG_UCLAMP_TASK` are off, so `core_*`, `sched_task_group` and `uclamp[]`
are absent — and 8 bytes of tail padding after `ebpfos_task_rule_pending`
(2544). The two added fields take the first 8 bytes of that hole and the tail
padding: exact fits, so no member moves, the struct keeps its 2560 bytes, and
no epoch is needed for `task_struct`.

Consequence for the carriers: they read and write two plain `u64` members with
no accessor call, no null test, no allocation and no failure path — the call
path is a load and a store, like the original field accesses. Every caller in
the four layers uses the fields directly; the adapter keeps only the optional
population snapshot for a version that wants the lease to survive a transition.

Evidence: `raw/w2-layout-diff.json` (member-by-member comparison),
`raw/cross-policy-W2receive-1626i`, `-W2setter-1626i`, `-W2cache-1626i`
(all 8 units `lowered`).

### The package, verified byte by byte before it runs

The rebuilt package holds 10 entries over 8 units:
`tcp_recvmsg_locked`, `tcp_data_queue`, `tcp_try_coalesce`,
`__tcp_transmit_skb`, `sk_alloc`, `try_to_wake_up`, `pick_next_task_fair`,
`wake_page_function`, `folio_wait_bit_common`, `__x64_sys_prctl` (the setter).

Read back from the packaged objects, 7 of the 10 touch the two added offsets
when they touch a task at all: `0x2d0` (720, `task_lease_deadline_ns`) and
`0x9f8` (2552, `task_lease_request_id`). **No object contains a call to a
`task_lease*` function** — the carriers are loads and stores on the task
itself, which is the whole reason for the in-hole placement. The three that
touch neither offset carry a lease on another object (`skb`, `bio`,
wait-queue entry) or, for the setter, take it from arguments.

Evidence: `raw/w2-package-20261125/package/` (files.json, image.tsv,
frames-*.tsv, object-*.o), built by `w2-package.py` from
`raw/cross-policy-W2receive-1626i`, `-W2setter-1626i`, `-W2cache-1626i`.

## W3: the component version exists and lowers; the frozen configuration is the limit

W3 (tenant kernel-memory placement) is now built as a component version the
same way W2 is, and it lowers with no unemitted function:

| Unit | Functions | Status |
|---|---|---|
| `mm/page_alloc.c` | `__alloc_frozen_pages_noprof`, `alloc_pages_bulk_noprof`, `alloc_frozen_pages_nolock_noprof` | lowered |
| `mm/slub.c` | the `kmalloc`/`kmem_cache_alloc` family, `slab_alloc_node`, the sheaf path (16 functions) | lowered |
| `mm/vmscan.c` | `shrink_node`, `balance_pgdat` | lowered |

Run: `raw/cross-policy-W3b-1626x` (three units, `requested_not_emitted` empty
for all three). The mechanism is the version-conditional one W2 uses: the
published version stores the tenant's node at each allocation point
(`node = 1`, `preferred_nid = 1`, `nid = 1`), the original version leaves the
caller's value, and the tenant's cgroup scope decides which is loaded.

**The limit is the frozen image, not the source.** The image was built with
`# CONFIG_NUMA is not set`, and `CONFIG_MIGRATION`, `CONFIG_NODES_SHIFT`,
`CONFIG_NUMA_BALANCING` and `CONFIG_COMPACTION` are absent:

```
# CONFIG_NUMA is not set
```
Correction2026-11-26: the configuration has no distinct second-node placement
observation,but this does not make a node1 override harmless or a no-op.
Current bulk/prefill/refill code consults the declaration outside CONFIG_NUMA;
get_node directly indexes per_node[node]. Node authority remains unresolved.
Only the local alloc_from_pcs node_requested branch is necessarily false.
alloc_migration_target is excluded by absent CONFIG_MIGRATION;shrink_node
exists and was lowered unchanged,so reclaim itself is not disabled.

W3 remains partial source preparation. Default page wrappers can normalize
an implicit node before the lower helper,while object population,holder
closure,final charge ownership and reclaim policy remain incomplete. The
frozen image blocks a distinct two-node measurement;source completeness is
an additional unresolved requirement,not a consequence of changing config.

Evidence: `raw/cross-policy-W3b-1626x/source-results.json` and each unit's
`result.json`; the config lines are in
`/workspaces/store/trees/edit-loop-native/build/.config`.

## Retired: the pointer design and its side storage

2026-11-26 source-catalog correction: sources.json and w2-storage-needs.json
still described the retired task-owned pointer route and called dynamic skb
side storage installable. The active patch uses direct task fields in the
recorded holes. The catalogue now states source placement separately from
existing population, physical lifetime, complete holders and admission; no
current dynamic carrier is promoted to installed storage. Wait-entry fields
were already removed in32ed58401f, and the source catalogue reflects that.
The earlier classifier JSON remains an unchanged historical source pair.

The optional task snapshot had an undefined retired offset macro in its
CONFIG_LINK_MIGRATION branch. It now uses standard offsetof on the proposed
fields; the unused header with a stale numeric offset is removed. This changes
only compile-time range declarations, not snapshot enumeration/locking or
any running policy. See w2-task-snapshot-source-plan.json for focused syntax
evidence; no image, frozen configuration or runtime layout is changed. Jobs1858/1859 completed0 with the existing clang-18 -fsyntax-only script; stub101/active99 warnings are retained. The active case used the existing1826 projection and a command-line CONFIG_LINK_MIGRATION define only. No BPF object/admission, image or running layout was produced. Full source-results/W2-1858 and W2-1859 records preserve the limits.


The first design kept a task's lease in a `kzalloc`ed object and reached it
through a pointer in `task_struct`, with a bio's lease in an xarray keyed by
the bio pointer. Both existed only because the fields could not be placed
without moving something. They can be, so both are gone:

- `task-lease-pointer.patch` (the pointer member), `lease-hooks.patch` (the
  fork/release and bio hooks that kept the objects alive), `bio_lease_epoch.c`
  and `bio-lease.h` (the xarray side storage) are deleted.
- `sources.json` no longer offers the `W2one`/`W2inittask` policies that were
  built on the pointer patch; `prepare.py` no longer accepts them.

Why it matters beyond tidiness: the pointer design put an indirect access —
load the pointer, test it for null — on the carrier path, which is exactly what
the design forbids (no check the original function did not run). With the
fields inline, a carrier is a load or a store on the task itself.

`task_lease_epoch.c` stays as the optional population snapshot, now rebuilding
0 errors against the corrected headers (the lease layout and its two fields are
declared in `sched.h`, so the adapter needs no header of its own).

Verification this step: `recount-patches.py --check` — all four layers apply
to the frozen kernel; `syntax-check.sh` on `task_lease_epoch.c` with the
patched header root — 0 errors.

### The same defect was in two more types, and is now fixed there too

Placing the task fields by measurement exposed the pattern: a field inserted
"in the middle" shifts everything after it. Two more types had it.

| Type | Before | After |
|---|---|---|
| `struct bio` | inserted after `bi_ioprio`: `bi_write_hint` 24→40, `bi_write_stream` 25→41, `bi_status` 26→42, and every later member | appended: `bi_request_deadline_ns` 96, `bi_request_id` 104; struct 96→112 |
| `struct sk_buff` | inserted before `tail`: `tail` 172→192, `end` 176→196, `head` 184→200, `data` 192→208, `truesize`/`users` likewise | appended: 208 and 216; struct 208→224 |

Measured, member by member, against the frozen image:

| Type | Shared members | Moved | Added |
|---|---:|---:|---|
| `sk_buff` | 12 | **0** | 208, 216 |
| `bio` | 16 | **0** | 96, 104 |
| `task_struct` | 163 | **0** | 720, 2552 |

Both types must grow — 202 bytes of members in 208 leaves no room for 16 —
so the only question was whether the growth moves anything, and appending
answers it. Every `offsetof()` these headers export (`BIO_RESET_BYTES`,
`CLONED_OFFSET`, `PKT_TYPE_OFFSET`, `SKB_BF_MONO_TC_OFFSET`) names an earlier
member, so all of them keep their values; `bio_alloc` reserves `bi_max_vecs`
through `BIO_RESET_BYTES`, unchanged.

`skb_inherit_application_request` was a casualty of the first edit and is back
in the same header. After both fixes, all four layers apply
(`recount-patches.py --check`) and all six `W2receive` units plus the setter
and page-cache units lower.

Evidence: `raw/w2-layout-diff-all.json`, `raw/cross-policy-W2receive-1626k`,
`-W2setter-1626j`, `-W2cache-1626j`.

### The packaged objects, after the placement fix (attributed by DWARF, not by byte offset)

Byte offsets alone cannot say which struct a store belongs to — offset 96 is
`bio.bi_request_deadline_ns` in one type and an unrelated member in another.
So each packaged unit's lowered IR is read with its own DWARF: the
`getelementptr` index names the type and the index names the member.

| Unit | Function | Types touched | Added member touched |
|---|---|---|---|
| `kernel/sched/core.c` | `try_to_wake_up` | `task_struct` | **yes**: idx 24 = `task_lease_deadline_ns` @720 |
| `kernel/sched/fair.c` | `pick_next_task_fair` | `task_struct` | **yes**: idx 24 @720 |
| `mm/filemap.c` | `folio_wait_bit_common`, `wake_page_function` | `task_struct` | **yes**: idx 24 @720 |
| `net/ipv4/tcp.c` | `tcp_recvmsg_locked` | `sk_buff`, `task_struct` | `task_struct` idx 24 @720 |
| `net/ipv4/tcp_output.c` | `__tcp_transmit_skb` | `sk_buff` | idx 25/26 = 208/216 |
| `net/core/sock.c` | `sk_alloc` | (none) | writes through the lease fields only |

**Correction to an earlier claim in this file.** It said six packaged objects
read `bio` at 96/104. That was read from raw byte offsets, which cannot be
attributed to a type. With DWARF, **no packaged function touches `bio` at
all**: the block layer (`block/bio.c`, `block/blk-mq*.c`) lowers to zero
entries, so the bio field travels only if a future package includes those
units. `__tcp_transmit_skb` likewise carries no bio.

What that means for what a run can show, stated plainly: the packaged set
moves the lease through the receive path, the wake path, the fair-scheduler
handoff, the page-cache wait path and the transmit path. It does **not**
reorder anything by the lease: `sched_rq_cmp` in `block/blk-mq-sched.c` is the
kernel's existing comparator and orders by `mq_hctx` only, and no packaged
function compares two deadlines to choose what runs first. So the honest claim
for the W2 arm is "the request identity is carried across components", not
"requests are scheduled by deadline"; the ordering half needs the block units,
which lower to zero entries today.

## The block layer now lowers — the ordering half of W2 exists

The previous section said the ordering half was missing because the block
units produced no entries. That was a defect, not a limit, and it is fixed.
Four things were wrong in the layer:

1. `blk_rq_inherit_request_deadline`, `blk_rq_clear_request_deadline` and
   `blk_rq_request_deadline` were **called from six translation units and
   never defined** — the include hunk added only the two fields.
2. A fourth, `blk_rq_recompute_request_deadline`, was likewise called and
   never defined; that is the one that makes a request's lease correct after a
   bio completes or a request splits, by reading the bios still attached.
3. `fs/fs-writeback.c`'s `writeback_inodes_wb` used a `lease` local that did
   not exist.
4. The first version of the recompute helper used `__rq_for_each_bio`, which
   is defined later in the same header — an include-order trap that made all
   seven block units fail at once.

With the helpers defined in `blk-mq.h` next to the struct, and the recompute
walking `rq->bio` through `bi_next` directly, `raw/cross-policy-W2-1626p`
lowers **every** block unit, 30 entries:

| Unit | Entries |
|---|---:|
| `block/bio.c` | 5 (`bio_init`, `bio_reset`, `bio_reuse`, `__bio_clone`, `bio_uninit`) |
| `block/blk-mq.c` | 7 (`blk_rq_init`, `blk_mq_rq_ctx_init`, `blk_mq_free_request`, `blk_update_request`, …) |
| `block/blk-merge.c` | 3 (`attempt_merge`, `bio_attempt_back_merge`, `bio_attempt_front_merge`) |
| `block/blk-flush.c` | 3 |
| `block/blk-mq-sched.c` | 2, including **`sched_rq_cmp`** |
| `block/blk-core.c` | 1 (`submit_bio`) |
| `fs/fs-writeback.c` | 7 |
| `kernel/fork.c` | 2 (`copy_process`, `dup_task_struct`) |

And the comparator now orders by the lease, after the existing hctx order:

```c
if (rqa->mq_hctx != rqb->mq_hctx)
        return rqa->mq_hctx > rqb->mq_hctx;
if (!rqa->request_deadline_ns)
        return !!rqb->request_deadline_ns;
if (!rqb->request_deadline_ns)
        ...
```

So the earlier statement in this file — "no packaged function compares two
deadlines" — held for the package built from the receive/cache/setter runs. The
block layer changes that, and the next package must include it.

### Verifying the comparator's emitted code (and one false alarm)

`sched_rq_cmp`'s packaged object is 22 instructions. Reading it directly:

```
0: r1 = *(u64 *)(r3 - 0x38)      // rqb->mq_hctx   (16 - 72)
2: if r4 == r1 goto LBB0_3
7: r1 = *(u64 *)(r3 + 0xa8)      // rqa->request_deadline_ns (240 - 72)
9: if r1 != 0x0 goto LBB0_5
11: r3 = *(u64 *)(r2 + 0xa8)
19: w0 &= w2                       // latest of the two deadlines wins
21: exit
```

Two offsets appear: `-0x38` and `+0xa8`. Neither is the struct-relative
offset of an added field, which looked wrong at first, and was not:
`container_of(a, struct request, queuelist)` subtracts the **offset of
queuelist (72)** from the `list_head *` argument, so every later access is
`member - 72`.

| Member | Struct offset | In a `list_head *` frame | Emitted |
|---|---:|---:|---:|
| `mq_hctx` | 16 | −56 = **−0x38** | −0x38 |
| `request_deadline_ns` | 240 | 168 = **0xa8** | 0xa8 |

So the comparator does read the lease, does compare two deadlines, and puts
the earlier one first, keeping the existing `mq_hctx` ordering ahead of it.
That check is what makes the ordering claim evidence rather than an inspection
of source text.

### The chain from a task's lease to a sorted request queue, in the packaged code

Each hop was read out of the packaged BPF objects, not the source:

```asm
; object-29.o  submit_bio: the task's lease enters the bio
5: r1 = *(u64 *)(r0 + 0x2d0)     ; current->task_lease_deadline_ns
6: *(u64 *)(r4 + 0x60) = r1      ; bio->bi_request_deadline_ns   (96)
7: r1 = *(u64 *)(r0 + 0x9f8)     ; current->task_lease_request_id
8: *(u64 *)(r4 + 0x68) = r1      ; bio->bi_request_id           (104)

; object-12.o  bio_attempt_back_merge: the bio's lease enters the request
77: r1 = *(u64 *)(r6 + 0x60)      ; bio->bi_request_deadline_ns
82: r2 = *(u64 *)(r6 + 0x68)
84: *(u64 *)(r7 + 0xf0) = r1      ; rq->request_deadline_ns      (240)
83: *(u64 *)(r7 + 0xf8) = r2      ; rq->request_id               (248)

; object-18.o  blk_mq_rq_ctx_init: a reused request starts clean
41: *(u64 *)(r6 + 0xf0) = 0x0
42: *(u64 *)(r6 + 0xf8) = 0x0

; object-10.o  sched_rq_cmp: the queue is ordered by it
 7: r1 = *(u64 *)(r3 + 0xa8)     ; rqa->request_deadline_ns (240 - 72)
19: w0 &= w2                       ; earlier deadline first
```

And `try_to_wake_up` reads the waker's lease and writes the wakee's when the
wakee has none, so a task forked and woken on the lease-holder's behalf
inherits the request identity rather than starting empty.

**What this does and does not claim.** The dispatch path really is reordered:
`list_sort(..., sched_rq_cmp)` runs at three sites in
`blk_mq_sched_dispatch_requests` (one of them on the whole-queue list), and
after the `mq_hctx` ordering the comparator orders by
`request_deadline_ns`. The chain is therefore: task lease → bio → request →
sort order. What it does **not** do yet is distinguish competing deadlines
among a build's own I/O: the build controller's fork makes fresh I/O carry
zero and the waker's single lease, so within one build every request ties on
the deadline and the sort keeps its `mq_hctx` order. A run of this package
should therefore be expected to show the mechanism intact and **no timing
change** — the control-arm result that item 11 of case 2 already produced
three times. Making the deadline discriminate needs per-child leases (each
compiler child given a distinct deadline), which is a change to the workload
harness, and is the next step if a positive task-time result is wanted.

### Giving each child its own deadline (so an ordering policy has something to order)

A single machine-wide lease is not enough: every process in the build would
carry the same deadline, the comparator would see a tie on every pair, and the
sort would keep its `mq_hctx` order — a correct mechanism with no possible
effect.

So the build controller now passes a `preexec_fn` to each build command that
sets the child's own deadline one minute earlier than its parent's
(`fork_leaser` in `tools/eval/workloads/compilation.py`). Descending a
make tree means the same request with less of it left, which is the natural
statement of the lease; and with it, requests in flight at the same instant
carry different deadlines.

The verdict is still recorded, never enforced: a host or a kernel without
command 82 answers `-EINVAL` (verified here: `-1`/`errno 22`), which is the
control arm's correct answer.

Honest limit of this step: the mechanism is now *able* to change an ordering,
but whether it changes a measured task time is exactly what the arm must show.
The three previous W2 cohorts measured no gain with a coarser mechanism, so
"the policy ran" and "the task got faster" are still separate claims.

### Coverage of the site check, and how the lease reaches the build's children

Two loose ends closed before the arm runs.

**Every packaged function is now checked.** The item 19 config covered 24 of
the 31 packaged functions; seven had no site verdict at all — `__bio_clone`,
`__blk_mq_free_request`, `bio_reuse`, `bio_uninit`, `blk_mq_free_request`,
`blk_mq_submit_bio`, `blk_steal_bios`. The config now names all 31 (62
requests: each function against the retained original and against the
package), and the dry-run plan is `status: planned` with nothing unavailable.
Without this, seven packed functions would have been published and run with no
provenance record.

**The lease actually reaches the work.** Verified rather than assumed:

| Step | Evidence |
|---|---|
| parent sets its lease before any build command | the `prctl(82)` call precedes the command loop |
| each child gets one | `preexec_fn` runs in the child (measured: the marker file holds the child's pid) |
| each child's deadline is earlier | the shim subtracts 60 s and sends command 82 |
| a kernel without the setter does not break the arm | live check: `prctl(82)` → `-1`, `errno 22`, recorded not raised |

## W3: which patch is the policy (and a grep that misled me first)

W3 has two patches. The first check I ran — `grep "node = 1"` — found four
sites in `tenant-placement.patch` and none in `tenant-reclaim-migration.patch`,
so I concluded the latter carried no override and that `W3b` therefore carried
no policy. That was a **wrong pattern**, and the conclusion was wrong with it.

`tenant-reclaim-migration.patch` redirects through a function rather than a
literal:

```c
node = tenant_placement_nid(node);          /* mm/slub.c */
preferred_nid = tenant_placement_nid(preferred_nid);   /* mm/page_alloc.c, 2 sites */
nid = tenant_placement_nid(nid);            /* mm/page_alloc.c */
nid = tenant_placement_nid(folio_nid(src)); /* mm/migrate.c */
```

`tenant-placement.patch` is the earlier, cruder form of the same idea
(`node = 1`). The two edit the same lines and do not coexist; the declaration
version is the later declaration-based source. Its projected anchors do not
establish that every default API reaches the declaration or that the full
placement policy,ownership and layout protocol are implemented.

The recorded W3b projection contains the declared source anchors;this is
not normal verification or complete placement coverage:

| Check | Result |
|---|---|
| `tenant_placement_nid` in projected `mm/slub.c` | present, at the `slab_alloc_node` anchor |
| in projected `mm/page_alloc.c` | 3 sites |
| in projected `mm/migrate.c` | migration target |
| functions lowered | 19 (`raw/cross-policy-W3b-1626x`) |

`raw/cross-policy-W3-1626q` is the cruder literal family (16 functions) and
remains valid as a second point, but `W3b` is the one that matches the todo's
description: slab, page cache, network buffers, page tables, plus reclaim and
migration, all placed by one per-cgroup declaration.

The frozen image has no distinct second-node placement observation. Earlier
claims here that a declaration is installed/correct,all reads fold away or
all overrides are a harmless no-op were unsupported. A constant0 operand in
one retained object does not establish global deadness or source completion.
The later1919 actual exported-root IR contains the policy field read;other
source paths consult it outside CONFIG_NUMA. Valid node authority and
storage/holder closure remain open;no W3 installation has been established.
The prior object observation remains historical evidence,not a proof that
configuration is the only remaining requirement.

### The build really is inside the scope the version is published into

Checked end to end in the harness, because "published" and "published where
the work runs" are different claims:

| Step | Where |
|---|---|
| loader publishes into `case4-<application>` | `image-link --cgroup /sys/fs/cgroup/case4-build` (the application here is `build`) |
| the cgroup is created before the loader runs | `mkdir -p /sys/fs/cgroup/case4-controller /sys/fs/cgroup/case4-build` |
| the build controller joins it | the build subshell writes `0 > /sys/fs/cgroup/case4-build/cgroup.procs`, then runs `/compile-workload.py` |
| its children stay in it | cgroup membership is inherited across `fork`/`exec` |

So the process that sets the lease (and its `preexec_fn` children) is inside
`case4-build`, which is the scope the loaded version applies to. Neither arm
needed a change for this; it was already right, and it is now recorded rather
than assumed.

### Pre-flight state of the W2 arm (what is checked before it runs)

| Item | State |
|---|---|
| package | `raw/w2-package-20261125/package`, 31 entries over 31 single-function objects, 73 frame lines total |
| tier field | all 31 `auto`; the arm passes `--load-verified-tiers`, so the loader keeps each entry's real verdict and the manifest records the verified/trusted split |
| scope | build controller and its children inside `case4-build`, the cgroup the loader publishes into |
| lease | set on the build controller, one minute earlier in each child; verdict recorded, not enforced |
| site check | `w2-sites-config.json` covers all 31 functions (62 requests) |
| layout | `task_struct` 163 shared / 0 moved; `sk_buff` 12 / 0; `bio` 16 / 0; `request` fields appended |

Nothing in this list is assumed from source text: each row was read out of an
artifact (the package's own `image.tsv`, the lowered IR, the packaged
objects, or the harness's own script text).

### The package is internally consistent (checked, not assumed)

Before the arm runs, every entry was resolved against the artifacts it names:

| Check | Result |
|---|---|
| entries in `image.tsv` | 31 |
| every `object-N.o` exists | yes |
| every `frames-N.tsv` exists | yes |
| entries needing a trap table | 1 — `__bio_clone` (it takes a `list_head *` and uses `container_of`) |
| packaged functions present in the 31,692-entry baseline export | **31 of 31** |

The last row matters for the site check: if a packaged function were absent
from the baseline export, job 1655 could only report a partial verdict set
while looking complete. All 31 resolve, so 1655's report will cover every
function that can be loaded.

### Two job-configuration defects, found while blocked

Both were in my own queue entries, and both would have wasted a slot:

1. **1647 and 1655 were the same command.** Both were
   `sites replay --config w2-sites-config.json`, so the 62-request site
   verdict would have been computed twice and one of the two rows would have
   looked like a second, independent result. 1655 is removed; 1647 stays and
   now runs once.
2. **The lease arm was queued with one pair.** Every earlier cohort in this
   case study needed five pairs before a median meant anything (one pair gave
   -0.311 s and the next gave +0.303 s on the same version), and a one-pair
   arm cannot separate a policy effect from host noise. Job 1654 (one pair) is
   removed; **1656** replaces it with `--switch-pairs 5`, which plans ten arms
   in alternating order (`pair-00-image, pair-00-upstream, pair-01-upstream,
   pair-01-image, …`) and passes `--build-lease-ms 300000` into every one.

The new arm is gated on 1648 (the earlier next-three site replay) so that the
timed cohort does not co-run with another guest.

### The wake inheritance, read out of the packaged object

The claim "a forked child gets the lease" rests on `try_to_wake_up`, so the
emitted code was read rather than the source:

```asm
10: if r0 == r7 goto LBB0_5        ; r0 = waker (current), r7 = wakee: skip if same task
11: r1 = *(u64 *)(r0 + 0x2d0)     ; waker->task_lease_deadline_ns
12: if r1 == 0x0 goto LBB0_4       ; waker holds none: nothing to pass
13: r2 = *(u64 *)(r7 + 0x2d0)     ; wakee->task_lease_deadline_ns
14: if r2 != 0x0 goto LBB0_4       ; wakee already has one: keep it
15: r2 = *(u64 *)(r0 + 0x9f8)     ; waker->task_lease_request_id
16: *(u64 *)(r7 + 0x9f8) = r2
17: *(u64 *)(r7 + 0x2d0) = r1
```

Both conditions the source promises are in the machine code: the waker and
wakee must differ, and the wakee must hold no deadline. So the copy never
overwrites an existing lease, and a task that has just been forked (whose
lease `copy_process` zeroed) takes the waker's.

### A requested function that never emitted — and why the path survives anyway

`blk_kick_flush` was requested and is listed as
`requested_not_emitted`: it has no standalone body in the bitcode (fully
inlined), which is the same shape as `sk_init_common` in the socket layer.

That looked like a lost policy path, because the flush-inherit line lives in
it:

```c
blk_rq_init(q, flush_rq);
list_for_each_entry(rq, pending, queuelist)
        blk_rq_inherit_request_deadline(flush_rq, rq->request_deadline_ns,
                                         rq->request_id);
```

But its only caller is `blk_flush_complete_seq`, which **is** packaged, and the
inlined body is in that object:

```asm
135: r3 = *(u64 *)(r8 + 0xf0)   ; pending request's deadline
139: *(u64 *)(r8 + 0xf8) = r3   ; flush_rq's id
140: *(u64 *)(r8 + 0xf0) = r2   ; flush_rq's deadline
```

So the flush request inherits the earliest pending request's lease, in the
packaged code, even though `blk_kick_flush` has no entry of its own. A
`requested_not_emitted` row is therefore worth checking per case rather than
read as a missing behaviour — here it is inlining, not absence.

## Job 1653: a correct run that will read as over budget (USECASE, 2026-11-25)

The W2 item 19 replay (62 requests = 31 functions x original/w2) was submitted
with `--memory-gib 4` while its guest requests `-m 6144`. The queue budget is
observation-only (`tools/jobs memory_budget`: no rlimit, no cgroup), so the boot
is not blocked, but the job's own record will report
`aggregate_budget_exceeded` on a healthy run. 1658/1659 were submitted at 8 GiB
for the same 6144 MiB guest, and 1660 at 12 GiB for two arms.

Separately, the job spends its first minutes in `tools/kvm_guest`'s admission
loop, which waits for `available - 12 GiB >= guest + 1 GiB` (19.4 GiB for a
6144 MiB guest) in 10 s steps. That loop is why a job can show 0% CPU with no
QEMU child and still be healthy; other workstreams' guests are what hold it back.

Neither point changes what the verdicts mean; both change how the job's resource
record must be read.

## W2 item 19: 11 of 31 candidates verify, and 6 regress (USECASE, 2026-11-25)

Job 1653, 62 requests (31 functions x original and w2), one guest, all 62
returned. Verdicts are paired through `inputs/plan-000/origins.json`, which
maps each object back to its `-original` or `-w2` request id, so a pairing is
not inferred from order:

| (original, w2) | count |
|---|---:|
| rejected, rejected | 13 |
| verified, verified | 10 |
| **verified, rejected** | **6** |
| rejected, load_infrastructure | 1 |
| incomplete, verified | 1 |

**11 of 31 w2 candidates verify, 19 are rejected, 1 does not load at all.**
Six candidates lose a verdict the original function had:

| Function | original | w2 | w2 diagnostic |
|---|---|---|---|
| try_to_wake_up | verified | rejected | R0 invalid mem access 'ptr_or_null_' |
| pick_next_task_fair | verified | rejected | R2 invalid mem access 'mem_or_null' |
| sk_alloc | verified | rejected | R0 invalid mem access 'scalar' |
| blk_mq_sched_dispatch_requests | verified | rejected | R1 invalid mem access 'untrusted_ptr_or_null_' |
| attempt_merge | verified | rejected | R6 invalid mem access 'mem_or_null' |
| bio_attempt_back_merge | verified | rejected | R1 type=scalar expected=percpu_ptr_ |

The one apparent gain, `bio_reuse`, is not a gain on inspection. Its original
record reads `status: incomplete` only because the verdict file carries no
`status` field (`sites.py:193` defaults to `incomplete`); the same record holds
`load_error: -28`, `verified_error: -28` and `control_status: rejected`, i.e.
the original run itself failed to load with ENOSPC, not a verifier rejection.
So the pair is "original failed to load, w2 verifies" — a usable entry that
the original arm never produced, but the verify counts must not be read as the
original having been rejected by the verifier. The ten functions verifying on
both sides (`sched_rq_cmp`, `blk_insert_flush`, `blk_rq_init`, `submit_bio`,
`bio_init`, `bio_reset`, `__bio_clone`, `__blk_mq_free_request`, `bio_uninit`,
`blk_mq_free_request`) carry no admission difference.

### A named packaging defect in `__tcp_transmit_skb`

Its w2 object fails before the verifier: `ldimm64 failed to find the address
for kernel symbol
'__wk_literal_2F776F726B7370616365732F73746F72652F74726565732F656469742D6C6F6F702D6E61746976652F7261772F63726F73732D706F6C6963792D5732726563656976652D313632366B2F70726F6A656374696F6E2F6E65772F6E65742F697076342F7463705F6F75747075742E63'`,
i.e. `__wk_literal_` + the hex of
`/workspaces/store/trees/edit-loop-native/raw/cross-policy-W2receive-1626k/projection/new/net/ipv4/tcp_output.c`.
`tools/componentizer/whole_kernel/batch_units.cpp:239` builds that name from
`getSourceFileName()`, which for a projection unit is the **transient** staging
path, so the literal's linker name embeds a build directory and cannot resolve
as a kernel symbol.

The name alone is not fatal: `block__bio.o` carries the same path-named
literals for `block/bio.c` and `bio_init`/`bio_reset` verify. It is fatal where
the literal must resolve as a kernel symbol at load. Left as a recorded defect
rather than repaired here, since it accounts for 1 of 31 and the W2 admission
result above does not depend on it.

Reading this result plainly: as packaged, W2 is not a candidate set that can be
published as a whole. 11 verified entries would publish; 6 of them would be
strictly worse than the original on the site check, which is exactly the
question item 19 exists to answer.

## The W2 lease arm's setter loads as a trusted entry (USECASE, 2026-11-25)

`__x64_sys_prctl` is entry 31 of the W2 package (`package/image.tsv:31`) and is
the one function there that handles `PR_SET_APPLICATION_REQUEST (82)`. Its w2
**verified** body is rejected by the item 19 replay:

- `__x64_sys_prctl-original`: `program must be sleepable to call sleepable
  kfunc strncpy_from_user`
- `__x64_sys_prctl-w2`: `R1 invalid mem access 'ptr_or_null_'`

That is a rejection of the eBPF body only. The candidate arm published it as a
**trusted** entry and loaded it: `loaded __x64_sys_prctl trusted 8 12892`
followed by `jit __x64_sys_prctl 8 ffffffffa0000000 4096 btf_function 0`. So the
setter is in force in the candidate arm — trusted tier runs the native body —
and the lease can be accepted there. Final publication tally, from the last
`functions` line of the candidate's own publication output:

```
functions   verified 11   trusted 19   native 0   pipeline_bugs 1   refused 0
```

11 + 19 + 1 = 31, which matches the item 19 replay exactly: the 11 admitted
candidates run as verified, the 19 rejected bodies run as trusted, and one
(`__tcp_transmit_skb`, the unresolvable path-named literal) is a pipeline bug
that never enters the table.

Two consequences for reading the arm's numbers:

1. **The control arm's `-EINVAL` is the documented correct answer.**
   `experiments/perf/attribution/compilation.py:52-55`: "before the version
   that handles command 82 is published the kernel answers -EINVAL, which is the
   control arm's correct answer, not a failure of the build". Pair-00 image
   recorded `returncode -1, errno 22, accepted: false` and its build still ran
   to rc 0 with integrity intact.
2. **`accepted: true` in a candidate arm is the witness its setter was in
   force.** The runner records the verdict in `lease-verdict.json` but does not
   raise on `accepted: false` (`application_cases.py:1602-1607`), so a candidate
   arm must be checked for `accepted` rather than assumed to have leased.

Separately, the earlier five-pair cohort quoted as the lease arm (job 1647,
`20261125-will-agent-freetopcs-five`) has **no `--build-lease-ms` at all** and
wrote no `build-metrics.json`/`lease-verdict.json`. Its +0.465 s pair delta is
a build-time comparison under a published package; it is not a lease result and
is not evidence about lease behaviour either way.

## Job 1654 as submitted cannot measure the lease: candidate arms hang (USECASE, 2026-11-25)

Named bug, so the maintainer's rule allows a re-run. The 5-pair lease arm
(`--build-lease-ms 300000`, package `w2-package-20261125/package`, 2,048 MiB
guest) fails in every **candidate** arm and succeeds in every **control** arm:

| arm | package | publication-return | raw dir |
|---|---|---|---|
| pair-00-image (control) | none | 0 | written |
| pair-00-upstream (candidate) | w2 package | **never reached** | **none** |
| pair-01-image (control) | none | 0 | written |
| pair-01-upstream (candidate) | w2 package | **never reached** | **none** |

The candidate reaches `COMPONENT_PHASE before-publication`, then goes silent
until `guest console inactive for 600s` kills the boot. `/output` shows the
services ran fine (nginx 18,014 req/s, pgbench 894 tps, all three
`*.client-rc` = 0) and the publication itself succeeded:
`loaded __x64_sys_prctl trusted 8 12892`, final tally
`verified 11 / trusted 19 / pipeline_bugs 1`. What never appears is
`/output/build-controller.rc`, `/output/build.done`, `/output/build-controller.stdout`
content, or `/output/build-start.uptime`.

`case4-hold.sh` waits on exactly those:

```sh
while [ ! -e /output/build-controller.rc ]; do /bin/busybox sleep 0.05; done
...
while [ ! -e /output/$app.client-rc ]; do /bin/busybox sleep 0.05; done
```

so the hang is the build controller never reporting. The candidate runs the
build inside `image-link --cgroup /sys/fs/cgroup/case4-build ... -- /bin/busybox
sh /scoped-services.sh` (the control runs it directly), i.e. the **published**
`__x64_sys_prctl` is in force on the very cgroup that runs the build, and
`compile-workload.py` hangs before writing its first line.

Two facts make this a W2-package bug rather than a host one:

- `layout-classes-w2.json` says `task_struct` needs the **epoch** strategy
  (2624 bytes new vs 2560 old), and `task-lease-epoch/README.md` states the
  adapter "is not wired into `dup_task_struct`/`free_task` yet: the two hooks
  are written but nothing calls them". So the setter's
  `me->task_lease_deadline_ns` / `task_lease_request_id` writes and the epoch
  population have no installed carrier behind them.
- The control arm, with no package published, runs the same build to rc 0 in
  30.5 s.

Conclusion: 1654's numbers cannot be used, and the 11 verified entries were
never measured under load. The re-run has to fix the build controller hang
first; measuring pair deltas from these four arms would compare two healthy
controls against two dead candidates.

### The bug is the lease, not the package

Two cohorts differ in one flag. Both publish the same kind of table package, both
use `--switch-application build`, both run the 2,048 MiB guest, both put the
build under `image-link --cgroup`:

| cohort | package | `--build-lease-ms` | candidate arm writes `build-controller.rc`? |
|---|---|---|---|
| 1647 (`20261125-will-agent-freetopcs-five`) | yes | **absent** | **yes** |
| 1654 (`20261125-will-w2-lease-five-pairs`) | yes | **300000** | **no** |

So the published W2 package alone does not hang the build: 1647's candidate
published a package and its build controller finished. What differs is that
1654 asks for a lease, which makes `compile-workload.py` call
`prctl(82, deadline, id, 0, 0)` on itself and `fork_leaser`'s `preexec_fn` call
it again in every forked child. In 1654 the build controller then never writes
`/output/build-controller.stdout` content, `/output/build-controller.rc` or
`/output/build.done`, and `case4-hold.sh` waits on exactly those until the
600 s console timeout.

That is consistent with the setter being trusted (native body, so it should work)
but the **epoch carrier it writes not being installed**: `task_struct` needs the
epoch strategy and the adapter's own README says its `dup_task_struct`/`free_task`
hooks are "written but nothing calls them". A child created by `fork` inside the
build gets a fresh task struct; if the setter's fields are not carried there, the
prctl path is the first place the mismatch shows.

Named bug for the re-run: **the lease path hangs the build controller on a
published task_struct-epoch package.** Fix that (or run the lease cohort without
`--build-lease-ms` and state that it measures publication, not lease) before
spending ten more boots. Reporting pair deltas from 1654 as submitted would
compare two healthy controls against two dead candidates.

## Item 23: what each policy can and cannot be measured under the freeze (USECASE, 2026-11-25)

Three of item 23's four policies have a source-level answer and a measured
answer that differ, and the difference is always the same: the frozen image
lacks the configuration the policy is about. Recorded here so no later reader
takes a source-level result for a measurement.

| policy | in the frozen image | what a measurement needs |
|---|---|---|
| **W2** request deadline, end to end | publication only, and it does not survive a run: five separate boots of the package published `linked 29` and each one WARNed in the compiled `tcp_recvmsg_locked` ("TCP recvmsg seq # bug") and never reached `CASE_REALTIME_END`; in the 5-pair cohort every candidate arm is rc 1 `guest incomplete` against a clean rc 0 control. See `uc2-agent-self-change/will-agent-20261124/case2-result.md`. | the per-task lease *adapter* needs `CONFIG_LINK_MIGRATION`, which the frozen configuration does not define, so `task_lease_epoch.c` compiles to stubs and the lease arm (job 1654) hangs on the lease path |
| **W3** tenant kernel-memory placement | partial source only. Frozen NUMA off prevents distinct two-node observation;current policy reads are not all compiled away. Default page routing,node authority,population/holders and ownership remain incomplete | Frozen configuration unchanged;no placement run. CONFIG_MIGRATION excludes migration target but not unchanged reclaim. Component source observations and limits are recorded below |
| **W1** parallel directory operations (not merged) | not in the image | its own lowering and a run |
| **ext4 block allocation** (single component) | measured: the r4 policy arm moves extents 106→68 and 19→13 | nothing further |

`w3-two-node-requirements.json` holds the full list and the configuration
lines it reads from; the consequence is that **any W3 number under this freeze
would be the source's intention, not an observation**, so none is claimed.

## W2 source correction: scheduler adjacency is not request ownership (2026-11-26)

The receive-layer source copied `current`'s lease to a different task in
`try_to_wake_up` and copied `prev`'s lease into the selected task in
`pick_next_task_fair`. Neither boundary identifies a shared request: a timer,
lock releaser or unrelated task can wake a sleeper, and consecutive tasks can
belong to different tenants. The wakeup copy also preceded the target task's
existing synchronization and did not require a successful wake. A zero lease
on the recipient does not establish ownership. These are source defects, not
claims about the cause of an earlier guest failure.

Both source hunks are removed. A task's own lease already remains stored while
it sleeps or is descheduled. Future packages omit the two retained scheduler
objects so they do not reintroduce these copies; old packages, logs, compiled
objects and measurements remain unchanged. Explicit carrier transfers in bios,
skbs and writeback work remain separate incomplete source work. No scheduling
priority implementation, per-byte TCP attribution, worker lease lifetime or
installed side storage follows from this correction.

The focused source confirmation lowers the now-unchanged scheduler roots using
the existing producer and the same receive-layer header projection. It does
not load or publish W2, start a guest, change the image or alter any benchmark.
The existing W3 NUMA/migration configuration limitations still apply.

Job 1782 (`trials/1795678723572376286`) completed 0. Both
`try_to_wake_up` and `pick_next_task_fair` emitted compiled objects, with no
requested root missing. Their projected C files are byte-identical to the
pinned kernel files; the receive-layer projection still supplies its carrier
headers. This confirms source removal and existing lowering only. Evidence is
in `source-results/W2-1782`; no W2 runtime result is added.

## W2 source correction: a TCP read is not a request boundary (2026-11-26)

The receive source overwrote the current task's explicit lease whenever its
current skb had a nonzero aggregate deadline. TCP reads can span segments and
application requests, and MSG_PEEK traverses the same copy path without consuming
the bytes. Coalescing retains only one earliest aggregate marker; it does not
identify the request whose bytes the application is processing. Nor did the
copy clear or restore the task lease at a defined request boundary. Consequently
an old or different socket marker could replace the explicit application lease.

Remove that implicit skb-to-task copy, as with unrelated scheduler neighbors.
The task's explicit lease remains the source for its subsequent work. Future
packages omit the now-unchanged tcp_recvmsg_locked root as well as the two
unchanged scheduler roots; all historical packages and outcomes stay retained.
Socket/skb aggregation alone is not complete receive-to-response attribution.
Application request lifetime, stream attribution and installed carrier storage
remain open; this correction adds no new hook, storage design or runtime check.

The focused producer proof is specified in w2-receive-ownership-plan.json and
lowers one original tcp.c root with the existing carrier header projection.
It is a source diagnostic, with no new guest or performance claim. In particular,
removing this source copy does not establish the cause or repair of the earlier
compiled TCP sequence WARN, which remains an observed historical failure.

Job1815 (`trials/1795699998335622023`) completed0: the existing producer
emitted tcp_recvmsg_locked with no requested root missing. The normalized
projection has no receive copy; tcp.c still has the separate sendmsg marker
hunk, so the entire C file is not byte-identical to the kernel file. Carrier
headers also remain changed. Compiler logs and source/result receipts are in
source-results/W2-1815. No ordinary verifier load or KVM test was performed.

## W2 source correction: folio waits retain task ownership (2026-11-26)

The removed request-pagecache.patch copied the current task lease into extra
wait_page_queue fields, then wrote the snapshot into the waiting task from
wake_page_function when its deadline was zero. A synchronous waiter retains
its own task fields while asleep; this needs no added wait-entry storage or
wake-side write. It also does not establish ownership for a different task or
for shared/asynchronous folios.

The extra fields were initialized only in folio_wait_bit_common. The same
wake_page_function is used by softleaf_entry_wait_on_locked, whose stack wait
entry did not initialize them. That is a source completeness defect under
CONFIG_MIGRATION, not a reproduced frozen-image fault (migration is disabled).
Remove the redundant fields and both cache modifications, keeping the original
lock, release/acquire flags, bit handoff, list removal and reference protocol.

The active W2cache projection now contains original pagemap.h and filemap.c;
future packages omit both obsolete cache bodies alongside the three earlier
unchanged scheduler/receive roots. Historical patches are preserved in git,
and old objects, layouts and raw run outcomes remain untouched. No claim is
made about the earlier TCP WARN or an implemented async request policy.

The focused source proof is specified by w2-folio-wait-ownership-plan.json and
uses the existing producer for mm/filemap.c only. It adds no guest, hook,
runtime check, side table or new storage design. Installed task/carrier state,
async folio identity and the full deadline scheduler remain unresolved.

Job1821 (`trials/1795701306301447869`) completed0. Both requested roots,
folio_wait_bit_common and wake_page_function, emitted compiled objects with no
missing root. Projected include/linux/pagemap.h and mm/filemap.c are each
byte-identical to the pinned source. The other W2 carrier headers still differ;
this is not an unchanged full layout or runtime policy claim. Source receipts,
normalization and compiler logs remain in source-results/W2-1821.

## W2 source correction: clearing the explicit task lease (2026-11-26)

The setter documents deadline arg2=0 as clearing the lease, but previously
stored arg3 as the task request id even then. This could leave a nonzero stale
identity in the empty-lease state. The proposed source now clears both fields
when arg2 is zero; a nonzero deadline still stores the caller's arg3 unchanged.
The existing arg4/arg5 validation and all other prctl cases remain unchanged.
This normalizes the state transition, adding no new validation or runtime
safety gate. Empty constructors and block aggregate recomputation already
clear both fields.

The focused existing-producer confirmation uses the __x64_sys_prctl root in
kernel/sys.c only (w2-lease-clear-plan.json). It is a source diagnostic, not
installed task storage or an executed request lifecycle. An application still
must declare the boundary at which it clears or replaces its lease; no expiry,
implicit network boundary or worker ownership is inferred by this correction.

Job1825 (`trials/1795701785763291495`) completed0. The existing producer
emitted __x64_sys_prctl with no requested root missing. Compiler/projection
logs and receipts are in source-results/W2-1825. This confirms lowering of the
source transition only; it is not an executed clear/set or storage-lifetime
test and introduces no new W2 performance result.

## W2 CPU source: request ordering within a selected leaf queue (2026-11-26)

request-deadline-scheduler.patch consumes the owning task's explicit deadline
at pick_next_entity, shared by scheduling and wake-preemption selection. It
first keeps ordinary EEVDF selection and delayed dequeue. A selected group
entity, protected current slice or chosen next buddy is retained. Otherwise,
current and tree entries compete only when on-rq, not delayed, leaf tasks and
EEVDF-eligible. The earliest nonzero application deadline wins; ties retain
the existing best. If none is marked, the original choice remains unchanged.

The patch never repurposes sched_entity.deadline: application deadlines are
absolute monotonic values read from each task's own source lease fields. No
lease is copied to another task. Existing rq locking, group/bandwidth choice,
virtual-time state, runqueue tree and object references remain unchanged.
It introduces no storage, allocation, wake placement hook or safety gate.

This is a deliberately limited CPU boundary, not global EDF, a complete
hierarchical deadline scheduler or an end-to-end guarantee. Ineligible tasks
and protected/buddy/group constraints can delay a leased task. The local tree
scan is linear under the existing rq lock and its cost is unmeasured. Installed
lease storage and complete inlined-holder closure remain unresolved; the
listed roots are lowering diagnostics, not a complete publication set.

The existing prepare.py source path gains only a W2cpu selection; it lowers
the same fair.c translation unit through the existing producer. The requested
roots cover the selection helper and its direct scheduling/wakeup/server
holders, with any non-emitted roots recorded explicitly. No guest, package,
ordinary verifier admission, image build or benchmark change is made here.

Job1826 (`trials/1795702222124287050`) completed0. All five requested roots
(pick_next_entity, pick_task_fair, pick_next_task_fair, wakeup_preempt_fair and
fair_server_pick_task) emitted compiled objects, with no requested root missing.
Source projection and compiler receipts are in source-results/W2-1826. This
is focused lowering of these roots, not proof of complete holder closure,
normal verifier admission, installed fields or CPU/request latency. The local
linear scan cost and missing ancestor-group priority propagation remain limits.

## W2 packaging inputs follow the corrected source (2026-11-26)

The existing package consumer still selected old recvmsg/filemap lease adoption
objects, the old setter, and no new CPU selection layer. Its default source list
now omits those obsolete roots and uses the1826 CPU projection and1825 setter
projection. Retained historical packages and results stay unchanged.

The same consumer passed the projected staging C filename to the producer,
which is the source-identity class already visible in the historical
__tcp_transmit_skb literal import failure. It now passes the canonical kernel
source filename with the existing projection overlay, as the single-function
producer does. It also uses the existing original=True path so only original
unchecked field facts are carried into a changed body; no added-field contract
is granted. The record now says compile=true because this path calls the C
frontend; it never meant image/Native compilation.

The focused package confirmation selects kernel/sched/fair.c only and is
specified by w2-cpu-package-plan.json. It is compilation/binding/package work,
not publication, normal admission, installed task storage or a rerun of any
historical guest. Actual unavailable imports, non-emitted roots or source
failures will be retained without altering the frozen tools or permissions.

Job1829 completed0: the CPU-only package contains five bound text targets,
all tier auto. The original field-fact path and canonical logical source identity
were used. Frontend/lowering/binding receipts and the package manifest are in
source-results/W2-1829. This is not ordinary verifier acceptance or execution.
The next standalone diagnostic pairs each of these roots with its original
in w2-cpu-sites-config.json. It performs verify-only loading; task-state
population, complete holder closure and publication are separate unresolved
inputs, so a successful load will not trigger W2 execution.

## CPU component normal and site loads (2026-11-26)

Job1830 completed0 with all ten original/candidate verify-only requests.
No function body was published or executed by the diagnostic. Outcomes:

| Function | Original ordinary | Candidate ordinary | Candidate first cause | Candidate site |
|---|---|---|---|---|
| pick_next_task_fair | verified | rejected | -13 at2767: R2 invalid mem access 'mem_or_null' | rejected (1 failures, 1515 pending) |
| pick_task_fair | verified | rejected | -13 at23: R9 invalid mem access 'rcu_untrusted_ptr_or_null_' | rejected (2 failures, 52 pending) |
| fair_server_pick_task | verified | verified | none | rejected (3 failures, 1 pending) |
| wakeup_preempt_fair | rejected | rejected | -13 at4: R8 invalid mem access 'rcu_untrusted_ptr_or_null_' | rejected (1 failures, 180 pending) |
| pick_next_entity | rejected | rejected | -13 at514: R1 invalid mem access 'trusted_ptr_or_null_' | rejected (1 failures, 694 pending) |

The two pick-task roots lose their original ordinary acceptance. The wakeup
and selection-helper originals were also rejected, so those are not new
regressions. The fair-server wrapper alone verifies, but its report finds
three new_relaxation_site correspondence failures (one load, two call-note
options) and one pending coverage premise; it grants no replacement premise.
This report is not proof that the unchanged wrapper source is semantically
wrong. It also does not show that its Native callee executes the new CPU
selection implementation when the other bodies are unavailable.

All normal log15, original controls, source/BTF notes, unresolved premises and
receipts are in source-results/W2-1830; full raw output is at
`/workspaces/store/trees/edit-loop-native/raw/W2-cpu-sites-20261126`.
Conclusion: this source proposal compiles and binds, but does not form a
complete admitted component. No W2 publication, trusted fallback, timing run
or repeated guest is performed. No new guard, verifier exception or contract
permission is added. Installed task-field population/lifetime and complete
holder closure remain separate unsatisfied requirements.


## W3 source correction: bulk slab allocation bypassed the declaration (2026-11-26)

Question: does the declared tenant node reach batch allocation, as well as
single-object slab_alloc_node? It did not. kmem_cache_alloc_bulk_noprof
consumed arbitrary local objects from alloc_from_pcs_bulk, and its fallback
__kmem_cache_alloc_bulk used refill_objects or passed NUMA_NO_NODE to
___slab_alloc. Neither traversed the existing tenant lookup at slab_alloc_node.
This corrects the earlier source-complete/full-family description: a lookup
at the single-object anchor is insufficient for bulk or already-held sheaves.

Source06cc4eb047 extends the existing tenant-reclaim-migration.patch. An
undeclared tenant keeps the original bulk cache/fallback selection. A declared
tenant skips the shared per-CPU bulk cache and uses the existing per-object
slow branch with its preferred node, original GFP flags and original failure
cleanup. Outer KFENCE, object initialization/accounting and all-or-nothing
failure paths stay in place. This adds no node validation, eligibility
restriction, __GFP_THISNODE override, storage field or kernel/image edit.
The existing original branch is reused; no parallel allocator is introduced.

Setup: frozen kernel c6426300d83284b1a41d6fc039ca20944912e017 and existing
producer, W3b projection plus only mm/slub.c lowering, AS12GiB,23GiB available
before submission.1898/trial1795720142719283124 ran the committed source
through prepare.py and runtime.link.source_proposal.prepare(lower_only=True).
There was no guest or image build. Patch application and dry-run were0 before
submission. The complete retained frontend/lower logs, normalized patch,
projected inputs, function results, request, queue receipt and memory record
are in [source-results/W3-1898](source-results/W3-1898/result.json).

| Observation | Result |
|---|---|
| Queue/producer return code | 0 |
| Configured mm/slub.c frontend and lowering | successful |
| Requested roots | all15 compiled,none missing (source diagnostics,not whole-image coverage) |
| Bulk roots | kmem_cache_alloc_bulk_noprof and __kmem_cache_alloc_bulk compiled |
| Original single-object/sheaf roots | retained in the same15-root producer result |
| Normal verifier/site admission | not run |
| Guest/publication/layout/NUMA placement | not run |

Limits: the frozen configuration has no NUMA placement experiment. Compilation
does not establish that new memcg fields are installed or populated, that a
declaration names a valid/allowed node, or complete tenant ownership/lifetime.
The cache and fallback lookups may observe distinct concurrent declarations;
no atomic policy update is claimed. Existing prefilled/held sheaves can still
supply previously placed objects, and asynchronous owner attribution is not
closed. Routing a declared bulk request through the existing object loop can
cost throughput; no performance result is claimed. Reclaim preference remains
unimplemented. The earlier literal-node family and all raw results remain
historical evidence, not a second installed policy. Conclusion: one concrete
bulk source bypass is corrected and lowers with the existing producer; W3 is
still source-only and incomplete as an installed end-to-end placement policy.


## W3 source correction: shared-pool prefill and direct refill (2026-11-26)

Question: does the declared-node source reach regular sheaf prefill/refill,
which can bypass the bulk entry corrected in06cc4eb047? Regular prefill
selected an existing PCS spare or barn sheaf without a node declaration.
Its refill_sheaf then called refill_objects directly, whose first partial
lookup and new_slab input were always numa_mem_id. The existing bulk-only
correction did not redirect either path.

Sourcec24d0c47b2 extends the same tenant-reclaim-migration.patch. A declared
regular prefill follows the original fresh alloc_empty_sheaf path, while the
undeclared shared-pool path and original zero/oversize behavior remain.
The common refill_objects selects the declared node for its first partial
lookup and new-slab input; absent a declaration,it retains numa_mem_id.
The original spinning-flags rejection precedes the new lookup. Existing
min/max accounting, partial fills, remote fallback, GFP and cleanup remain.
No new allocator, field, validation check, __GFP_THISNODE restriction,
node eligibility filter or kernel/image change is introduced.

Setup: frozen kernel c6426300d83284b1a41d6fc039ca20944912e017 and existing
W3b producer,only mm/slub.c,AS12GiB,23GiB available. Dry-run and patch apply
were0 before submission.1899/trial1795720561003778106 ran the committed
source through the existing prepare.py/source_proposal lower_only route.
[Full retained evidence](source-results/W3-1899/result.json) includes the
frontend and lower logs,normalized patch,flat projected inputs,all emitted
function results,request/receipt,memory record and a16-row result CSV.
No executable object is duplicated into the report directory.

| Observation | Result |
|---|---|
| Queue/producer return code | 0 |
| Configured mm/slub.c frontend | successful |
| Emitted requested caller roots | 15 compiled |
| Requested static refill_objects | not independently emitted; retained as a missing root,not16/16 success |
| kmem_cache_prefill_sheaf / kmem_cache_refill_sheaf | compiled |
| Bulk roots from the preceding correction | compiled in the same result |
| Normal/site admission,guest,publication,layout,NUMA measurement | not run |

Limits: a declaration still needs a valid,eligible,populated cache node and
complete memcg storage/authority/lifetime. The new selection supplies no proof
of these premises and adds no validation for them. Existing remote fallback
is retained,so this is preference rather than strict residence. Already-held
sheaves and previously allocated objects are not moved or relabeled;returns
can still populate shared pools. Independent lookups can observe concurrent
declaration changes;there is no atomic policy update. Frozen CONFIG_NUMA is
off,so configured lowering cannot demonstrate cross-node behavior. Missing
standalone refill_objects output is not an independent verifier or execution
verdict. Reclaim preference and asynchronous owner attribution remain open.
Conclusion: the two additional source bypasses are corrected and15 caller
roots compile;this does not complete installed W3 placement or establish a
performance result.


## W2 source correction: transmission cannot retag queued bytes (2026-11-26)

Question:can an skb keep its existing request aggregate across a later send
or retransmission when its socket serves another request? The old
__tcp_transmit_skb hunk inherited the socket's current lease into a queued skb.
For an skb carrying deadline100/idA and a later socket lease50/idB,the earliest
merge overwrote the old aggregate with50/idB. Transmission does not establish
ownership of those already queued bytes. The native function's comment
explicitly covers both initial transmission and possible later retransmissions.

Source1680b325f6 removes that adoption. Positive payload acceptance still
adds the explicit task aggregate;common header copy/clone/split/shift metadata
paths remain. The future W2 packager omits the obsolete tcp_output adoption
body. Source-identical C with changed headers still needs full layout/holder
closure;the unit remains requested as a lowering diagnostic. No native
sequence,lock,checksum or callback ordering is changed in its source.

Setup:frozen kernel c6426300d83284b1a41d6fc039ca20944912e017;existing W2receive
projection and only net/ipv4/tcp_output.c producer;AS12GiB,24GiB available.
1907/trial1795722498365852568 ran committed source after dry-run0.
[Full retained evidence](source-results/W2-1907/result.json) includes frontend/
lower logs,normalized patch,projected C,compiler result,request,receipt and
memory record. Focused existing package selection for the remaining receive
unit dry-ran0;an initial host-only parser failure missing required--out is
retained separately. No producer or guest was repeated.

| Observation | Result |
|---|---|
| Queue/producer return code | 0 |
| Requested __tcp_transmit_skb | compiled;none missing |
| Projected tcp_output.c vs frozen source | byte-identical |
| Header projection | policy headers,not installed layout |
| Focused package selector dry-run | 0 after correcting parser argument |
| Normal/site,guest,publication,network behavior | not run |

Limits:scalar urgency aggregation is not byte-range/request identity. Socket
declaration/update,stream mixing,lifetime,existing/dynamic field storage and
shared holders remain unresolved. Old packages and TCP sequence WARNs remain
historical evidence;this does not establish their repair or solve literal
binding. C equality and lowering do not prove ABI/behavioral equivalence.
Conclusion:one unsupported cross-request retagging step is removed;W2 remains
incomplete as an installed end-to-end deadline policy.

## W2 receive ownership correction (2026-11-26)

Question: can receive enqueue identify newly arriving request bytes from the
socket currently serving a request? The tcp_data_queue source merged that
socket marker before application framing. An incoming skb marked100/idA and
a socket now marked50/idB became50/idB, despite the old comment claiming
that an already marked segment kept its own identity. Unmarked bytes also
acquired the socket marker without a byte/request boundary.

The receive adoption hunk is removed. tcp_data_queue C is unchanged; the
existing tcp_try_coalesce aggregate propagation remains after successful
byte absorption. This preserves already attached markers and leaves unknown
incoming bytes undeclared. Future package selection points tcp_input.c at
the corrected source diagnostic rather than the historical adoption body.
The old packages and measurements remain historical evidence.

Setup: frozen c6426300d83284b1a41d6fc039ca20944912e017, existing producer,
only net/ipv4/tcp_input.c and its two requested roots; no image or guest.
Command and concrete ownership cases are in w2-receive-enqueue-ownership-plan.json;
the producer dry-run returns0. Compilation is pending the source commit.
No network result, TCP WARN repair, layout/holder compatibility, socket
declaration/framing or complete end-to-end deadline policy is established.
A scalar aggregate still cannot express all request identities in mixed bytes.

Producer result for the receive-enqueue correction: job1913/trial1795724300746987792
completed0, tcp_try_coalesce and tcp_data_queue both emitted, no missing
root. The entire tcp_input source delta is the six retained lines after
successful skb_try_coalesce; tcp_data_queue C remains frozen. Peak sampled
process-tree RSS was 472395776 bytes. Full metadata, logs, projection
and exact source diff are in source-results/W2-1913. Job1912 failed before
producer execution because its request omitted cwd; that original request
and failure receipt remain in source-results/W2-1912. The corrected request
changes that required wrapper field only; no compiler or guest retry occurred.

| Requested root | Existing producer | Runtime/admission |
| --- | --- | --- |
| tcp_try_coalesce | emitted | not attempted |
| tcp_data_queue | emitted, C unchanged | not attempted |

This completes the focused source correction and compilation diagnostic.
The ownership/framing, dynamic fields and full installed-policy limits above
remain unresolved; no network effect or kept case2 gain is inferred.

## W3 source correction: remote charging scope (2026-11-26)

Question: whose declaration steers a worker allocating under an existing
set_active_memcg(B) scope? The old helper always read the worker task's
memcg A, so it selected A even though the kernel explicitly selected B as
the charging scope. In interrupt context it similarly inferred the interrupted
task's tenant, ignoring int_active_memcg. Frozen source references are
mm/memcontrol.c:1093 (active_memcg),:2961 (current_obj_cgroup) and
include/linux/sched/mm.h:477 (scope and caller-held reference).

The proposed getter now lives beside and reuses active_memcg. An explicit
node keeps priority. Otherwise an active scope wins, including a scope whose
declaration is zero; only task context with no active scope falls back to the
current task memcg. An unscoped interrupt keeps NUMA_NO_NODE. The existing
RCU read section and scalar READ_ONCE remain. No scope setter/ref operation
or charge-cache update is added. The disabled-MEMCG identity stub remains.

Setup: frozen c6426300d kernel and existing component producer; changed
memcontrol helper plus allocator/slab callers are lowered together, no image
or guest. w3-active-owner-plan.json records concrete cases and command.
A declaration is a preference,not proof of final objcg charge owner after
reparenting or a transaction across concurrent reads. Existing memcg
population/lifetime,valid eligible node authority,unaccounted/asynchronous
ownership,full compiled closure and reclaim policy remain unresolved.
The new out-of-line helper has no frozen Native identity: source compilation
will not establish that its callers can be bound or jointly published.

Actual producer1914/trial1795724618774991636 returned0 (18GiB available
before submission,AS12GiB unchanged).

| Source unit | Emitted requested roots | Requested but not independently emitted |
|---|---|---|
| mm/memcontrol.c | tenant_placement_nid,mem_cgroup_css_reset | none |
| mm/page_alloc.c | alloc_pages_bulk_noprof,__alloc_frozen_pages_noprof,alloc_frozen_pages_nolock_noprof | none |
| mm/slub.c | 15 emitted roots,full names in result.json | static refill_objects |

System readelf on the actual objects finds a defined tenant_placement_nid
body and UND references from page/slab callers,retained in helper-symbols.json.
This identifies the pending compiled-call boundary;it is not a binding or
admission result. Full unit metadata,source patch,resource records and raw
path are retained under source-results/W3-1914. No compiled objects are copied
into git. Peak process-tree RSS was 2832732160 bytes.
No guest,image,placement gain or end-to-end W3 execution is claimed.

## W3 source closure: inline policy and one allocation-scope accessor (2026-11-26)

1914 exposed16 undefined references to the newly external policy getter.
There is no frozen Native tenant_placement_nid target. To remove that added
call boundary while preserving active-scope selection,the policy getter is
now always-inline. The original active_memcg body moves unchanged from
mm/memcontrol.c to include/linux/sched/mm.h beside set_active_memcg and
int_active_memcg. Its old definition is removed;there is one implementation
shared by original and policy users. memcontrol.h includes that header.

No branch,scope setter,reference acquisition,cache update,node-validation
check or policy contract is added. Explicit target,active scope,task-only
fallback and unscoped-interrupt behavior remain the prior source semantics.
Original get_mem_cgroup_from_mm is requested alongside reset,page and slab
roots so its use of the relocated accessor is compiled too. The inline
policy getter is not counted as a separate emitted root. Plan and dry0 are
in w3-active-owner-inline-plan.json. No guest or image build is requested.

This is a source call-boundary repair. Actual object symbols will determine
whether the extra helper imports disappear;it is not a claim of complete
binding,normal/site admission,layout compatibility or placement. Final
objcg/reparenting ownership,eligible node authority,population and holders
remain open under the frozen non-NUMA image.

Producer1916/trial1795725508934535256 completed0 with the committed926deebec8
source (21GiB available before submission,AS12GiB unchanged).

| Source unit | Actual emitted roots | Independent-root omission |
|---|---|---|
| mm/memcontrol.c | get_mem_cgroup_from_mm,mem_cgroup_css_reset | none |
| mm/page_alloc.c | three requested roots | none |
| mm/slub.c | fifteen emitted roots | static refill_objects |

System readelf on all20 emitted objects finds no undefined
tenant_placement_nid or active_memcg symbol. The16 added policy-helper imports
seen in1914 are absent in this revision. Exact observations and compressed
complete symbol tables are under source-results/W3-1916;the raw producer
outputs remain in the recorded store path. Peak process-tree RSS was
4032909312 bytes. This closes that added source call boundary only;other imports
and complete typed/binding/layout/holder closure remain unverified.
The original charging-scope accessor body was moved byte-identically,not
reimplemented. No normal/site report,guest,image or placement result exists.

## W3 source routing: default page APIs before node normalization (2026-11-26)

Question: does the low-level unspecified-node helper actually see an
unspecified request? The pinned gfp.h:310 wrapper resolves NUMA_NO_NODE to
numa_mem_id before calling the lower allocator;the non-NUMA alloc_pages
wrapper at:329 and bulk macro at:249 pass a concrete CPU node directly.
The policy correctly preserves every concrete caller target,so these
default routes do not consult the declaration at the existing low anchor.
Changing all concrete targets would also replace explicit caller choices.

The actual no-node source API is get_free_pages_noprof(gfp,order) at
page_alloc.c:5275. It now reads tenant_placement_nid(NUMA_NO_NODE) before
normalization:undeclared uses the exact original alloc_pages_noprof call;
declared uses existing alloc_pages_node_noprof. Both keep the original
gfp & ~__GFP_HIGHMEM,order,null return and page_address behavior. The
existing get_zeroed_page_noprof common-helper call remains unchanged.
This step covers those APIs only;other default,page-cache and page-table
allocation boundaries are still unimplemented. No global concrete-node
override,eligibility check,hook or configuration change is added.

The earlier claim that NUMA off makes every policy read disappear or every
node1 override a no-op is withdrawn in this analysis and the existing
w3-two-node-requirements.json. Current bulk/prefill/refill source reads the
policy outside CONFIG_NUMA,and slub.c:441 get_node indexes per_node[node].
This is a source premise gap,no observed runtime fault or safety result.
Absent CONFIG_MIGRATION excludes migration target,not shrink_node reclaim.

Setup: same frozen kernel/config,existing producer and only mm/page_alloc.c
with its three retained roots plus the two default API roots. Source dry0
and patch-apply0 are recorded in w3-default-page-source-plan.json. No guest,
image,normal/site admission or placement result is requested.

Producer1917/trial1795725895048717350 returned0 on source1d8cc75d93
(17GiB available before submission,AS12GiB).

| Requested source root | Actual result |
|---|---|
| get_free_pages_noprof | compiled |
| get_zeroed_page_noprof | compiled;C body byte-identical to frozen source |
| __alloc_frozen_pages_noprof | compiled |
| alloc_pages_bulk_noprof | compiled |
| alloc_frozen_pages_nolock_noprof | compiled |

No requested root is missing. System readelf finds no new policy/accessor
helper UND import in these five objects;complete compressed symbol tables,
source projection metadata and resource logs are retained under
source-results/W3-1917. Peak process-tree RSS was
1584918528 bytes. This is the actual existing producer output,not a
normal/site,binding,layout or guest result. No claim of all-page default
routing,per-tenant final ownership,placement change or task-time gain follows.

## W2 source correction: explicit cgroup-flush initiator (2026-11-26)

Question: what initializes the request marker on an explicit cgroup flush
work item? The current patch used lease.deadline_ns/request_id inside
cgroup_writeback_by_id,while the pinned function and projected declarations
contain no lease local. This is a source inspection finding;no pre-repair
compiler or guest failure is asserted. The older undefined lease record in
writeback_inodes_wb concerns another historical hunk.

The successful-allocation path now copies the initiating task's explicit
request deadline/id with the existing wb_work_set_request helper,as the
other proactive writeback entry paths do. Zero task marker leaves the work
undeclared. This attributes urgency of the explicit flush work,not original
ownership of every dirty folio in the selected cgroup. Allocation failure,
memcg/bdi references,queue flags,completion and returns remain unchanged.
Existing split-copy and worker task-marker save/restore paths are preserved.

Setup: frozen kernel/config,existing producer,only fs/fs-writeback.c and
the existing12 requested roots. Dry0 and concrete cases are retained in
w2-writeback-initiator-source-plan.json;actual emitted/omitted roots will be
recorded after the committed source is compiled. No image or guest.
Task/work storage and population,lifetime,per-folio attribution,application
request boundaries,full holders and normal/site/binding remain unresolved.

Actual producer1918/trial1795726164855504968 returned0 on committed
d944d5e4a3 (23GiB available,AS12GiB);this does NOT validate the changed
cgroup initiator. fs/fs-writeback.c:230-1264 gates that definition on
CONFIG_CGROUP_WRITEBACK. The frozen config has CONFIG_MEMCG=y but
CONFIG_BLK_CGROUP off;init/Kconfig:1127 makes CGROUP_WRITEBACK depend on
both,so the target body is excluded. No configuration or macro is forced.

| Requested roots | Actual result |
|---|---|
| cgroup_writeback_by_id (changed body) | configuration-excluded;not compiled |
| wb_workfn,writeback_inodes_wb,__writeback_inodes_sb_nr,sync_inodes_sb,bdi_split_work_to_wbs,wb_writeback,finish_writeback_work | seven emitted roots compiled |
| wb_check_background_flush,wb_check_old_data_flush,wb_check_start_all,wb_do_writeback | static roots not independently emitted |

The seven outputs are configured producer diagnostics,not twelve successful
root compilations or evidence for the excluded edit. Full metadata,actual
symbol tables,config/source observations and resource logs are retained
under source-results/W2-1918;all twelve requested outcomes enter the existing
source-results.csv. Peak process-tree RSS was
2126401536 bytes. The undeclared-local correction remains source-only;
no normal/site,binding,guest,deadline effect or historical fault repair is
established. The work marker represents explicit flush urgency,not the
original request identity of every dirty folio.

## W3 source routing: new vmalloc backing pages (2026-11-26)

Question: do default vmalloc backing-page allocations reach tenant preference
before the node wrappers normalize an unspecified request? The pinned
vm_area_alloc_pages at vmalloc.c:3632 branches on nid for large-order,
order0 bulk and single-page fallback. Its default bulk-node wrapper resolves
NUMA_NO_NODE before the lower allocator,so the previous lower anchor cannot
recover that intent. One shared helper call now resolves nid at entry to
this common backing-page path,before all three existing branches.

Explicit nodes remain explicit. An undeclared scope keeps NUMA_NO_NODE and
the existing task-mempolicy/default allocation branches. A declared scope
uses the existing node-directed branches without changing GFP bits,orders,
bulk limits,loop termination,retries,partial allocation cleanup,accounting
or mapping protocols. Vmap of caller-supplied pages and existing vmalloc
regions do not enter this new allocation step and are not moved.

Setup: frozen kernel/config,existing producer,only mm/vmalloc.c with the
seven requested common/helper/wrapper roots in w3-vmalloc-source-plan.json.
Dry0 and patch-apply0 precede the source commit. Static omission or backend
failures will be reported as such. No new hook,check,gate or image/guest.
This is backing-page preference,not strict residency,complete metadata or
page-table placement,final charge ownership or a policy transaction. Node
authority,population/layout/holders,normal/site and binding remain open.

Actual producer1919/trial1795726503334471787 returned0 on committed
d0ffd0ead1 (23GiB available before submission,AS12GiB).

| Requested roots | Actual result |
|---|---|
| __vmalloc_node_range_noprof,__vmalloc_node_noprof,__vmalloc_noprof,vmalloc_noprof,vmalloc_huge_node_noprof | five emitted compiled export roots |
| vm_area_alloc_pages,__vmalloc_area_node | not independently emitted |

The actual __vmalloc_node_range_noprof source.bc contains a typed GEP to
mem_cgroup member2 followed by volatile i32 load and nid-minus-one decode,
not only a debug-name occurrence. Its complete compressed LLVM IR and the
selected instructions/type correspondence are retained under
source-results/W3-1919. The producer reports direct_call_closure=false;
this source-level inline policy observation is not a full closure or entry
claim. Actual object symbol tables are also retained;the four selected
helper names have no symbol import in the emitted objects,which alone
would not demonstrate policy execution. Peak process-tree RSS was
1015177216 bytes. No normal/site,binding,layout,guest or placement
result is established. Current node/declaration/population/holder authority
and final charge ownership remain open;existing areas and supplied-page
vmap are outside this source change.

## W2 source state: unused socket declaration (2026-11-26)

After receive/transmit/read socket-adoption removal,the active patches
contain sk_request_deadline_ns/sk_request_id only at their declarations and
constructor zero stores. No setter or consumer remains. This state cannot
provide application framing or request attribution,and retaining it adds a
direct socket layout edit without implemented behavior. The fields and
constructor writes are removed;task/send markers and skb coalescing remain.

Future package selection omits the old sk_alloc constructor body and uses
the new tcp_input source/header projection,so the obsolete receive overlay
is not reintroduced for that unit. Historical inputs/results remain intact.
The sock header and constructor C remain diagnostic inputs to the existing
producer. Source equality will not establish full BTF/layout or holders.

Setup: frozen kernel/config,existing producer,two TUs (sock.c/tcp_input.c),
no image or guest. Command/dry0 in w2-socket-state-source-plan.json. Full
W2 ownership,storage/population,task/skb/bio/work fields and normal/site
admission remain unresolved;no socket interface,network or TCP fault
repair is claimed.

Producer1922/trial1795729097193653795 returned0 on source9d78120a29
(17GiB available before submission,AS12GiB). sk_alloc,tcp_try_coalesce and
tcp_data_queue all emitted compiled objects;no requested root is missing.
Projected include/net/sock.h and net/core/sock.c are byte-identical to
frozen source. The tcp_input diff retains only the existing coalescing
aggregate propagation. Future package dry0 selects that unit from the new
1922 overlay;the obsolete socket constructor selection is absent.

Full metadata,source diff,resource logs and dry record are in
source-results/W2-1922;three actual outcomes enter source-results.csv.
Peak process-tree RSS was 707461120 bytes. Source equality does not prove
Native BTF/ABI or task/skb/bio/work holder compatibility. No full package,
normal/site report,guest or network effect is established.

## W3 source routing: no-lock kmalloc bypass (2026-11-26)

Pinned slub.c:5298 kmalloc_nolock_noprof intentionally avoids regular
slab_alloc_node:the comment at:5345 excludes slab_pre_alloc_hook,fault
injection and KFENCE for trylock compatibility. It uses alloc_from_pcs,
then direct __slab_alloc_node,and can retry once in the next bucket. The
existing W3 regular-wrapper assignment therefore does not cover it.

One call to the shared inline preference helper is added after the original
early context/zero-size returns,before retry. The two allocation branches
and optional bucket retry receive the same chosen node. Explicit nodes
and undeclared scope retain the old value. No regular allocation hook,
GFP bit,validation,lock or retry is added.

Setup: frozen kernel/config,existing producer,mm/slub.c requested roots
unchanged. Dry0/patch0 and concrete cases are in w3-nolock-source-plan.json.
No guest/image. Source compilation cannot prove NMI/RCU compatibility or
valid node authority;normal/site/layout/population/holders and observable
placement remain unresolved.

Actual producer1923/trial1795729351479360070 returned0 on7f18ebb5ff
(23GiB available,AS12GiB). Fifteen requested roots emitted compiled
objects,including kmalloc_nolock_noprof;static refill_objects was not
independently emitted. Actual kmalloc_nolock source.bc and selected
mem_cgroup member2 instruction windows are retained,with policy volatile
read present=True. This is pre-BPF source IR,not runtime
or NMI/RCU context evidence. Full unit/resource metadata,symbol tables and
all16 requested outcomes are in source-results/W3-1923 and the existing CSV.
Peak process-tree RSS was 4952829952 bytes. No normal/site,binding,
layout,guest or placement proof follows;node/owner/population/holders remain open.

## W2 package source selection: send/copy/work participants (2026-11-26)

The existing w2-package RUNS omitted tcp_sendmsg_locked,all skb marker
constructor/copy/split roots and the writeback work/worker source unit.
It selected setter/block/CPU/tcp_input only. Those missing units implement
parts of the source chain already described here,so listing an existing
policy source was not sufficient to include its body in future preparation.

The existing selection now names the current-header send/copy pair and
the retained1918 writeback unit. Only the two network units need this
focused producer step;the work unit already has current-header results
with its seven actual roots and configuration/static omissions recorded.
The existing15 network requests are unchanged,no new algorithm or workload
is introduced. Command and actual dry0 are in w2-send-copy-source-plan.json.

No full package is built,bound or published by this change. The selection
correction is not full caller/holder closure,layout installation or
normal/site admission. Historical packages and their failures remain
unchanged;source metadata and configured omissions must remain explicit.

Actual producer1924/trial1795729619480161499 returned0 on134b828e6c
(23GiB available,AS12GiB). net/core/skbuff.c emitted13 requested roots;
pskb_copy was not independently emitted. net/ipv4/tcp.c emitted its
tcp_sendmsg_locked root. All15 outcomes enter the existing CSV. A host-only
package dry-run of these two units plus the retained work unit returns0
and selects14 network+7 work entries,not all12 requested work roots.

The exact chosen source runs and roots,complete unit metadata,resource
logs and raw path are retained under source-results/W2-1924. Peak RSS was
1779167232 bytes. No full package is compiled,bound or published here.
Participant inclusion does not establish compatible source-layer headers,
complete caller/holder or normal/site/layout/population closure. Earlier
packages and network failures remain unchanged;no safety or deadline gain
is claimed.

## W2 package inputs: retained CPU socket header (2026-11-26)

The selected sources had identical sched.h,skbuff.h,blk_types.h and
blk-mq.h contents. The retained CPU overlay alone still declared the two
retired socket fields after sk_user_data in include/net/sock.h. Other
selected source families used the restored socket header. This source
difference does not by itself establish an emitted ABI error in scheduler
code,but it prevents describing these inputs as one current header family.

Only the existing W2cpu scheduler unit is refreshed through the producer,
using the current tracked patches and original flags/five roots. Its
policy C is unchanged;future RUNS selects the refreshed path. Command
and dry0 are in w2-cpu-input-refresh-plan.json. Prior1830 site refusals
and raw artifacts remain;this step neither repeats their admission nor
turns compilation into a new safety result. No guest or settings change.

Producer1925/trial1795729951747655521 returned0 onb86790603e
(23GiB available,AS12GiB). Allfive requested CPU roots emitted compiled
objects with none missing. Scheduler C is byte-identical to the prior
policy;the projected sock.h now matches frozen source and the other four
common headers match the current send-copy input. Host package dry0
selects the five roots from this refreshed source run.

Actual unit/resource records,source observations,dry output and raw path
are retained in source-results/W2-1925;five actual outcomes enter the
existing CSV. Peak RSS was 1920090112 bytes. This resolves the observed
source-input difference only. No new normal/site report exists;the five
historical1830 site refusals remain unresolved,not passed or replayed.
No full package,layout,BTF/ABI,caller-holder or runtime policy proof is
established by source equality or compilation.

## W2 current package construction attempt (2026-11-26)

After adding send/copy/work sources and replacing the stale CPU header
input,the existing whole-selection dry-run returns0:12 translation units
and50 actual selected entries. This names emitted participants,not every
originally requested static/config-disabled root or a complete holder set.
The next step uses the existing w2-package producer/binder once to construct
a host-side prepared package from those inputs. Command and actual dry
record are in w2-current-package-plan.json. No loader or guest is requested.

Any compilation/binding failure is a preparation outcome,not a verifier
rejection or runtime failure. If a package is produced,it remains unadmitted
and uninstalled:old1830 site refusals,new field population,shared layouts
and complete callers/holders are separate unresolved requirements. Current
normal/site results must not be inferred from old artifacts.

Producer/binder1926/trial1795730187049739595 returned0 on9437cfe6a2.
The final image table has50 rows across12 translation units;all103 files
named by files.json exist. Each unit retained direct_call_closure=false.
The final marker,delivery tables,unit proposal/bound-entry metadata,compiler
logs and resource records are saved in source-results/W2-1926. The existing
CSV adds50 prepared-stage rows,not admitted or executed functions.

Peak observed RSS was1830346752 bytes under the declared12GiB budget;
aggregate_budget_exceeded=false. No loader,publication or guest ran. The
package requests auto tiers;these are not verifier verdicts. In particular,
prior1830 CPU site refusals remain unresolved and there is no current full
normal/site report. A prepared selected-entry transaction does not establish
complete callers/holders,shared layouts,population,request ownership or an
end-to-end deadline policy. Timed case2 cohorts continue unchanged.

## W3 current source-package preparation (2026-11-26)

The existing packager now selects a policy with --policy;W2 remains the
default with its existing marker and source selection. W3b selects the
current memcontrol,page-allocation,slab and vmalloc source layers already
compiled by1916/1917/1923/1919. Its host dry-run returns0 for27 emitted
entries acrossfour units. The two changed shared headers are byte-identical
across these retained input families. Plan and selected roots are recorded
in w3-current-package-plan.json.

This step uses the same canonical source/overlay producer and frozen-image
binder as W2,without a second pipeline,loader or guest. Static internal
helpers are not independently emitted;reclaim has no policy change and
migration remains configuration-excluded. Header equality and preparation
are not complete binding/holder/layout/population,node authority or owner
proofs. No placement observation is possible from distinct NUMA nodes in
the unchanged frozen configuration. Actual preparation outcome is pending.

## W2 package source selection: task creation (2026-11-26)

The current patch already clears both task lease fields in dup_task_struct
after arch_dup_task_struct succeeds. The selected-entry transaction omitted
its entire kernel/fork.c unit,so the source clear path was absent from the
50-entry1926 preparation. Include this existing unit;its two retained emitted
roots are dup_task_struct and copy_process. The retained fork C and four
shared headers are byte-identical to the current source family.

The focused host dry-run selects these two roots;whole selection dry0 now
names52 entries/13 units. It does not change the completed1926 package or
assert52 actually bound entries. Existing producer/binder preparation of
only fork.c is planned in w2-task-init-package-plan.json. This adds no C
checks,stores,layout mechanism,guest or publication. Actual bindings remain
pending. Source selection does not establish complete emitted inline/caller
holders,initialization of existing tasks,ownership or lifetime.

W3 producer/binder1927/trial1795730665316857731 completed0 on5cff4f1f17.
The final image table has27 rows acrossfour units and all57 delivery files
exist. Allfour proposals retain direct_call_closure=false. Unit metadata,
bound entries,compiler logs,delivery tables and actual resource/queue
records are retained in source-results/W3-1927;the CSV adds27 prepared-stage
rows. Peak observed RSS was3783172096 bytes under AS12GiB,with no recorded
aggregate budget excess. The same queued job was started once by exact ID
after checking23GiB available;no foreign task/group was changed.

No loader,normal/site report,publication or guest ran. Auto tier requests
are not verifier verdicts. This closes only selected-source preparation;
full layout/population/holder and final allocation ownership,node authority,
reclaim and migration remain open. Frozen NUMA/MIGRATION settings and
existing component failures are unchanged. No placement result is claimed.

Focused constructor package1929/trial1795730761458148061 returned0 on997ff98a9c.
copy_process and dup_task_struct both have bound text targets;the final
image table has2 rows and all7 delivery files exist. Proposal
direct_call_closure=false is retained. Actual metadata,logs,tables and
resource records are in source-results/W2-1929;the CSV adds two prepared
rows. Observed RSS peaked at526749696 bytes under AS12GiB,with no
aggregate budget excess. No normal/site report,loader,publication or guest
ran. This closes the observed source selection/preparation omission only;
existing-task population,lifetime,complete inline/caller/holder and shared
layout remain open. Old1926 is still its recorded50-entry package;the two
preparations are not a newly assembled52-entry transaction.

## Current W3 normal/site diagnostic inputs (2026-11-26)

The completed1927 package supplies27 current source roots. A data-only
config pairs each with the frozen-image original through the existing
item19 replay path:54 requests. Actual --dry-run returns0 with54 source
maps/54 selected rows,one planned normal verify-only guest and no missing
input records. Config and full dry record are in w3-current-sites-config.json
and w3-current-sites-plan.json. No guest was submitted or run;there is
still no current normal or site verdict.

A first replay is scheduled only after the existing timed cohorts finish,
using the existing6144MiB/4CPU/load-jobs4/60s normal verify-only diagnostic
and unchanged safety/resource settings. It would not execute,attach or
publish the programs,install layouts,or prove the memory placement policy.
Rejected/missing/open outcomes must remain;no trusted fallback or contracts
are introduced. W2 CPU1830 refusals remain unresolved and are not scheduled
for a repeat merely because their input socket header was refreshed. The
new W2 preparations are source evidence,not new admission results.

The committed config also completed the existing --prepare-only action0:
54 retained source maps/54 selected rows were combined with unique loader
basenames. Every named delivery input exists. Actual replay/origin/files
records and the command result are retained in source-results/W3-sites-prepared.
This is host object/map transport only;normal captures are absent,so no
ordinary acceptance or item19 verdict is implied. No guest ran or was
submitted. The future first verify-only replay remains after timed cohorts.

## W2 selected-entry transaction assembly (2026-11-26)

The50 bound descriptors from1926 and two fork descriptors from1929 are
inputs to the existing runtime.link.image metadata preparer. All52 object
inputs exist and no descriptor has IR,so this command does not invoke the
C producer or trusted compiler. It assembles one selected-entry delivery
transaction;old preparation outputs and raw records stay unchanged. The
command and descriptor paths are in w2-selected-transaction-plan.json,with
the actual input array retained compressed in source-results. No loader,
guest or admission is requested;full holder/layout/population/ownership
and unresolved1830 site refusals remain separate.

The committed metadata command completed0:the final image table has52
rows and all107 delivery files exist. The complete tables and result are
retained in source-results/W2-selected-transaction. No C/IR compiler was
called and no program was loaded. This is one prepared transaction for
the selected13 source units,not a claim of a fully closed W2 component or
a verified installation. Previous1926/1929 raw and outcomes are unchanged;
no new proposal or timed cohort is counted.

## W3 retained memcg representation observation (2026-11-26)

Question: does the new declaration shift the original memcg fields in the
prepared objects? Existing tools.aot.elf.btf_dump reads the frozen Native
image and all27 objects from1927 in parallel. Only two objects retain an
exact-named complete struct mem_cgroup;the other25 provide no such record.
The retained types/member-type records,per-object inventory and member CSV
are in source-results/W3-memcg-layout. This is a retained-data observation,
not an added executable checker,refusal rule or admission result.

| Retained record | Size bytes | New declaration | Original top-level member coordinates |
|---|---:|---|---|
| Native image | 1216 | absent | comparison source |
| get_mem_cgroup_from_mm | 1216 | signed int4B at216 | no observed difference |
| __alloc_frozen_pages_noprof | 1216 | absent in this BTF record | no observed difference |

The Native id member starts208 and has size8;memory starts256. The added
4-byte field at216 occupies previously unnamed top-level storage rather
than shifting those original coordinates in the retained extended record.
This does not install or initialize a declaration in existing memcgs,or
prove recursive ABI,alignment,lifetime or full shared_layout. The original
member table retained by the page-allocation object also prevents treating
these BTF observations as a uniform extended schema across all callers.
Absence of the new member or a complete type record is not absence of
emitted policy reads;earlier source-IR observations remain distinct facts.

No build,normal/site replay,guest,program execution or layout installation
ran. The field writer,node authority,population,complete holders and final
owner/placement obligations remain unresolved. Current report inputs and
all existing timed cohorts remain unchanged.

## W3 first normal/site attempt1974 (2026-11-27)

Question: can the27 prepared W3 roots and their originals obtain current
ordinary and item19 reports under the frozen Native image? Setup remains
6144MiB/4CPU/4load workers/60CPU seconds;no component/image build.

| Evidence | Result |
|---|---|
| Queue receipt | 0 |
| Inner loader | 1,guest incomplete |
| Planned requests | 54 |
| Unbuffered console starts/completions | 11/8 |
| Exported normal captures | 0 |
| Item19 | all54 open,normal evidence absent |
| Never-started requests | 43 |

The serial log ends during loading without RT_COMPONENT_COMPLETE or a
results export. Eight console rc values and three incomplete starts remain
progress only;no complete diagnostic or safety verdict can be recovered
from them. The queue's successful command does not make this guest complete.
No OOM cause or particular verifier refusal is inferred from the silence.
The failed guest's command,memory,serial,worker logs,full review,per-request
phases and queue receipt are retained in source-results/W3-sites-1974.
Conclusion: no W3 admission,execution,layout installation or placement result.

The existing exporter emits each start to unbuffered /dev/console. A separate
data-only config selects the43 ids with no start marker and excludes all11
started ids,including the three without completion. It is a first attempt
for those requests,not a repeat of the incomplete set. The same resources,
source objects and verification-only path remain;no publication is requested.


## W3 remaining first attempts1983 (2026-11-27)

Question: can the43 requests never started in1974 obtain ordinary and
item19 reports? The same1927 objects and frozen Native c6426300d8 image were
used with6144MiB/4CPU/4load workers/60CPU seconds and12GiB address-space
limit. All11 requests already started in1974 were excluded. No code was
compiled,attached or executed by this verify-only job.

| Evidence | Result |
|---|---|
| Queue/inner loader/export/launch | 0/0/0/0 |
| First attempts | 43 |
| Ordinary controls | 7 accepted,35 refused,1 timeout/missing capture |
| Direct diagnostic classification | 7 verified,23 rejected,12 incomplete,1 infrastructure |
| Item19 over43 requests | 4 accepted originals,35 rejected,4 open |
| Candidate item19 | 18 rejected,3 open;none accepted |
| Joined54-request item19 status | 4 accepted originals,35 rejected,15 open |
| Guest OOM kills in retained kernel log | none recorded |

The three ordinary-verified candidates are get_free_pages_noprof,
get_zeroed_page_noprof and alloc_from_pcs. They remain site-open with
34,2 and75 pending findings respectively;ordinary acceptance does not
establish the new policy's site obligations. Candidate refusals include
nullable-pointer accesses,per-CPU pointer arithmetic and an unknown call
number456. These are retained diagnostics,not new compiler/verifier rules.
Twelve direct logs lack a terminating diagnostic while their ordinary
controls retain-13. Their incomplete classification stays;it is not a
successful load. alloc_frozen_pages_nolock_noprof-original instead has
control budget_exceeded/-62 without its direct capture,not a safety verdict.

Full report,42 separate controls,guest archive,serial,metadata,resources and
per-version CSV are in source-results/W3-sites-1983. combined-54.csv joins
these43 first attempts to the11 prior started requests with missing reports;
1974's historical result and raw are unchanged. No started request was
repeated. Conclusion: current W3 has no candidate accepted by both ordinary
verification and item19. No version was published;shared layout,population,
holder lifetime and tenant NUMA placement remain unproved and unmeasured.

## W2 common coalescing ownership source (2026-11-27)

Question (RQ2): do bytes retain their existing aggregate lease for every
skb_try_coalesce caller,including the linear-copy and fragment-transfer
paths? The previous source attached propagation only to tcp_try_coalesce,
leaving TCP backlog,MPTCP and IP reassembly outside that mechanism. It also
merged a marker after a successful zero-byte coalesce,although no bytes moved.

The same request-receive-wakeup.patch now places the existing aggregate
operation in both common success exits. Linear copying uses the already
existing if(len) branch;zero-length success leaves the marker unchanged.
The fragment path propagates after ownership transfer and before its final
true return. All earlier failure returns remain unchanged. It reads no
current-task or socket marker and adds no runtime safety check,allocation,
callback or hook. tcp_try_coalesce and tcp_data_queue C return to the frozen
source;the common header-copy/split/constructor source layer is unchanged.

The existing producer will lower the common skb unit and the unchanged TCP
wrapper unit with the same source overlay/headers. The CLI dry-run is0;
no compilation,normal/site admission,publication or guest has run for this
source yet. w2-coalesce-ownership-plan.json names the exact command and limits.
The earlier1922/1924 packages remain historical inputs until a subsequent
source result explicitly updates future package selection. Whole-skb earliest
aggregation still cannot establish per-byte ownership,application request
framing,population,shared layout,complete holders or end-to-end deadlines.

Focused producer2004 on46b4ccdd21 completed0. Both units lowered:the common
skb_try_coalesce is emitted with the constructor/copy/split roots;pskb_copy
remains not independently emitted,as in1924. Both requested TCP wrapper
roots emit,and projected tcp_input.c is byte-identical to frozen source.
The four shared headers are byte-identical to the1924 send-copy family.
Complete request,resources,frontends,lowering logs,projection and per-root
outcomes are in source-results/W2-2004 and source-results.csv;original raw
remains at the plan's output path. Image CC/LD/AR=0/0/0.

Future w2-package source selection now takes the new common skb unit once,
retains the existing explicit-send unit,and omits the historical TCP-only
coalescing unit. The existing metadata dry-run checks only that selection;
no producer,binder,package installation or guest is run by that dry-run.
Conclusion:the source mechanism now follows every skb_try_coalesce success
that actually transfers bytes. Source compilation does not prove installed
shared layout,admission,request ownership or an end-to-end deadline policy.


W2 common coalescer producer2024 completes0 on existing source46b4ccdd21:
only net/core/skbuff.c compiled with the canonical overlay and original field
facts;14 roots bound/packaged,including skb_try_coalesce. The first ordinary/
item19 dry plan selects only its original and common-coalescer candidate,
2available/0missing. Existing6144MiB/4CPU/4loadworkers/60CPU/log7 unchanged.
No image build,layout install,publication,execution or timing. This package
is not ordinary/site admission or proof of request framing,per-byte ownership,
population,holders or retirement. Retained source-results/W2-2024 includes
request/receipt/resources,producer entries/package table and dry command.


W2 first common-coalescer report2025 and review2027 complete0;inner/export/
launch0. Both original and candidate reject ordinary/site. Original ordinary
control is-13:R0 invalid mem access scalar,78601instructions;its verbose
normal result is-28/incomplete with truncated69313864-byte true log size.
The complete ordinary control still establishes its rejection. Candidate
ordinary/direct-13:R8 invalid mem access mem_or_null,4instructions;last reached
PC3 reads from->len (+104) at skbuff.c:6184,before proposed lease transfers.
This entry-pointer refusal is not a new policy-body integrity failure. Site
original rejects1/pending3,candidate rejects1/pending167;normal rejection does
not resolve those outstanding site obligations. No candidate execution,
publication,layout installation,W2 workload or timing occurred. Frozen chain,
contracts,guards,budgets and settings are unchanged;no fallback or repeat.
Fullraw/controls/review/resources and result are in source-results/W2-sites-2025;
raw tree remains intact. Producer2024's14-root package is a production result,
not admission of other roots. This first common-coalescer admission step is
finished;W2 remains blocked by ordinary/site prerequisites and the already
recorded layout/population/request-lifetime gaps. Redis also remains
unadmitted after its recorded OOM;W3 NUMA/MIGRATION disabled remains unchanged.

## Continuation after Redis cohorts (2026-11-27)

Redis fixed GET2097 and per-task syscall2107 are now complete,not pending
admission. GET2097 is kept by its median rule;2107 is GET keep/SET withdraw,
component mixed. Their exact results remain in their own experiment paths.

Latest maintainer authority supersedes the older publication-prerequisite
wording above:ordinary verifier/item19 outcomes are report-only and cannot
block trusted publication. We retain2025/2027's actual failures without
rewriting them into runtime outcomes or repeating their requests.

Read-only refresh of the frozen config/Native finds NUMA disabled and no
klp_shadow_get_or_alloc,klp_shadow_free or klp_shadow_get definitions. Current
W2 candidates still access source-added dynamic fields without an installed
storage/population/physical-lifetime adapter;trusted loading does not create
those bytes in an existing Native allocation. Existing static-global and
cached-owner-slot mechanisms do not supply the missing dynamic owner inputs.
No claim is made that all possible component implementations are impossible.
No new storage mechanism,Native helper,config/check or image is introduced.
W3's requested tenant NUMA placement remains unmeasurable in this frozen UMA
kernel. Case5 completed inside/outside data and unavailable phobos raw keep
their prior status. Maintainer owns the kernel-build cohorts/disks.
