# Task-local policy in the shared memory/file component

The per-process component grows **14→15 bound exports per group**, using the
already-linked `__x64_sys_personality` through the existing metadata loader and
checked sparse-view derivation. There are25 independently loaded graphs and30
bindings across two immutable views. **Seven distinct exports actually execute
at their Linux syscall entries**; eight other bound exports remain unobserved.
No global linked name is added. RT's last joint common-image measurement stays
2,518 (scheduler272, canonical BusyBox149/1,012); this run is a scoped
per-process component run, not a whole-image batch.
[Bindings](../../archive/experiments/rt-live/personality-data/compiled-bindings.csv),
[per-function calls and unmeasured costs](../../archive/experiments/rt-live/personality-data/per-call.csv).

Unlike the preceding imported unshare/dup3 bodies, the new body directly reads
and conditionally writes `current->personality`. Its unchanged source writer
covers exactly four bytes at task_struct offset1024. The existing image linker
rebases three type descriptors and no GEPs from the retained Linux7.1.8#358
source image to the Linux7.1.8#6 execution image; field relocation changes the
writer's BTF ID72935→73145 without changing its offset or width. The ordinary
verifier accepts the new body at16 processed instructions. All six manager
loads process348,700 against the unchanged1,000,000 limit. The preceding24
objects,14 field tables, observer and manager are byte-identical to the pushed
unshare replay. No kernel, verifier, compiler, KOperation, loader or call-path
change is made in this step.
[Field binding](../../archive/experiments/rt-live/personality-data/field-binding.csv),
[unchanged inputs](../../archive/experiments/rt-live/personality-data/unchanged-inputs.csv),
[verifier work](../../archive/experiments/rt-live/personality-data/verifier-work.csv).

## Three separate KVM boots

Native, observed compiled and probe-free compiled boots all return errors0.
Each has **3,823 passing child checks, six descriptor-table checks and six
supervisor policy checks**. Each compiled arm matches3,819 native child
observations and all12 supervisor observations. Four common view-selection
acknowledgments are controller controls and receive no native-equivalence
credit. The separate native boot uses the same retained L1-enabled
Linux7.1.8#6 image without target BPF programs; it is not a new stock build.
All boots have four CPUs,2GiB and TSC selected before/after the workload.
[Arms](../../archive/experiments/rt-live/personality-data/arms.csv),
[differentials](../../archive/experiments/rt-live/personality-data/differential.csv),
[all observed functional checks](../../archive/experiments/rt-live/personality-data/compiled-functional.csv).

The two process groups retain the preceding real object graph: separate
address spaces, initially shared descriptor table, a successful compiled
unshare(CLONE_FILES) in group0, two private target descriptor meanings, and
one common open-file description/page cache. In64 rounds each, group0 keeps
UNAME26 set and group1 keeps it clear. Every personality call checks its
returned previous value and the next query. Native uname supplies an
independent effect check: group0 sees a2.6-prefixed release, group1 the original
release. Neither changes the uname syscall implementation. Both groups keep
checking their own descriptor identities/flags, both writers' bytes on four
common mapped pages and the shared open-file offset.
[Descriptor state](../../archive/experiments/rt-live/personality-data/compiled-tables.csv).

Each group forks once under its selected view. The child first observes the
inherited policy, changes it to the opposite value, and checks that policy's
uname behavior. The parent receives those actual results, reaps the child and
checks that its own field is unchanged. After both groups finish, the
supervisor reads their real `/proc/<pid>/personality` fields: group0 is131072,
group1 is0 and the supervisor stays0. These receipts are sampled at the parked
workload boundary, not while racing the field writer.
[Task fields](../../archive/experiments/rt-live/personality-data/compiled-policies.csv).

The observer records **266 personality calls**:130 per original worker and
three per fork child. The remaining observed calls are256 mmap,256 munmap,
128 dup3, three unshare, two pause and18 getuid, **929 calls over seven unique
exports**. The two observed sleeping stacks include real compiled pause frames.
Both workers run and reap a BusyBox job with eight copy/compare/remove rounds;
all six jobs across the three boots complete.
[Task-policy entry calls](../../archive/experiments/rt-live/personality-data/personality-entry-calls.csv),
[raw counters](../../archive/experiments/rt-live/personality-data/compiled-observed.csv),
[sleeping frames](../../archive/experiments/rt-live/personality-data/compiled-sleeping.csv),
[BusyBox](../../archive/experiments/rt-live/personality-data/busybox.csv).

