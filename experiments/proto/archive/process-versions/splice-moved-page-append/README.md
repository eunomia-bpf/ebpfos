# Appending to a moved, shared pipe page

**Question.** After a whole-buffer pipe splice preserves `CAN_MERGE`, can a
later destination write extend the moved anonymous page with a live `tee` alias?

**Setup.** A native Linux KVM client writes a seed, optionally creates an
alias with `tee`, and transfers the whole seed to another pipe using `splice`
or the `tee` control. It closes the original pipe, appends one or seven bytes,
records actual pages, reference counts, flags and lengths, then reads both
survivors to EOF. Three seed lengths (1, 7 and 4096), two tails, two alias
choices, two transfer methods and two repetitions give 48 cases. The observer
takes no page references and changes no buffer methods.

**Result.** All 16 small whole-buffer moves merge the append into the original
page; eight do so with a second live page reference. All 24 `tee` destinations
and eight full-page moves allocate a separate tail page. Alias lengths never
grow: they return only the seed, while destinations return seed plus tail.
All 98,688 returned bytes match, with 96 EOFs and zero history errors. Shared
merging append calls take 560–850 ns in these eight guest observations.

**What it teaches.** A merge flag permits extending this buffer's byte range;
it does not establish exclusive page ownership. Sharing a page does not
share the stored length. Migration must preserve shared storage and each
holder's range and flags together.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv),
[runtime lesson](../../../../../archive/lessons/px1-moved-pipe-page-append.md), and
[updated header lesson](../../../../../archive/lessons/freestanding-link-dependencies.md).
Raw: `results/px1-splice-moved-page-append-20261010a/` (failed native module
build, no guest; three gzip files, 2,115 bytes) and
`results/px1-splice-moved-page-append-20261010b/` (48 passing KVM cases; five
gzip files, 22,901 bytes), retained. The CSV has 54 records, 41,074 bytes,
including the build failure and two exact console reassemblies.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/splice-moved-page-append \
  --out results/px1-splice-moved-page-append-new-run
python3 experiments/proto/archive/process-versions/splice-moved-page-append/extract.py \
  --run results/px1-splice-moved-page-append-new-run \
  --out experiments/proto/archive/process-versions/splice-moved-page-append/new-measurements.csv
```

The existing image is read in place. The optional `--failed-run` extracts the
retained build failure. The parser rejoins only the two exact observed
insertions. This is sequential native execution; compiled eBPF replacement,
concurrent migration and code retirement are not demonstrated. No whole-image
batch ran.

Next question: does consuming a shared anonymous buffer cache its page for a
later write in that pipe, or does the remaining alias prevent reuse?
