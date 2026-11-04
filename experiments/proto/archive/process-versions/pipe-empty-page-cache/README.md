# Empty pipe page ownership and reuse

**Question.** Does consuming a shared anonymous pipe buffer cache its page for
later writes, or does a remaining alias prevent reuse?

**Setup.** A native KVM client uses two real ordinary pipes and four orders:
no alias; original consumed while alias stays live; alias consumed first;
original then alias consumed before rewriting. It records queued buffers and
both actual page-cache slots after a one-byte prefix read, full consumption,
native RCU grace, and new writes to both pipes. Three seed lengths, three
rewrite lengths and two repetitions give 72 cases.

**Result.** A release with another queued holder never caches the page in
that pipe. The final consumer caches it with one reference. All 54 cases
with both queues empty retain the original cached page across RCU; the other
18 keep it queued in the alias. Original rewrites reuse it in 36 cases, alias
rewrites in the other 36. All 369,360 returned bytes match, with 144 EOFs and
zero history errors. Native grace intervals are 3.53228–320.43943 ms.

**What it teaches.** Empty queues can retain owned storage. Reuse follows
the pipe that cached the final reference, while the reused page receives a
new buffer range and merge flag. Migration must preserve the cache fields
as well as queued buffers; cache ownership does not itself describe stored
callback ownership.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-empty-pipe-page-cache.md).
Raw: `results/px1-pipe-empty-page-cache-20261010a/`, five retained gzip files,
39,665 bytes. The adjacent CSV contains 75 records, 63,719 bytes. The first
build, KVM execution and extraction passed; all rows are intact.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-empty-page-cache \
  --out results/px1-pipe-empty-page-cache-new-run
python3 experiments/proto/archive/process-versions/pipe-empty-page-cache/extract.py \
  --run results/px1-pipe-empty-page-cache-new-run \
  --out experiments/proto/archive/process-versions/pipe-empty-page-cache/new-measurements.csv
```

The existing image is read in place. The observer takes no extra page
references and changes no page, buffer or cache fields. This measures
sequential native Linux, not compiled eBPF migration or code retirement.
No whole-image batch ran.

Next question: does resizing an empty pipe's buffer ring preserve these
cached pages and their reuse behavior?
