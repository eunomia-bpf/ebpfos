# Descriptor-table splitting under two component versions

The per-process component grows **13→14 bound exports** by adding the already
linked `__x64_sys_unshare`. Two co-running groups select distinct O0/O2 bases,
with24 loaded graphs and28 bindings. Six exports are witnessed at real syscall
entries in this workload; eight other bound exports remain unobserved. This
adds zero global linked names: RT's last joint common-image readback remains
2,518, scheduler272/canonical BusyBox149. No whole-image batch or guest ran.
[Actual bindings](../../archive/experiments/rt-live/unshare-data/compiled-bindings.csv),
[per-function observations and unmeasured costs](../../archive/experiments/rt-live/unshare-data/per-call.csv).

The generic cold loader can now [attach observers after loading](task_components.h).
It reopens ordinary program descriptors while the caller retains the source
views/tasks, attaches the existing checked fentry observer, and closes temporary
program descriptors. Immediate loading uses the same factored observer routine.
On attachment error, partial observations remain owned by the loader and must
be detached before retry. Target code, manager request layout, kernel,
verifier, JIT and KOperations are unchanged; no per-function routing rule or
hot-path work is added.

## Real tables, shared file descriptions and pages

Four separate four-CPU KVM boots pass: native, deferred-observer compiled,
probe-free compiled, and an early-observer retention control. Each has3,415
passing child checks plus six parent table checks. Each compiled arm matches
3,411 native child observations and all six table observations. Four common
selection/restoration acknowledgments are controller controls, not native
view operations, and receive no native-equivalence credit. Native boots the
same retained L1-enabled Linux7.1.8#6 image separately, loading no target programs;
it is not a separately built stock image. TSC remains selected in every arm.
[Arms](../../archive/experiments/rt-live/unshare-data/arms.csv), [differentials](../../archive/experiments/rt-live/unshare-data/differential.csv),
[all functional checks](../../archive/experiments/rt-live/unshare-data/compiled-functional.csv).

The workers initially share a real descriptor table through CLONE_FILES, while
retaining separate address spaces and process groups. The parent then uses
native unshare to obtain its own table. Deferred observers are created only in
that parent table, before workers start. Both workers select their complete
14-export views; one designated worker closes original-table producer copies,
and the parent closes its independent copies. Both workers subsequently sleep
inside real compiled pause frames. Source program-ID reopening happens while
source views are still held, not after their ownership ends.
[Sleeping frames](../../archive/experiments/rt-live/unshare-data/compiled-sleeping.csv).

On wakeup, both workers check EINVAL for an unsupported unshare flag. Group0
then calls compiled unshare(CLONE_FILES), obtaining a private descriptor table;
group1 stays in the original worker table. This is an existing Linux ownership
operation on unchanged representations, not layout migration. At the same
numeric descriptor, group0 repeatedly binds fileA with FD_CLOEXEC set, while
group1 binds fileB with FD_CLOEXEC clear. The parent's independent table retains
fileB with FD_CLOEXEC set. All three tables are checked through actual
`/proc/<pid>/fd` identities and fdinfo positions/flags.
[Before and after restoration](../../archive/experiments/rt-live/unshare-data/compiled-tables.csv).

During64 rounds per group, both workers map and write fileA through their common
backing descriptor. Despite descriptor-table separation, those descriptors
still reference the same real Linux open-file description/page cache. Explicit
workload barriers serialize offset changes and prevent a later write overtaking
the peer's read. Group0 changes the shared offset; group1 observes the same value
through its own descriptor. Each maps its local target read-only: group0 sees
shared fileA bytes, while group1 sees fileB's unchanged sentinels. Both workers'
common mappings see both writers on all four pages.

The deferred-observer arm witnesses **three compiled unshare calls**: two invalid
requests and one successful table split. It also records256 mmap,256 munmap,
128 dup3, two pause and18 getuid calls,663 total across six distinct exports.
These are real syscall paths, not a target test entry. Eight BusyBox subprocesses
across the four guests each complete eight file-copy/compare/remove iterations
and reap before target retirement checks. [Unshare workers/calls](../../archive/experiments/rt-live/unshare-data/unshare-entry-calls.csv),
[raw counters](../../archive/experiments/rt-live/unshare-data/compiled-observed.csv),
[BusyBox](../../archive/experiments/rt-live/unshare-data/busybox.csv).

## Observer handles are real lifetime owners

