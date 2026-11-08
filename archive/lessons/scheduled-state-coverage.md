# The analyzer required states the workload never forced readers to see

A finite history can be complete and correct yet miss the state classes needed by its experiment. An offline breadth assertion cannot create those observations after the writer has moved on.

## What happened

The [2026-07-31 preflight08 report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight08-selection-coverage-failure.md) records zero runner failures and complete traces, but both readers saw only final-file-1 plus absence despite five successful SETs. The analyzer required two selected states. The repaired generation rendezvous required each reader to validate two targets and absence before the writer advanced; it also distinguished ENOENT from other errors. Raw `results/experiments/namei-ext-target-lifetime-preflight/20260801T071055Z-target-lifetime-preflight08/`. Later normal/KASAN observations are scoped by [preflight10](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight10-kcsan-negative.md).

## Root cause

The runner and analyzer had different engagement contracts, so sufficient state coverage depended on scheduling.

## Options and trade-offs

Longer stress may increase coverage probabilistically. Explicit rendezvous makes required classes observable at instrumentation and scheduling cost, while separate concurrent stress avoids mistaking coordination for arbitrary overlap. Treating any error as absence changes Linux meaning. Full source behavior, stock safety and performance remain separate questions.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

List required state classes in the workload before running it. Recompute coverage from raw observations, and distinguish intended absence from unrelated failures.

The October 15 [timestamp runtime step/CSVs](../archive/experiments/rt-component-runtime/native-entry/timestamp-analysis.md) exposes a structural engagement miss. Both original normalization roots admit, but run03 cannot observe the intended held call from a tmpfs timestamp update. Tmpfs declares FS_MGTIME and takes the multi-grained setter path; the selected normalizer is bypassed there. The controller uses ramfs for the held update and BusyBox timestamp workload, retaining the original Linux setter and checking its actual entry rather than extending a timeout or inventing a private call. The admitted-but-incomplete run remains under `results/rt-busybox-timestamp-20261015-03/`; it establishes neither a timestamp switch nor a general quiescence failure.


The October15 [tracefs preparation differential/CSVs](../archive/experiments/rt-component-runtime/native-entry/owner-analysis.md) retains a native-only expectation failure before claiming another writer. Changing an instance directory UID to1008 leaves its selected tracing_on file UID1000 in run04, contradicting the diagnostic's assumed inheritance root. The final mount-root workload follows the directly observed native path, retaining48 exact inherited/explicit ownership cases in each guest. Fresh inheritance is exercised in the first trial; later trials retain Linux's explicit UID/GID flags. Both candidate compiled writers separately reject an enclosing-type read and never execute, so none of these native cases is promoted to compiled-writer coverage. Existing eight-component switching and prepared-descriptor reversal are reported separately. Raw differing UID values remain under results/rt-busybox-owner-20261015-04/.


The October15 [VMA member differential/CSVs](../archive/experiments/rt-component-runtime/native-entry/anon-member-analysis.md) initially observes only true original is_mergeable_anon_vma results in the native workload. Forking a faulted private mapping, replacing its middle pages and preserving the inherited outer anonymous-memory chains forces the false fork-child path. Each of64 final cases checks actual child/parent bytes and complete procfs mapping topology/permissions: child3/3 pieces versus parent split/restore3/1. Native observes128 false outcomes across the trial phases, matching64 in each compiled version; the genuine BusyBox prefixes also match. Holding the old helper on CPU1, publishing on0 and releasing on2 exercises a nested call rather than relying on an unrelated exec hold. Initial map/ABI refusals earn no source execution credit, and the result does not prove arbitrary enclosing-operation epochs or layout migration. Raw runs01 through05 and the fresh preceding pair remain compressed.
