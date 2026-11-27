# Block index lookup completion routes

Question: can a version of the retained guest's block completion function finish
a five-level lookup for the process using its dedicated data disk, without
sending intermediate nodes back through that process, while other disks keep
the image function?

The coordinator's November 27 05:42 task refers to the operator's application
question recorded in 7b18ac8363 and approved case study 1. This experiment uses
the existing Native image and virtio block device. It builds only a userspace
reader in the one shared workload output. Kernel, image, Native, toolchain,
measurement settings, design files and paper files retain their existing state.

[XRP](https://www.usenix.org/conference/osdi22/presentation/zhong) traverses index
reads through a patched NVMe completion hook. Its
[BPF-KV source](https://github.com/xrp-project/BPF-KV) uses a patched kernel for
that path. Here a small reader avoids that dependency and supplies a disclosed,
fixed format: 4096-byte nodes, 16-way branches, five levels, 2,097,152 keys and
64-byte values. The fixed 4096-key sequence uses root replicas carrying the
query key; lower index/leaf nodes are shared. This is a bespoke workload.

The ordinary O_DIRECT traversal generates the value oracle outside the target
cgroup. Each measured result is compared byte for byte against its oracle
record. Four workers use the same key sequence in both modes. Completion mode
expects a leaf from its initial read and reports an error when no offload runs.

First record the actual Native completion entry during this workload with the
existing finite debugger observer. Record task identity, preemption state and,
where the entry receives a request, its sector, length and flags. These pauses
are diagnostic only. The rules in kernel_rule.c fill process/cgroup context
only in task context, and rule_tasks.c selects the current task's saved view;
request-origin binding must therefore be established from the actual path.

| Step | Result |
|---|---|
| Workload source and fixed inputs | Host control 1992 rc0; 4096 oracle + 4096 plain lookups, zero value mismatches |
| Completion entry and context | Guest 1993 rc0; all three Native entries observed in hard IRQ on idle tasks |
| Changed component and ordinary/site admission | Not produced; originating-process scope remains unresolved |
| Five-pair throughput/p99 cohort | Not measured |

After entry evidence, use the existing single-component producer and ordinary
and standalone site admission. The November 27 06:15 continuation selects the
dedicated disk's request queue object, preserving other disks' image function. The one cohort has five control/candidate
pairs, 65,536 lookups per arm, throughput as its own primary metric and p99
beside it. Keep when the median paired candidate-minus-control throughput is
positive and integrity/publication/restoration checks pass. Preserve every arm
and error; add no all-pairs or percentage condition. No benefit is claimed
before changed execution, exact values and the complete cohort are recorded.

Committed source 4952922fd9 was run by job 1992 with a 2 GiB hard address-space
limit. The 303,112,192-byte data file contains the declared tree and root
replicas. Each 4096-query host traversal performed 20,480 O_DIRECT reads; both
returned zero errors and value mismatches. The four-query completion-mode
control returned ENODATA (61), zero completed lookups and four initial reads.
These are host diagnostics, not a guest throughput result. Raw outputs, oracle
values, job request, receipt and resource records are retained in host-1992.
Guest 1993 used four vCPUs, 2048 MiB RAM and an inherited 8 GiB hard address-space
limit; its queue memory reference is 6 GiB. The real task path/request was
checked after submission. No changed component or paired timing was submitted.


Guest 1993 finished with launch/export/job return codes zero and TSC before
and after. Its ordinary 4096-key oracle completed 20,480 reads without a value
mismatch. Each of the three finite entry phases completed 64 lookups and 320
reads with zero errors/mismatches. The debugger pauses make their reported
rates and p99 diagnostic only; they are not service measurements.

| Native function | Current task | PID/TGID | Preemption count | Request sector / bytes |
|---|---|---|---|---|
| virtblk_done | swapper/1 | 0 / 0 | 65537 | First argument is virtqueue |
| virtblk_request_done | swapper/3 | 0 / 0 | 65538 | 559248 / 4096 |
| blk_mq_end_request | swapper/0 | 0 / 0 | 65538 | 559264 / 4096 |

The request flags were 2048 at both request entries; the sectors belong to the
fixed query root replicas. All three preemption counts include HARDIRQ_OFFSET;
`in_task()` is false. Full register/GS/task/preemption/request replies remain in
entry-1993/witness.json, with the complete guest archive and serial output.
These are three finite observations, not a claim that every completion runs on
an idle task, and not execution of a changed version.

The scope premise remains open. kernel_rule.c fills process and cgroup context
only in task context; rule_tasks.c reads the current task's decision, and the
Native view is bound through current->mm. The completion driver retrieves a
request from its virtqueue and completes it without selecting its originating
process's decision. The retained build configuration also has BLK_CGROUP unset.
The actual idle/IRQ entries demonstrate a path where the current task is not
the requesting key-value process. Conversely, an IRQ interrupting some user
process would identify that interrupted process, not establish ownership of
this particular request. Current-task selection alone therefore does not
satisfy the requested per-origin scope.

A completion-only changed function bound to the key-value cgroup cannot be
assumed to cover these observed entries. This route needs an existing usable
request-origin binding mechanism before producing a faithful changed version.
The current task authorizes no frozen-image rebuild, and no global binding
was used as a substitute. Step 3 ordinary/site verdicts and step 4 timings
remain unmeasured, rather than failed verification or zero performance gain.
The original one-five-pair plan remains recorded and unconsumed.


The frozen image has PTVIEW and AUTOBIND enabled and PLT disabled. Crucially,
irq_enter_rcu calls ebpfos_ptview_irq_enter: a private process view switches to
init_mm for IRQ handling, then the previous view is restored on IRQ exit.
Softirq handling also enters the global view. This prevents the interrupted
process's private text view from supplying a request-origin decision. The
retained Native disassembly confirms irq_enter_rcu's call and the IRQ view
function's use_temporary_mm argument: 0xffffffff820c6340, the Native init_mm
symbol. These disassemblies and the source excerpts are retained beside the
entry records. This protocol, together with the actual hard-IRQ entries,
places the requested cgroup-only completion path outside this frozen image's
process-view mechanism. A changed completion body alone cannot provide that
missing binding. The route resumes at step 3 when a concrete request-origin
scope path is available; it does not consume the five-pair cohort meanwhile.


## Dedicated disk object route, November 27 06:15

The coordinator directs this continuation to case study 1 per object using the
existing operations API, and asks for the exact missing field if that route
cannot reach the callback. The process-view result above remains historical.
The new candidate owner is the dedicated data disk's `struct request_queue`;
its `mq_ops` field dispatches `struct blk_mq_ops.complete`, initially
`virtio_mq_ops.complete = virtblk_request_done`. `virtblk_done` is a separate
virtqueue callback; it is not the complete field of blk_mq_ops.

The existing `ebpfos_operations_for_object` API returns a selected immutable
table. A caller must install that returned table on its object and retain its
lease. The file and socket consumers explicitly do this; inode ownership has
its reserve/resolve path. The block queue's initialization instead copies
`set->ops` directly into `q->mq_ops`, and completion reads that pointer directly.
No corresponding resolver/install consumer was found in the block/virtio source
path. Native disassembly of queue initialization and completion will accompany
the result; existence of the generic API alone does not establish installation
on a request queue.

The focused `object-entry` action uses the retained reader and Native image,
with vda dedicated to the index reader and vdb used by a separate peer process.
Both devices attach the same existing input file read-only, creating distinct
device/queue objects without another data build or image. Record each stopped
request's queue, disk name, operations table and complete pointer through the
existing finite observer. There is no table mutation or publication in this
diagnostic. Its two 64-query phases compare all returned values with the plain
oracle. No performance conclusion, ordinary/site verdict or changed-version
execution is inferred from these Native records. The single five-pair cohort
is still unconsumed.


Object diagnostic 2003 ran committed source 3f3b7cdf32 after the dry run and
selected queue request were checked. Job/launch/export returned zero, TSC was
retained, and no Oops/panic marker or value mismatch was observed. The
4096-key ordinary oracle made 20,480 reads; each device phase completed 64
lookups / 320 reads. Four vCPUs and 2048 MiB guest RAM were unchanged, with an
8 GiB inherited hard address-space limit and 6 GiB queue memory reference.
No C/IR, kernel, Native or image compilation ran in this continuation.

| Device | Live queue | mq_ops | complete |
|---|---|---|---|
| vda (254:0) | 0xffff888000d93a40 | 0xffffffff81a5b6d0 | 0xffffffff81686300 |
| vdb (254:16) | 0xffff888000f6c000 | 0xffffffff81a5b6d0 | 0xffffffff81686300 |

Both complete pointers equal the retained Native virtblk_request_done address;
both tables equal virtio_mq_ops. The stopped requests' disk names were read
through request->q->disk, independently of the phase labels. vda's reader ran
in index-kv, vdb's peer in index-peer; both observed completions were hard IRQ
on idle tasks. These are finite Native records, with no attempted publication,
not evidence that a changed component was admitted or entered. Debugger-paused
rates/p99 are excluded from the unconsumed measurement cohort.

The exact missing connection is **request_queue.mq_ops** (Native BTF byte 16),
whose **blk_mq_ops.complete** member (byte 72) must select the changed
virtblk_request_done for the dedicated queue. The resolver returns a selected
immutable table; unlike the explicit file/socket/inode consumers, this block
queue path has no call installing it or retaining its operations owner.
blk_mq_init_allocated_queue copies set->ops to q->mq_ops. The frozen Native
constructor contains that direct store; blk_mq_complete_request loads the
request's q, loads q+16, then jumps through table+72. The deferred
blk_complete_reqs path likewise dispatches through q->mq_ops->complete.
Source excerpts, complete Native disassemblies, the resolver call-site search
and full guest evidence are retained under object-route; source diagnostics
are not new admission rules.

The generic operations API therefore does not connect an object publication
to this completion field in the retained image. Merely preparing an operations
map would leave the queue's dispatch pointer unchanged. No component/admission
or publication attempt was substituted for this missing installation, and no
verifier rejection or publication errno is invented. A block-queue consumer
would need to resolve/install the table for the selected object and retain its
code/table lease through the last request/callback. That is the missing image
connection, not a change made in this experiment.

virtblk_done is instead the virtqueue.callback field supplied during virtqueue
discovery; replacing blk_mq_ops.complete would target virtblk_request_done.
The driver's polling path also has direct completion calls; the O_DIRECT
pread workload here does not request polling, and this record establishes no
coverage of that separate path. The coordinator's conditional outcome is thus
recorded with exact object/field and evidence. The frozen image stays intact;
ordinary/site, changed entry, publication/restoration and the five-pair cohort
remain unmeasured. No throughput benefit is claimed.

## io_uring task-work route, November 27 06:42

The coordinator directs the third route to case study 1 per process: use
io_uring deferred/cooperative task-work completion, then select the completion
entry from a real io_uring reader record. The control and candidate would use
the same io_uring reader, with the plain O_DIRECT lookup retained as the value
oracle. The first instruction is to confirm image support and, if absent,
record the exact configuration symbol.

The retained build configuration has **CONFIG_IO_URING unset** at line 252.
CONFIG_IO_URING_BPF=y is present separately, but it does not enable the core
io_uring object list in io_uring/Makefile. The retained Native ELF independently
has the following three eight-byte syscall stubs:

| Entry | Native address | Body return |
|---|---|---|
| __x64_sys_io_uring_setup | 0xffffffff812836e0 | -38, ENOSYS |
| __x64_sys_io_uring_enter | 0xffffffff812836f0 | -38, ENOSYS |
| __x64_sys_io_uring_register | 0xffffffff81283700 | -38, ENOSYS |

Each body moves 0xffffffffffffffda to RAX and returns. The configuration,
source/Kconfig/Makefile excerpts, Native disassemblies, addresses and artifact
metadata are retained in io-uring-route. This is inspection of retained
configuration and machine code; no live syscall execution is claimed.

The disabled-image conditional result is therefore recorded. No io_uring
reader, read-completion entry or changed component was produced. Ordinary/site
admission, publication/restoration and the one five-pair cohort remain unrun,
not verifier failures or zero performance gain. No compilation or guest was
started, and no frozen image or configuration was changed. A later enabled
image or a new task is the next external input for this route.

## Closed record, November 27 (VERIFY)

The coordinator requested closure of the block-completion lookup record with
three named limits. Existing evidence above closes this investigation in the
frozen image:

1. **Request-origin scope:** IRQ/softirq runs in the global init_mm view; the
   three observed completion entries do not select the requesting process's
   cgroup decision. BLK_CGROUP is unset.
2. **Queue object binding:** request_queue.mq_ops (+16) dispatches through
   blk_mq_ops.complete (+72), but the retained constructor and dispatch have
   no object resolver/install consumer or associated code/table lease.
3. **io_uring task-work availability:** CONFIG_IO_URING is unset and the
   retained setup/enter/register syscall bodies return -38 (ENOSYS).

The closed outcome is a mechanism boundary, not a verifier rejection or a
zero-gain performance result. Host 1992 and guest 1993/2003 evidence is retained;
the guest oracle completed 4096 queries with zero value mismatches. No changed
component, ordinary/site admission, publication/restoration or timed cohort was
run. The planned five pairs remain unconsumed. This closure starts no job,
compilation, new check or measurement and leaves all frozen artifacts intact.
The next assigned experiment is P1 mballoc r4 PostgreSQL performance.