## Code restoration preserves completed policy effects

Each worker restores native bindings before changing its personality back.
Immediately after binding restoration, both the personality query and uname
still show its committed policy. An explicit native personality call restores
the saved initial value; the supervisor then reads0 in all three tasks. The
shared file offset, per-table descriptor identity/flags and all completed page
writes remain intact. This distinguishes a task-owned field from shared file
state and binding restoration from an effect inverse. It adds no automatic
joint transaction or inferred inverse. The prior
[five-effect partial rollback](file-effects-analysis.md) retains its separate
caller-supplied, quiesced-object scope.

Deferred observer creation occurs in the supervisor's private descriptor table.
All source and derived producer copies close, both policy children and BusyBox
descendants reap, and observations detach before target-only lease checks.
Both compiled arms then show **25→15→0 live target IDs**: both groups selected,
first native with peer selected, both native while the workers remain alive.
All150 lifetime observations pass, and only ENOENT counts as retirement. This
does not claim that every copied control-manager descriptor has retired.
[Observed lifetime](../../archive/experiments/rt-live/personality-data/compiled-lifetime-counts.csv),
[probe-free lifetime](../../archive/experiments/rt-live/personality-data/leases-lifetime-counts.csv).

## Explicit compatibility scope and remaining cost

[Compatibility obligations](../../archive/experiments/rt-live/personality-data/compatibility.csv) cover
representation, synchronization/lock order, ownership/lifetimes, callbacks,
in-flight calls, migration and rollback. The direct field is task-owned; only
the calling task changes it, fork copies it, and supervisor inspection is
ordered by workload barriers. Shared file/mm operations retain Linux's locks
and representation. Layout is unchanged; the table split is Linux's existing
ownership operation. No new callback registration or layout migration occurs.

The two component bases are same-source O0/O2 versions and share the new
personality implementation. Distinct policy values and task-local effects do
**not** establish compatibility of two different stateful algorithms. General
PoCs5/6 remain unaccepted, their earlier closed six-hour timebox is unchanged,
and this scoped step is not their acceptance. The prior usefulness2 application
result remains separately scoped; no timing study is rerun here.

Static disassembly gives **29 instructions/103 bytes** for the new load-time JIT
body versus **nine instructions/39 bytes through return** for native, plus nine
native padding bytes. The20 extra static instructions are four entry/frame,
two RBX preservation, three NULL-contract, nine net guarded-argument-read,
one return conversion and one frame-release instruction. Current-task access
is a single GS load and the field read/store are ordinary machine loads/stores.
There is no native personality call or per-function adapter in this body.
These are static counts, not executed-path counts or a speed claim; no checked
read or NULL behavior is removed. The existing kernel task-table selection and
indirect syscall call remain, as do JIT guards/frame overhead. Per-call median
and tail are unmeasured under the maintainer's stop on new timing studies; no
zero-cost or within-nanoseconds claim follows.
[Instruction listing](../../archive/experiments/rt-live/personality-data/instructions.csv),
[extra-instruction attribution](../../archive/experiments/rt-live/personality-data/extra-instructions.csv),
[counts](../../archive/experiments/rt-live/personality-data/code-counts.csv).

## Replay and publication

Raw output is `results/rt-personality-20261018-01/`. `inputs.zip` retains the
executed static controller, complete relative source/header/Python closure,
25 target objects, writer tables, rebased IR, manager, observer, compiler tools,
canonical source input, SDK includes/library objects and recipes. `outputs.zip`
retains all three KVM outputs, verifier logs, exported JITs and static
native/JIT disassembly. Actual rebased personality object, fields and IR remain
under `artifacts/__x64_sys_personality/`. The exact source and execution images
remain in the preceding `rt-cpu-arrivals-20261017-01/execution-image/` and
`rt-task-sleeping-20261017-01/execution-image/` roots. The executed controller
SHA256 is024b7fdd38f0f19bea8be479b99bd0aaef76d1634f40ae0359997aba7140e62a.
After evidence commit422ab7aa8 was pushed,404 owned expanded build/raw files
were removed (13,225,984 allocated bytes). Both replay ZIPs pass CRC; nine
archive/canonical/image files remain byte-identical. The two RT build roots
remain. [Cleanup](../../archive/experiments/rt-live/personality-data/cleanup.csv),
[retained inputs](../../archive/experiments/rt-live/personality-data/retained.csv).
