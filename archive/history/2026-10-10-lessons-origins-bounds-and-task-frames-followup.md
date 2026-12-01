# Pointer origins, scalar bounds and suspended task frames

This documentation review extends the [previous source-field/L1 review](2026-10-10-lessons-field-identity-and-l1-replay-followup.md)
from `7fee1ec14fa14c795713f9dde415aa5e6a3e330d` through fixed parent source
`50922b86b1023a56e7b4025052d0dbfd9f30cc9c` (2026-10-10). The
[adjacent key CSV](2026-10-10-lessons-origins-bounds-and-task-frames-followup.csv)
lists every commit body and complete document read, scoped patches, changed
ledger projections, retained outcome limits and the four updated lessons.
Later concurrent publications belong to the next source review; checking
their catalog membership does not extend this outcome cutoff.

All 17 parent commit bodies and the 122-path change inventory were reviewed.
Complete readings cover six changed data analyses, the deferred-member WK
report, six primary experiment/compiler documents and both changed idioms.
The C++ table and pointer-origin changes and their host-control patches were
read completely, as was the five-line WK preparation change. Compiler-header,
selected-address and shared-commit lesson deltas were read separately; the
data index/inventory were inspected as changed name, allocated-byte and raw
status projections, not a fresh reading of the whole retained-data ledger.
The first projection assumed a `name` column and failed; inspecting the
actual `run` schema repaired this read-only audit. No data was modified.

[CONTRIBUTING.md](../../CONTRIBUTING.md), the 28-entry [Must read list](../../docs/dev/lessons.md#must-read),
[design](../../docs/design.md) and the current implementation phase/workstream table were
read before editing. No `docs/design.md` revision occurs in this interval.
Earlier full histories, design pivots, stopped workstreams and idiom coverage stay
inherited through the [October 6–10 coverage record](2026-10-06-to-now-problems.md),
[H1](before-2026-10-reading.md) and [H2](2026-10-01-to-06-reading.md).
This continuation does not claim to reread those earlier histories.

The first priority was current compilation and memory verification. U's
[SSA-origin analysis](../archive/experiments/u-imports/pointer-origins-20261010.md),
committed in [3bca42d8](https://github.com/eunomia-bpf/ebpfos/commit/3bca42d8ca8b0dddc4356b26731320fde238c4e8),
corrects a select joining a source pointer and an integer poison address:
the old two candidates become one candidate plus one integer-address event.
Twenty host controls and nine selected canonical bodies preserve source IR,
scalar output and authority spans; effective nullability remains true,
annotations and read promotions remain zero. This is neither an unsafe
admission nor an implemented construction/publication proof. The existing
[nullable-destination lesson](../lessons/nullable-reload-is-not-a-valid-write-destination.md)
now compares shallow instruction inspection with complete conservative SSA
origin accounting, and explains why unoptimized PHI/GEP/freeze controls matter.

V's [packed-result analysis and CSVs](../../experiments/v-verifier/PACKED-CELL-BOUNDS-20261010.md),
committed in [d06a1fb3](https://github.com/eunomia-bpf/ebpfos/commit/d06a1fb36b7a75a72b9dba5b56c40bf58959c522),
reports one focused independent stock admission, `acpi_ps_get_opcode_name`.
The constant-address PHI repair alone still rejects; exposing the immutable
cells' actual unsigned maximum also is required. The complete lowering grows
the root from 26 to 252 slots, with 963 processed verifier instructions;
no runtime price is measured. Its generic control matches 8,192 separate
native/eBPF KVM pairs, including mutable payload and volatile choice effects.
`acpi_ps_get_arg` still exceeds the unchanged 8,193-jump limit. The containing
WK result is pending. The existing [immutable-bounds lesson](../lessons/immutable-table-bounds.md)
now records these trade-offs, zero/full-width maxima and the mutable-storage
refusal. Selected-address, header-layout and CSV publication recurrences
already have producer updates in their existing lessons; no duplicate is added.

The [task-handover analysis](../../experiments/proto/archive/native-abi/task-switch-handover/analysis.md)
and the separate data records for [failed preparation](data/px3-task-switch-handover-20261010-01.md)
and [successful retry](data/px3-task-switch-handover-20261010-02.md) distinguish
native preservation from load-only BPF controls. The retry checks 2,048 native
handovers and times 880,000 more, excluding warmup. Split/direct medians are
28.490/28.361 virtual TSC ticks, with paired spread that does not resolve an
added cost. Two stock programs admit/JIT and two reject; none executes. R10
reassignment and scalar `thread.sp` dereference do not supply a continuation
contract. The producer's existing [task-frame lesson](../lessons/task-switch-suspended-frame-proof.md)
now has a problem paragraph, date/commit evidence and all six sections.
The additional continuation obligations and design options are marked as
inferences; no second verifier extension or whole-scheduler result is proposed.

The [deferred-member host control](wk-runs/wk-20261010T181917Z-deferred-members.md)
retains 288 identical terminal restores in each alternating arm and three
injected stage-cache misses. It removes 288 unused lists and 11,912,663 bytes
per hit arm while retaining the real image link's required six-member list.
All rows, decoded objects and logs match; 124 host tests pass. No compiler
or KVM call supplies new admission. The selected clocks exclude setup,
independent audit and publication. A failed compressed-container comparison
is retained: independent readback confines regenerated gzip differences to
timestamp bytes 4–7. The existing [recursive-preparation lesson](../lessons/repeated-recursive-source-closure-walks.md)
now compares unconditional writing with delaying serialization, and keeps
source graph computation distinct from its unused output file. The existing
[packaging lesson](../lessons/cached-log-recompression.md) retains the comparator
recurrence. Full incremental latency remains pending.

The six data analyses also retain [LFENCE cohort/header/plugin failures](data/p-inline-lfence-20261008.tar.gz.md),
[private-callback host-only scope](data/sc-private-callback-helper-20261010.tar.gz.md)
and [RCU/work/timer producer and frame-drain limits](data/px1-rcu-work-timer-shutdown-20261010a.md).
They refine existing evidence rather than introduce new problems. The
[completed WK status](../../experiments/wk-whole-kernel/STATUS.md) remains
13,964 compiled, 2,910 own-body admitted and 2,699 closure-complete of 20,965;
selected repairs and host preparation controls do not change that headline.
All-eBPF boot and BusyBox remain untested in this evidence.

Documentation checks retain every original non-heading line in order in the
four edited lessons and verify all six required sections, local links/anchors
and whitespace. The index is edited by hand, preserving existing entries
and the 28-entry Must read limit. The key CSV uses LF and stays below 1 MB.
This workstream creates no lesson file or results directory, reruns no compiler,
verifier or guest, copies no canonical IR/BTF/image, and deletes no raw output.
These checks validate the documents, not compiler soundness or OS safety.
