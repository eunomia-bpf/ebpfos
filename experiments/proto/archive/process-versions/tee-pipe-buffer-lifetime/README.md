# Duplicated pipe buffers after original owners close

**Question.** After `tee()` duplicates a pipe buffer, do closing the original
pipe and source file and completing an RCU grace period remove the queued
page and operations from the surviving pipe?

**Setup.** A native C++ KVM client seeds an ordinary pipe with either copied
bytes or a spliced memfd page. It duplicates the buffer using `tee()`, with
independent writes of the same bytes as controls. It changes one file byte,
closes the original pipe and file in both orders, completes an actual
`synchronize_rcu()`, waits 3/20 ms, then reads the survivor. A native module
observes actual page reference counts, page/table equality, flags and methods
without retaining page references. Two seed kinds, two duplication methods,
three sizes, two close orders, two holds and two repetitions give 96 cases.

**Result.** Every `tee()` adds one page reference. All 48 duplicated pages and
their operations tables remain queued after both original owners close and
the grace period completes. The surviving page has reference count 1 in all
96 cases. All 24 file-page duplicates return the changed byte. Every survivor
returns its full seed: 131,328 bytes total, with no loss. RCU waits took
5.45962–73.19402 ms; the queued reference and stored methods survived them.
Native `tee()` syscall samples took 610–2470 ns. These are native observations,
not component retirement timings.

**What it teaches.** A completed grace period ends preexisting RCU readers;
it does not remove a live reference in another queue. Ownership and stored
operations follow duplicates beyond the object that originally queued them.
A total page reference count also includes kernel holders other than pipes;
the extract uses the observed baseline and records its initially wrong
assumption.

**Evidence.** [Analysis](analysis.md), [small key data](measurements.csv),
[ownership lesson](../../../../../archive/lessons/px1-tee-pipe-buffer-lifetime.md) and
[reference-count lesson](../../../../../archive/lessons/pipe-page-reference-count-includes-non-pipe-holders.md).
Raw: `results/px1-tee-pipe-buffer-lifetime-20261010a/` (seven compressed files,
45,613 bytes, retained). The CSV has 104 records, 59,278 bytes. The first
build/KVM run passed; the initial host extractor failed and was corrected.
All native code remained resident. No compiled eBPF replacement, migration or
old-code unloading is demonstrated. No whole-image batch ran.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime \
  --out results/px1-tee-pipe-buffer-lifetime-new-run
python3 experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/extract.py \
  --run results/px1-tee-pipe-buffer-lifetime-new-run \
  --out experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/new-measurements.csv
```

The existing small runner uses the kernel image in place. The extractor
rejoins only four exact observed insertions; retain and analyze any different
console interleaving before adapting it. Its host-failure record is emitted
only for a run containing the archived failed extraction.

Next question: does rebinding a pipe buffer's operations table also rebind a
duplicate created earlier by `tee()`?
