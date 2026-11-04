# Rebinding operations on a duplicated pipe buffer

**Question.** Does rebinding the original pipe buffer's operations also rebind
a buffer that `tee()` copied into another live queue?

**Setup.** A native C++ KVM client seeds a pipe with an anonymous write or a
spliced memfd page. A diagnostic module installs an old operations table whose
methods count calls and delegate to Linux's original methods. The client
duplicates the buffer with actual `tee()` and compares three edits: rebind
only the original after duplication, rebind both queues after duplication,
or rebind the original before duplication. It closes the source file,
completes native `synchronize_rcu()`, holds 3 ms, and reads both queues to EOF
in either order. Two seed kinds, three edits, three sizes, two drain orders
and two repetitions give 72 cases. Both tables and all code remain resident.

**Result.** Source-only edits leave the duplicate using the old table in all
24 cases: 40 old confirm entries and 24 old release entries occur after the
completed grace period. Old release entry occurs 3.09317–3.19881 ms after
grace completion. Both-queue and before-duplication edits route every later
read/release to the new table. All 144 pipe histories match, all reach EOF,
and all 196,992 queued bytes are returned. Native grace waits took
3.30002–8.84295 ms. These are instrumented native observations, not a compiled
component switch or code-reclamation test.

**What it teaches.** Sharing a page does not share the buffer's stored
operations pointer. Duplicating an operation-bearing object creates another
binding to update or keep alive. Draining entered calls and waiting for RCU
do not stop a later read from entering the old table in an untouched queue.

**Evidence.** [Analysis](analysis.md), [key data](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-tee-operations-rebind.md).
Raw: `results/px1-tee-operations-rebind-20261010a/`, five compressed files,
41,153 bytes, retained. The CSV contains 77 records, 61,804 bytes. The first
build, KVM execution and extraction passed. No whole-image batch ran.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/tee-operations-rebind \
  --out results/px1-tee-operations-rebind-new-run
python3 experiments/proto/archive/process-versions/tee-operations-rebind/extract.py \
  --run results/px1-tee-operations-rebind-new-run \
  --out experiments/proto/archive/process-versions/tee-operations-rebind/new-measurements.csv
```

The existing small runner reads the kernel image in place. The extractor
rejoins only two exact observed console insertions; any different insertion
needs examination before adapting the parser. Table edits occur without
concurrent pipe users; atomic publication, sleeping callbacks, migration,
verifier admission and retirement of old code are not measured.

Next question: after a second `tee()` duplicates the first duplicate, does
rebinding the two known queues leave a third queue entering old methods?
