# Pipe ring resizing preserves separately cached pages

**Question.** Does resizing an empty pipe's buffer ring preserve its cached
pages and their later reuse?

**Setup.** A native KVM client writes and consumes one or two full anonymous
pages, then uses real `F_SETPIPE_SZ` for same-size replacement, shrink,
growth or shrink followed by growth. It observes the actual ring and both
page-cache slots after each call and native RCU grace, then writes and reads
a new history. Two warm-page counts, four paths, three rewrite lengths and
two repetitions give 48 cases.

**Result.** All 60 resize calls replace the ring and preserve cached page
identity and one-reference ownership. Twelve cases retain two cached pages
while the ring has one slot. Every rewrite consumes the first cached page;
the other page, when present, stays cached. All 360,576 returned bytes match,
with 48 EOFs and no history errors. Resize calls take 440–2,070 ns in this run;
these guest observations establish no timing bound.

**What it teaches.** Ring capacity and cached storage have separate lifetimes.
Migrating only the replacement array would omit live page-cache fields in
the parent object. A capacity/accounting count does not enumerate retained
cached pages.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv),
[runtime lesson](../../../../../archive/lessons/px1-pipe-ring-resize-preserves-cache.md),
and [updated CSV lesson](../../../../../archive/lessons/csv-writer-git-whitespace.md).
Raw: `results/px1-pipe-ring-resize-cache-20261010a/`, eight retained gzip files,
32,995 bytes. The adjacent CSV has 57 records, 36,012 bytes, including five
exact console reassemblies and the initial publication whitespace failure.
The first build, guest run and numerical extraction passed. Notice fields
use reversible JSON strings after embedded CRLF failed Git whitespace checking.
A TSC instability notice is retained; the console reports kvm-clock as the
active monotonic clock source without a later change.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-ring-resize-cache \
  --out results/px1-pipe-ring-resize-cache-new-run
python3 experiments/proto/archive/process-versions/pipe-ring-resize-cache/extract.py \
  --run results/px1-pipe-ring-resize-cache-new-run \
  --out experiments/proto/archive/process-versions/pipe-ring-resize-cache/new-measurements.csv
```

The existing image is read in place. The observer takes no page references
and changes no ring, cache or buffer fields. This is sequential native Linux,
not BTF layout migration, compiled eBPF switching or code retirement.
No whole-image batch ran.

Next question: does a rejected shrink of an occupied, wrapped ring preserve
queued bytes, stored methods and separately cached pages?