The early-observer control exercises the existing immediate-load API through
the factored routine. Those observer file descriptors are present before table
copying, so workers inherit their own handles. Closing the parent's producers
and observer handles does not revoke the copied worker handles. After first
native restoration, all24 target IDs remain; after both workers restore native,
all24 still remain. Reaping group0 leaves24 because the peer table retains its
copies. Only after both worker tables exit do all24 disappear. These are expected
reference-retention observations, not a kernel retirement failure.
[Early attachment](../../archive/experiments/rt-live/unshare-data/immediate-lifetime-counts.csv).

Deferred attachment avoids placing those observer handles in either worker
table. After work completes, the parent snapshots counters and detaches its
observers. Task-only target liveness then follows **24→14→0**: both selected,
first restored/peer selected, both native while still alive. The probe-free arm,
which never attaches observers, gives the same sequence. Only ENOENT counts as
retirement. There are144 passing target-lifetime observations across these two
positive arms and120 in the early-handle control,264 total.
[Deferred lifetime](../../archive/experiments/rt-live/unshare-data/compiled-lifetime-counts.csv),
[probe-free lifetime](../../archive/experiments/rt-live/unshare-data/leases-lifetime-counts.csv).

The split table, local descriptor meanings/flags, shared file offset and mapped
bytes persist after code restoration. Native selection does not rejoin descriptor
tables or undo unshare. Ordinary copied control-manager descriptors end with
their tables/processes; the target-ID counts above do not claim retirement of
all control-plane resources. The loader makes observer ownership explicit
without moving any reference counting onto the ordinary target call path.

## Compatibility scope and costs

[Compatibility obligations](../../archive/experiments/rt-live/unshare-data/compatibility.csv) distinguish
representation, synchronization/lock order, ownership/lifetimes, callbacks,
in-flight calls, migration and rollback. The versions are same-source O0/O2
implementations with Linux's native file/memory algorithms behind checked
kfunc calls. This bounded interleaving does not prove two different stateful
algorithms compatible. General PoCs5/6 remain unaccepted and their earlier
closed six-hour timebox is unchanged. The prior
[five-effect partial inverse](file-effects-analysis.md) and
[conflicting-policy usefulness experiment](policy-conflict/analysis.md) retain
their separate evidence and limitations.

No timing study ran. The existing selected-table load/indirect dispatch remains;
zero total overhead is not established. The unshare JIT body at load time is24
instructions/82bytes; native is6/21 through return plus11 alignment bytes. The
18 additional static instructions comprise four entry/frame instructions, three
null/trap instructions, nine net guarded-load instructions, one return conversion
and leave. No removal or measured cost for those instructions is claimed.
[Decoded bodies](../../archive/experiments/rt-live/unshare-data/instructions.csv),
[body/allocation sizes](../../archive/experiments/rt-live/unshare-data/code-counts.csv).
All nine complete manager loads process348,700 instructions under the unchanged
1,000,000 budget; the new root processes11.
[Verifier work](../../archive/experiments/rt-live/unshare-data/verifier-work.csv).

The final header makes the observer implementation private and clarifies partial
failure ownership. Rebuilding produces the byte-identical entire executable
used in all four boots; both executed and clarified headers are retained.
[Binary comparison](../../archive/experiments/rt-live/unshare-data/header-clarification.csv).

Raw:`results/rt-unshare-20261018-01/`, including four KVM transcripts/outputs,
commands, frozen compiler/loader closure, source objects/IR/authority, recipes,
static dumps and image references. Canonical Batch05 unshare IR is rebound by
the ordinary image/field linker: one descriptor changes, zero GEPs. Ordinary
llc emits the admitted object. All23 preceding target objects and authority
remain exact. [Unchanged inputs](../../archive/experiments/rt-live/unshare-data/unchanged-inputs.csv).
Inputs/outputs are archived before expanded duplicate retirement; retained
execution/source images stay under the task-sleeping/cpu-arrivals run directories.

## Pushed evidence and duplicate retirement

After `943d03dea` reached origin/main, retired523 owned expanded
build/raw files (13,230,080 allocated bytes). Both replay ZIPs pass
CRC and all nine retained archive/canonical/image files stay byte-identical.
Expanded KVM/code citations above are historical; their complete contents remain
in outputs.zip. Two RT build roots remain. The inventory, plan and receipt are
retained under the raw run's `cleanup/`.
[Removed roots](../../archive/experiments/rt-live/unshare-data/cleanup.csv),
[Retained artifacts](../../archive/experiments/rt-live/unshare-data/retained.csv).
