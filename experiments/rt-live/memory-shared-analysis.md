# Two memory views share pages and added graphs

The per-process demonstration grows **11→12 bound exports**, with **two
12-export views selected together** and **three real memory exports** (`mmap`,
`munmap`, `mseal`). Each view keeps its ten resident same-source O0/O2 graphs;
both import the same two additional graphs through the existing verified sparse
merge. There are22 loaded target graphs and24 bindings, rather than24 separately
loaded graphs. Actual counters witness five distinct exports, including all
three memory exports; the other seven bound exports have no execution credit in
this workload. [Bindings](../../archive/experiments/rt-live/memory-shared-data/compiled-bindings.csv),
[per-function observations and unmeasured costs](../../archive/experiments/rt-live/memory-shared-data/per-call.csv).

This applies the maintainer's memory/file-component priority. No scheduler policy
is changed; the two older priority-query exports remain legacy controls. The
framework still supports syscall entries rather than arbitrary internal
per-process entries. The new source is the workload/controller
[memory_shared_demo.cpp](memory_shared_demo.cpp); the generic loader, verified
merge and kernel selector are unchanged. There is no new verifier rule, budget,
KOperation, JIT or kernel patch.

## KVM and real shared state

Separate native, observed compiled, and probe-free compiled four-CPU KVM boots
all return0/errors0 on the retained Linux7.1.8#6 per-process image. Native uses
that same L1-enabled image in a separate boot and loads no target programs; it
is not a new stock-Linux image. Clocks remain TSC. Each arm has3,378 passing
per-group checks plus16 parent alias checks. Each compiled arm has3,376 exactly
native-equal functional rows: the two expected descriptor-presence controls
are checked separately because the native arm has no compiled-view descriptor.
Six BusyBox subprocesses across the final arms complete eight file-copy/compare/
remove iterations each. [Arms](../../archive/experiments/rt-live/memory-shared-data/arms.csv),
[differentials](../../archive/experiments/rt-live/memory-shared-data/differential.csv),
[observed functional checks](../../archive/experiments/rt-live/memory-shared-data/compiled-functional.csv).

Two process groups have separate address spaces and share the actual file table
through CLONE_FILES. Their writable mappings and the parent's two aliases refer
to the same four-page memfd inode/page cache. In64 rounds per group, each writes
its own byte in every page and checks both groups' bytes through two aliases.
Acquire/release workload barriers prevent a later write overtaking the peer's
read. Native `mprotect` makes both aliases read-only and restores writes; it is
an oracle operation, not a claimed compiled export. The added compiled `mseal`
checks invalid alignment/flags and finally seals one real four-page VMA per
group. Compiled `munmap` and native `mprotect` then reject attempts to remove or
change the sealed VMA with EPERM. Other aliases retain the shared data.

The observed arm records **260 compiled mmap,258 munmap and258 mseal calls** at
their own syscall entries, plus two compiled pauses and18 getuid calls, including
BusyBox descendants. The new mseal graph executes129 times per group, comprising
128 invalid requests and one successful seal. These are existing syscall callers,
not a BPF test entry. [All counters](../../archive/experiments/rt-live/memory-shared-data/compiled-observed.csv).

## Switching, ownership and rollback

Both groups first select their original ten-export views and sleep in actual
compiled `pause` frames. While those frames remain resident, the parent loads
the two added graphs and derives generations1200/1201, checking all12 resulting
callable contracts. Two invalid-final-export controls refuse EPROTOTYPE without
publishing a replacement. When each pause returns, that task selects its complete
derived view at the existing native bpf-syscall switch boundary. Actual fdinfo
records show distinct ten-graph bases and identical shared munmap/mseal targets.
[Sleeping frames](../../archive/experiments/rt-live/memory-shared-data/compiled-sleeping.csv),
[refusals](../../archive/experiments/rt-live/memory-shared-data/compiled-derive-controls.csv).

After BusyBox descendants finish and both groups complete their selected work,
the parent closes both derived descriptors and detaches every observer. Only
the selected tasks own target graphs. The first task restores native bindings:
its ten private graphs retire and the peer's ten plus the two shared additions
remain live. The second restores: all22 IDs disappear while both tasks are still
alive. Only ENOENT counts as retirement. The same66 graph observations pass in
an independent guest that never attaches observers;132 observations pass across
the two compiled arms. [Lifetime counts](../../archive/experiments/rt-live/memory-shared-data/compiled-lifetime-counts.csv),
[probe-free leases](../../archive/experiments/rt-live/memory-shared-data/leases-leases.csv).

