# The pending-signal entry now switches

Original `recalc_sigpending_tsk` now runs as verified eBPF at its real Linux
entry and switches as a ninth component group. Coverage becomes **18 published
BusyBox-path entries / 1,012 (1.78%)**, with **19 distinct original bodies**
observed, including the existing direct VMA member. This adds one entry and
one original body; it changes no WK admission count. The selection remains
WK's completed `20261014T221552Z` own-body/closure row, rather than the later
807 compilation-only result. The small closure owns a real signal-flag write,
has ordinary Linux callers and needs no new native registration.

Raw evidence is compressed under:

- `results/rt-pending-entry-image-20261015-01/`: recovered native link inputs,
  failed links/BTF generation, final L1 image commands and kernel publication.
- `results/rt-busybox-pending-link-20261015-01/`: separate native and compiled
  four-vCPU, 1-GiB KVM guests, original source, emitted objects and verifier logs.
- `results/rt-pending-link-regression-20261015-01/`: a fresh separate
  native/compiled pair for the preceding eight groups on the rebuilt L1.

The [README](pending-link-README.md) gives the runner. The
[coverage](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/coverage.csv), [programs](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/programs.csv),
[verifier](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/verifier.csv), [switches](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/trials.csv)
and [checks](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/checks.csv) are extracted from those actual runs.

The only L1 source change permits the already registered byte/halfword atomic
family in non-sleepable component replacement entries. Its instruction
proof, destination bounds, scalar value and current-function field checks
stay intact. The operation needs no CPU or interrupt capability. Ordinary
tracing observers remain excluded. Kernel commit `948cc21f6` was pushed before
the parent gitlink. This is the project's L1 with its existing approved
memory/global-function checks and replacement substrate, not an unmodified
upstream kernel. LLVM is 18.1.3, pahole 1.31; all logged verifier limits remain
1,000,000. Final bzImage SHA256 is
`9f9942cc643322660bb6c080742c80efdf2a50f5db0194d0c10d3d696a15cf1d`.

Both source versions retain the original one-byte locked OR of mask 2 into
`task_struct.thread_info.flags` at offset 0. Their pre-load field tables grant
only that byte to the original writer. The real attachment is BTF FUNC 58037,
prototype 19248, with its original task pointer and Boolean result; the
existing operation resolves to FUNC 36502. Members remain compiled direct
subprograms. Versions use 314/316 slots, five functions and 1,797/1,807 JIT
bytes; verification processes 5,580/5,591 instructions. The compiled C manager
processes 4,113. No private SYSCALL writer is executed.

The real negative controls are decisive: removing source authority refuses
with EACCES after 109 instructions at the proof's byte store, naming the
missing authority for function 3, offset 0, size 1. Loading the same writer as
an ordinary tracing observer retains ENOENT at zero instructions because the
operation is unavailable in that context. Neither refused program executes.
[Controls](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/controls.csv), [fields](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/fields.csv).

Eight old signal calls on CPU 1 remain in flight until the compiled manager
on CPU 0 has started publication. The observer on CPU 2 explicitly releases
each old call; every release precedes loop expiry. Each call's first and last
version agree, all eight other journals remain byte-identical, and publication
reaches epoch 9. The inverse reaches ABSENT (state 4), epoch 10; both retired
counters stop under another BusyBox workload. These eight switches add to the
preceding 64, giving **72 held switches**. The median new switch is **428.581
ms**, including the diagnostic hold, entry update, grace periods and transport.
The instrumented queue-case medians are 55.760 microseconds native and 53.220
microseconds compiled for four cases. These are end-to-end diagnostic timings;
they establish neither a speedup nor zero ordinary-call overhead.

Both guests match 32 signal-queue cases: standard-signal coalescing, realtime
multiplicity, pending bits, empty-queue EAGAIN and exact mask restoration.
Eight further cases deliver two accepted signals exactly once and restore
raw actions. BusyBox handler output matches. Both compiled versions observe
16 true source results with the flag set, alongside false results and 21,488
BusyBox calls each. Total compiled calls after removal are 45,558, all complete;
there are 42,976 BusyBox calls before removal in both guests. The native
observer continues through the absent-entry workload and ends at 45,314 calls
and 43,104 BusyBox calls; these unrelated total counts are not equated.
[Queue cases](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/cases.csv), [deliveries](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/delivery.csv),
[counts](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/counts.csv), [flag checks](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/kinds.csv).

All 103 new report checks pass, along with 85 direct-member, 95 timestamp,
75 lifetime and 428 current/424 fresh inherited checks. Scopes overlap. The
four extra current inherited checks inspect the limits in the two accepted
and two refused load logs; they add no admissions. Eight preceding source
modules and sixteen authority tables match the fresh same-image comparison
byte for byte. The older preparation/refusal report still reproduces its 109
checks through the repaired reporters.

Two build failures were repaired without substituting source bodies. The
retained thin archive had 39 missing members among 1,046. Compact relocated
member numbers differed from original export numbers: the first recovery
selected a timekeeping object for an event object and the link refused duplicate
symbols. The recorded relocation manifest and ordered export composition
recover the correct providers. Rebuilding older native objects with current
BPF headers then produced conflicting `x86_pmu` BTF graphs; the unchanged
prototype resolver refused EEXIST. Replaying their recorded `e6c841aa0` header
version, while retaining the four replacement-substrate objects, restores
strict linking. Original C bodies and existing export transformations remain.
The [39 recovered inputs](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/recovered-inputs.csv) and
[image record](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-data/image.csv) identify the final inputs. Canonical
IR/BTF/images were borrowed in place; no whole-image eBPF batch ran.

Report extraction also exposed historical image assumptions: authority tables
and six attachment IDs were hard-coded to the earlier L1. The report chain
now accepts an explicit same-image source comparison and reads attachment IDs
from the actual image using libbpf. Exact comparisons and load checks remain;
legacy reports retain their measured historical IDs. The additive image
metadata command was executed separately against the already executed image
after the guests; no BPF or guest behavior was changed to repair these reports.
The failed report attempts remain compressed.

This is a compatible code-only switch. Signal queues and completed deliveries
remain live Linux state, not rollback snapshots. The source registers no
callback, timer, work item or operations table; only the entry publication has
an inverse here. Complete source-effect discovery, all live users/aliases,
joint BTF-generated layout migration and rollback, saved frames and physical
retirement remain open. The diagnostic hold is bounded evidence, not a proof
of general switching or lifetime discovery. Generated step build inputs are
compressed before retirement after push; the final image remains recoverable
from the raw archive.
