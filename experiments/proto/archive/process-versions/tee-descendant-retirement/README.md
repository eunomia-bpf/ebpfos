# A duplicate of a duplicate after its predecessors close

**Question.** If rebinding covers an original pipe and its first duplicate,
can a second-generation duplicate still call old methods after both known
queues are drained and closed?

**Setup.** A native KVM client uses real `tee()` calls to copy a buffer from
queue 0 to queue 1, then from queue 1 to queue 2. Two resident diagnostic
tables count entries and delegate to Linux's original methods. Three methods
rebind queues 0/1 after both copies, rebind all three after both copies, or
rebind 0/1 before the second copy. The client changes a source-file byte,
closes that file, reads both known queues completely and closes their
descriptors, then completes native `synchronize_rcu()`, holds 3 ms, and reads
queue 2. Two seed kinds, three methods, three sizes, two predecessor drain
orders and two repetitions give 72 cases.

**Result.** Rebinding only the two predecessors leaves every earlier
grandchild calling old confirm/release methods: 40 confirm and 24 release
entries after the grace period. Old release entry occurs 3.10538–4.89013 ms
after grace completion. All 48 control cases call new grandchild methods.
Every grandchild retains one page reference after its predecessors close.
All 216 pipe histories match and reach EOF: 295,488 bytes returned without
loss. Native grace waits took 3.39750–211.69331 ms.

**What it teaches.** Rebinding and retirement must follow copies of copies.
Removing every object in a list of first-generation effects does not remove
a later descendant's stored call target. The before-copy control shows that
a descendant inherits the binding present when duplication occurs.

**Evidence.** [Analysis](analysis.md), [key data](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-tee-descendant-retirement.md).
Raw: `results/px1-tee-descendant-retirement-20261010a/`, five compressed files,
55,323 bytes, retained. The adjacent CSV has 75 records, 94,579 bytes. The
first build, KVM execution and extraction passed. No whole-image batch ran.
This sequential native setup keeps all code resident; it does not establish
compiled eBPF replacement, concurrent publication or safe old-code unloading.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/tee-descendant-retirement \
  --out results/px1-tee-descendant-retirement-new-run
python3 experiments/proto/archive/process-versions/tee-descendant-retirement/extract.py \
  --run results/px1-tee-descendant-retirement-new-run \
  --out experiments/proto/archive/process-versions/tee-descendant-retirement/new-measurements.csv
```

The runner reads the existing image in place. This run needed no console
reassembly; preserve and examine any different interleaving before adapting
the extractor.

Next question: does a whole-buffer pipe splice transfer a stored binding
without calling `get`, while a partial splice creates another copied binding?