Binding rollback preserves committed state: sealed mappings still reject munmap
and retain peer-written bytes after restoration. Their process exit owns final
VMA teardown; this is not effect undo or migration. Representation,
synchronization/lock order, ownership/lifetimes, callbacks, in-flight calls,
migration and rollback are distinguished in the
[compatibility obligations](../../archive/experiments/rt-live/memory-shared-data/compatibility.csv). The tested
versions are same-source specializations; the kernel's native memory algorithms
and locks remain behind checked calls. Bounded interleavings do not prove two
different stateful algorithms compatible. General PoCs5/6 remain unaccepted;
the original closed six-hour timebox is unchanged. Existing conflicting-policy
usefulness evidence remains the separate
[SQLite eager/demand experiment](policy-conflict/analysis.md), not a new timing
or algorithm claim from this run.

## Costs and preserved failures

No timing study ran. Cold composition adds no hot-path operations, but the
existing task-table load/indirect dispatch remains; zero total overhead is not
established. The actual mseal JIT body is44 instructions/168bytes versus native
9/32. Its three pt_regs loads retain JIT address checks; entry/frame/null-check
instructions also remain. No removal of those checks is claimed.
[Decoded instructions](../../archive/experiments/rt-live/memory-shared-data/instructions.csv),
[body sizes](../../archive/experiments/rt-live/memory-shared-data/code-counts.csv).
All six complete manager admissions process348,700 instructions under the
unchanged1,000,000 limit. The added mseal root processes13 instructions.
[Manager admission](../../archive/experiments/rt-live/memory-shared-data/manager-admission.csv).

The first attempted added export was madvise. Both its native machine code and
compiled body return constant ENOSYS on this image, despite being linked.
Its two rejected guests contain512 failed memory expectations and two BusyBox
setup failures each. The initial controller summary counted only two child
exits; this step fixes it to propagate child check counts, and collection reads
every per-check row. Missing `/tmp` is repaired by `mkdir -p`. Those failed runs
supply no final coverage or differential credit. Mprotect was also considered,
but is not in the common linked cohort; it stays native in the final workload.
[Rejected-run failures](../../archive/experiments/rt-live/memory-shared-data/preceding-failures.csv).

The first collector comparison correctly stopped because descriptor presence
is0 in native and1 in compiled. Its two differing rows and failure are retained;
collection now keeps those passing role-specific controls separate from the
3,376 equal rows. No guest rerun or dropped functional failure supplies that
reader correction.

Raw evidence: `results/rt-memory-shared-20261018-01/`, including all five KVM boots,
failed candidate/source, frozen final loader/objects/authority/IR, recipes,
static dumps and actual kernel/image references. Inputs and outputs are retained
in ZIP archives before expanded duplicates retire. All21 preceding target
objects and their authority remain exact; mseal is rebound from the canonical
already-linked Batch05 body using the ordinary image linker, with one descriptor
change and no GEP change. [Unchanged inputs](../../archive/experiments/rt-live/memory-shared-data/unchanged-inputs.csv).
This adds **zero new global linked names**: the previously measured common
cohort remains2,518 (scheduler272, canonical BusyBox149). No whole-image guest or
batch ran in this step. Replay uses the frozen `recipes/rt-memory-build.py` and
`recipes/rt-memory-kvm.py` from inputs.zip with paths adjusted to the extracted
closure and retained image; final controller roles are original/compiled/leases.

## Pushed evidence and cleanup

After evidence commit `63516cff2` reached origin/main, retired491 owned
expanded build/raw files (13,058,048 allocated bytes). Four replay
ZIPs pass CRC; all11 retained archive/canonical/image files remain byte-identical.
Both RT build roots remain and no third was created. The deletion inventory and
receipt remain under the raw run's `cleanup/`.
[Removed roots](../../archive/experiments/rt-live/memory-shared-data/cleanup.csv),
[Retained inputs](../../archive/experiments/rt-live/memory-shared-data/retained.csv).
