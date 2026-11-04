# Rejected pipe shrink preserves occupied and cached state

**Question.** Does a rejected shrink of an occupied, wrapped pipe ring
preserve queued bytes, stored methods and separately cached pages?

**Setup.** A native KVM client warms one or two anonymous cache pages in a
four-slot ring, then queues two distinct file pages through real `splice`.
It closes the source file and requests either a one-slot shrink, which cannot
hold both buffers, or a successful two-slot shrink. Wrapped and contiguous
positions, three buffer lengths and two repetitions give 48 cases per run.
The observer changes no fields and takes no page references.

**Result.** Two KVM runs complete 96 cases. All 48 rejected shrinks return
`EBUSY` and preserve the ring pointer, indices, queued pages, ranges, flags,
stored methods, cached pages and observed accounting. This includes 32
rejections with only two or fourteen queued bytes. All 48 successful controls
replace the array and copy both buffers in order, retaining their pages and
methods. All 853,344 returned bytes match, with 96 EOFs and cache reuses.
Corrected-run rejected calls take 970–2,540 ns; successful controls take
1,640–2,770 ns. These observations establish no latency bound.

**What it teaches.** Free byte capacity does not imply free buffer slots.
A failed transition must restore accounting as well as preserve objects and
methods; the anonymous cache belongs to the parent pipe separately from the
buffer array. Successful movement of the array retains future method targets.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv),
[runtime lesson](../../../../../archive/lessons/px1-pipe-shrink-rollback.md), and
[reporting lesson](../../../../../archive/lessons/case-input-snapshot-name-collision.md).
Raw: `results/px1-pipe-ring-shrink-rejection-20261010a/` and
`results/px1-pipe-ring-shrink-rejection-20261010b/`, thirteen retained gzip
files, 58,991 bytes. The adjacent CSV contains 104 records, 78,437 bytes.
The first run passed behavior checks but duplicated an input/snapshot field
name. Its original client and failed host diagnostic are retained, and its
48 records are extracted by renaming only the first literal label. The
corrected run needs no label repair. One exact console insertion in the
first run is retained as a reversible JSON string.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-ring-shrink-rejection \
  --out results/px1-pipe-ring-shrink-rejection-new-run
python3 experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/extract.py \
  --runs results/px1-pipe-ring-shrink-rejection-new-run \
  --out experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/new-measurements.csv
```

The existing image is read in place. This is sequential native Linux,
not BTF layout migration, eBPF replacement or code retirement. No whole-image
batch ran. Next question: does successful growth wake an already sleeping
pipe writer, while a rejected shrink leaves its original wait intact?
