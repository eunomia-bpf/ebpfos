# File-page ownership in an ordinary pipe

**Question.** Does splicing a file page into an ordinary Linux pipe change
whether a later write can merge with its buffer, and what state does that
buffer retain?

**Setup.** A C++ client in a native four-CPU KVM guest seeds a pipe with either
`splice()` from a one-page memfd or a normal `write()` of the same bytes. It
then writes `A` or `ABCDEFG`, optionally changes the first source byte and
optionally closes the source file before reading. A native module compares
actual queued pages with the source folio and observes buffer flags, offsets,
cache mappings and stored operations under the pipe mutex. One/seven-byte and
full-page seeds, both methods, both tail sizes, mutation/close controls and
two repetitions give 96 cases.

**Result.** All 48 spliced seeds shared the source page, had flags 0 and never
merged with the later ordinary write. Copy controls had flags 16 and merged
in all 32 cases with room. All 24 source mutations in spliced cases appeared
in the pipe; copied bytes stayed unchanged. In 24 spliced cases, closing the
source removed its cache mapping while the pipe retained readable data and
stored confirm/release operations. All 131,712 queued bytes were read, with
no loss. Splice syscall samples took 1530–6610 ns; copy-write samples took
980–2660 ns, excluding the preceding file read. These are native samples,
not a throughput comparison or component switching latency.

**What it teaches.** An ordinary pipe is not necessarily a queue of private,
mergeable pages. A buffer can own a reference to shared file storage and retain
its operations after the source file closes. Migration and retirement must
preserve that sharing and follow the queued page and operation references.

**Evidence.** [Analysis](analysis.md), [small key data](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-spliced-pipe-page-ownership.md). Raw:
`results/px1-spliced-pipe-page-ownership-20261010a/` (five compressed files,
26,856 bytes, retained). The CSV contains 101 records, 41,952 bytes. This is a
native ownership experiment; it does not demonstrate compiled replacement,
BTF migration, code retirement or stock-verifier admission. No whole-image
batch ran.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/spliced-pipe-page-ownership \
  --out results/px1-spliced-pipe-page-ownership-new-run
python3 experiments/proto/archive/process-versions/spliced-pipe-page-ownership/extract.py \
  --run results/px1-spliced-pipe-page-ownership-new-run \
  --out experiments/proto/archive/process-versions/spliced-pipe-page-ownership/new-measurements.csv
```

The existing small runner uses the kernel image in place. The extractor
rejoins two exact observed console insertions; retain and analyze any different
interleaving before adapting it.

Next question: after `tee()` duplicates a pipe buffer, can closing the original
pipe retire its page and stored operations while the duplicate remains queued?
