# A user copy can span two mapping objects

**Question:** Can one native copy_from_user retain original bytes and copy
replacement bytes after a retry fault drops mmap's read lock and the source
address is reused?

**Setup:** A small native module and C++ client copy 72/96 bytes across a
page boundary. Original page zero is prefaulted. The page-one callback pins
its file, drops mmap's read lock and sleeps. Main unmaps the original VMA,
installs a different file at the same address, optionally prefaults its
pages, and closes its reader descriptor. It records the blocked copy's
96-byte destination, then releases the callback after 10/40 ms. The
callback validates its original file and returns VM_FAULT_RETRY. Two
original layouts, same/opposite replacement layout, cold/warm pages, two
prefix lengths and two holds give 32 KVM cases. Distinct object bytes
identify even same-layout replacements.

**Result:** All 32 completed with zero uncopied bytes. Every final buffer
retained 4/28 original bytes followed by 68 replacement bytes. In the
8-byte-prefix cases the destination already held all eight original bytes
while blocked; resumption overwrote its last four with replacement bytes.
In the 32-byte-prefix cases it held 28 original bytes and four untouched
sentinels; resumption filled the remaining bytes from the replacement.
Cold replacements faulted on both pages; prefaulted replacements needed no
additional callback. Old native unmap bodies took 4.73–41.84 µs; replacement
mmap took 2.59–13.93 µs. All 64 objects, 192 pages and 32 file pins were
released. An earlier attempt stopped at an overly restrictive fixture
assertion and is included in the analysis and its own CSV.

**What it teaches:** Successful user copy is not a snapshot of one mapping
object. Retry can revisit bytes before the faulting page and replace part
of an earlier destination prefix. File lifetime and VMA lifetime do not
provide input consistency. These are bounded native x86-64 observations;
no eBPF switch, layout migration or code reclamation is tested. Intentional
waits and shared-host scheduling dominate call times.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[failed-attempt CSV](failed-attempt.csv),
[lesson](../../../../../archive/lessons/px1-mapping-retry-copy.md).
Raw: [`results/px1-mapping-retry-copy-20261010a/`](../../../../../results/px1-mapping-retry-copy-20261010a)
and [`results/px1-mapping-retry-copy-20261010b/`](../../../../../results/px1-mapping-retry-copy-20261010b),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-retry-copy --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-retry-copy/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-retry-copy/measurements.csv
```

Next question: does changing the kernel destination's alignment change
which original prefix bytes a resumed native user copy retains or
replaces after the same address reuse?
