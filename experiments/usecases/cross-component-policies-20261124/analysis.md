# W2 and W3 source preparation (RQ2)

Question: which source users must change together for the assigned request
deadline and tenant kernel-memory policies, and which parts can the frozen
cohort actually exercise?

Setup: the sole c6426300d kernel checkout and the restored tree's
kernel.config, read on 2026-11-24. No image, Native, compiler or source build
was run for this preparation. The component producer remains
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

For W3, `tenant-placement.patch` contains two source hunks for the allocation
preference portion: route the existing buddy-allocator node argument and the
slab entry's node argument to node 1. It preserves the existing allocation
calls, GFP flags, nodemask, initialization, accounting and lifetime code.
It adds no check or helper. It is an experimental component input only and
has not been applied to the kernel checkout, compiled or run. The slab entry
is inline, so its containing holders must be discovered and versioned through
the existing component machinery; replacing one out-of-line allocator alone
does not replace its inlined users.

Those hunks express a preferred node, not strict placement of every kernel
object: existing fallback, emergency reserves, cached/bulk slab paths,
asynchronous allocation, reclamation, migration, shared objects and pinned
objects remain in the inventory. No strict placement or performance result
is claimed. The current frozen image has no node 1 allocator; this input is
not submitted to that image and the image is not rebuilt to add NUMA.

Conclusion: the initial cross-component source inventory and W3 allocation
source hunks are prepared. W2 executable sources, the remainder of W3, normal
admission, scoped publication and application measurements are open. Runs
remain after the timed cohorts and higher-priority agent/container work.
