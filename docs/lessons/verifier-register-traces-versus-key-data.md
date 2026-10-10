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
rule remains in [AGENTS.md](../../AGENTS.md); LS owns the lesson index.

The separate [numbered-failure lesson](numbered-failure-text-filter.md) records the later [1afb136f](https://github.com/eunomia-bpf/ebpfos/commit/1afb136f) correction: an overbroad numeric-prefix exclusion then removed real rejection text. This file covers oversized key-data selection; both corrections preserve the original execution scopes and claim no new KVM run.

## Root cause

The reader recognized an assignment token without classifying the line's role. Verifier register states use that same token, so the selection copied raw proof diagnostics rather than key results. The approximately 211-MB extract and corrective filter establish this reporting defect; the original admission outcome is unaffected.

## Options and trade-offs

Keeping all logs preserves diagnostic detail at large disk/review cost. Splitting the same detail below 1 MB satisfies a per-file size check but does not produce small key data. Selecting named verdicts, counts, timings and actual reasons costs parser maintenance and retains the useful observations while compressed raw stores the full trace. Narrower filters need negative controls so they do not drop failures. These choices leave Linux fidelity, unchanged stock acceptance and runtime performance intact and fit [Design Measurement](../design.md). A report's line count is not an experiment count.

## Decision and rule location

[The result reader](../../scripts/results-records.py) owns selection; [AGENTS.md Execution evidence](../../AGENTS.md) owns analysis, small extracts and deletion ordering. Previously removed raw is not represented as freshly reread; retained source coordinates can support reduction of an existing extract.

## Notice it early

Inspect sampled CSV values and total size, not only each split's size. Compare real result/failure lines with instruction/register trace lines and verify both selection and exclusion. Preserve per-function verdict and cause separately from its proof trace.

## Related lessons

[Numbered failure text](numbered-failure-text-filter.md), [outcome-column selection](result-outcome-column-selection.md), [bounded previews](bounded-log-previews.md), [publication before deletion](raw-retention-before-data-publication.md), [disk pressure](disk-pressure.md).

The `i-array-unified-20261005` extract then exposed a different excess: 1,738,489 selected log rows included tens of thousands of identical BPF stack-limit diagnostics per compressed code-generation log. This yielded about 727 MB of CSV for one run. The reader now stores an identical selected line once per member, with its occurrence count and first/last source-line coordinates. Function names and differing diagnostic text stay distinct; diagnostic repetition counts are not counts of independent compilations or executions. The duplicate-heavy unpublished CSVs were discarded and the retained raw is reread before publication. Raising the stack budget suggested by the historical compiler text remains outside the repository safety rules.
