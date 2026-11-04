# A retry finds the replacement mapping at the same address

**Question:** If an address is remapped to a different object while its
original retry fault sleeps, does retry use the replacement file's methods
and layout or the original pinned file?

**Setup:** Native get_user enters an original file fault, which pins its
file, drops mmap's read lock and sleeps. Main unmaps that VMA, installs a
different file at the same address, closes its reader descriptor, optionally
prefaults its pages, and arms a 10/40 ms release timer. The original callback
validates its pinned file, puts it and returns VM_FAULT_RETRY. Distinct page
markers distinguish even same-layout objects. Two original layouts,
same/different replacement layout, cold/prefaulted pages, two offsets and
two holds give 32 KVM cases.

**Result:** All 32 passed. Every load read replacement bytes while its
original callback validated original state. Sixteen cold replacements
received a new fault with FAULT_FLAG_TRIED; sixteen prefaulted replacements
needed no additional callback. Same-layout loads read the replacement's
distinct magic. Different-layout loads read replacement payload at the
unchanged byte address. Old native unmap bodies took 3.07–21.91 µs; fixed
replacement mmap took 2.46–13.80 µs. All 64 objects, 192 pages and 32 pins
were released.

**What it teaches:** A file pin preserves an entered callback's object;
it does not bind later address lookup to that file. Linux retries against
the current VMA and preserves byte-address behavior, including changed
field meaning. This is native object/address reuse, with no eBPF switch,
layout migration or code reclamation. Intentional waits dominate load
times. Raw retains a TSC-instability diagnostic; times are instrumented
observations, not benchmark rankings or latency bounds.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-retry-rebind.md).
Raw: [`results/px1-mapping-retry-rebind-20261010a/`](../../../../../results/px1-mapping-retry-rebind-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-retry-rebind --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-retry-rebind/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-retry-rebind/measurements.csv
```

Next question: can a single native copy_from_user retain an original-page
prefix and copy a replacement-page suffix when address reuse occurs during
a retry fault after some bytes have already been copied?
