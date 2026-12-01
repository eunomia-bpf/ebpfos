# Register assignments were mistaken for result fields

Treating every log line containing `=` as a measured result copies a verifier's instruction/register trace into committed key data. Splitting that oversized extract into small files does not distinguish useful observations from raw diagnostic detail.

## What happened

On 2026-10-10 [4afe679d](https://github.com/eunomia-bpf/ebpfos/commit/4afe679d) corrected the data reader's broad selection. A verifier's instruction/register trace contains many assignment lines, so
the CSVs for `results/p-asm-lifter-20261003.tar.gz` totalled about 211 MB.
Splitting that trace into files below 1 MB did not make it small key data.
It preserved too much raw log output and obscured the useful observations.

The reader now selects named results, verdicts, counts, timings, compiler and
image observations, and failure reasons. It excludes numbered instruction
and register-state lines, LLVM IR dumps and kernel command-line text from
result selection. Existing CSVs can be reduced using their member and line
coordinates without pretending that an already removed raw archive was read
again. A per-function failure or verdict is retained; the supporting full
verifier trace belongs in compressed raw storage.

The distinction affects reporting and storage, not verifier semantics or
admission. Diagnostic register states are useful while fixing a rejection;
the committed historical extract needs the observed reason and outcome,
with the original experiment's scope. The implementation is
[results-records.py](../../scripts/results-records.py). The evidence/storage
rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md); LS owns the lesson index.

The separate [numbered-failure lesson](numbered-failure-text-filter.md) records the later [1afb136f](https://github.com/eunomia-bpf/ebpfos/commit/1afb136f) correction: an overbroad numeric-prefix exclusion then removed real rejection text. This file covers oversized key-data selection; both corrections preserve the original execution scopes and claim no new KVM run.

## Root cause

The reader recognized an assignment token without classifying the line's role. Verifier register states use that same token, so the selection copied raw proof diagnostics rather than key results. The approximately 211-MB extract and corrective filter establish this reporting defect; the original admission outcome is unaffected.

## Options and trade-offs

Keeping all logs preserves diagnostic detail at large disk/review cost. Splitting the same detail below 1 MB satisfies a per-file size check but does not produce small key data. Selecting named verdicts, counts, timings and actual reasons costs parser maintenance and retains the useful observations while compressed raw stores the full trace. Narrower filters need negative controls so they do not drop failures. These choices leave Linux fidelity, unchanged stock acceptance and runtime performance intact and fit [Design Measurement](../../docs/design.md). A report's line count is not an experiment count.

## Decision and rule location

[The result reader](../../scripts/results-records.py) owns selection; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns analysis, small extracts and deletion ordering. Previously removed raw is not represented as freshly reread; retained source coordinates can support reduction of an existing extract.

## Notice it early

Inspect sampled CSV values and total size, not only each split's size. Compare real result/failure lines with instruction/register trace lines and verify both selection and exclusion. Preserve per-function verdict and cause separately from its proof trace.

## Related lessons

[Numbered failure text](numbered-failure-text-filter.md), [outcome-column selection](result-outcome-column-selection.md), [bounded previews](bounded-log-previews.md), [publication before deletion](raw-retention-before-data-publication.md), [disk pressure](../../docs/dev/lessons/disk-pressure.md).

The distinct [repeated-diagnostic lesson](repeated-diagnostic-extract-growth.md) records the 2026-10-10 `i-array-unified-20261005` extraction excess and exact-text aggregation repair. Removing register traces does not aggregate repeated relevant failure text.

The later October 9 SC compiler-report rereads exposed another expansion: deeply nested compiler-input JSON collections below the earlier 1,000-item cutoff generated more than a million CSV cells per run. The retained source-pointer-storage archive includes a 950-record `inspected-storage.json` with nested candidate inventories; the discovery/field/static snapshots are compiler inputs, not independent executions. On 2026-10-10 the reader reduced the non-outcome collection cutoff to 100, preserving collection lengths and categorical source facts (including closed/unknown/reason distributions). Lists with measured verdict, status, admission, mismatch, native/BPF result or first-failure fields still preserve outcomes. This changes reporting size, not compiler or verifier semantics. The reader labels key-data format revision 2; the largest retained SC extracts are reread before further publication/retirement.

The actual retained `sc-source-pointer-storage-20261009` check reduced 991,001 extracted rows to 36,481. Its 950-input collection count and `guarded-assembly.json` `admission_measured=false` field were checked in the replacement CSVs; all chunks remain below 1 MB. The category summaries traverse nested candidate failure data as well as direct fields. Collection histograms count source-property occurrences, not independently executed functions or admitted closures. The original archive remains available until publication and age eligibility.
