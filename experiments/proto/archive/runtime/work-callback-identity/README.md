# Callback identity affects overlap and cancellation

**Question:** Does changing the stored work callback while its old body runs
invalidate serialization, compared with a stable outer entry and a version
snapshot?

**Setup:** A native module holds an old body on a completion in an unbound
workqueue allowing four active items. An unrelated item confirms another
worker can progress. Compare direct `work.func` rebinding, a stable outer
callback that snapshots an inner version, and draining before rebinding,
six cases each. Real four-vCPU KVM runs Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. Every code version and object stays
allocated; the direct control deliberately breaks Linux's unchanged-callback
condition.

**Result:** All 18 cases passed. Direct rebinding permitted overlap in all six:
new code ran on another worker while the old body remained held. Work busy
reporting became zero despite that held body, and synchronous item cancellation
returned in 0.71–1.13 us with old execution still active. Stable entry serialized
all six successors and kept each call wholly in version 1 or 2. Draining before
rebinding also prevented overlap; its drain took 10.417–11.403 ms including
an imposed 10 ms release hold. All 36 entries retained their tags.

**What it teaches:** The kernel uses callback identity together with the work
address to find executing work. Naive callback replacement changes the very
identity used for serialization and cancellation. Preserve that source
relationship or drain before changing it; clearing a pending bit or consulting
the advisory busy flag is insufficient. The stable entry is a native diagnostic
comparator, not a product runtime proposal. No compiled eBPF, actual old-code
reclamation or BTF migration was tested.

[Analysis](analysis.md), [18-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-work-callback-identity.md).
Raw: [`results/px1-work-callback-identity-20261010a/`](../../../../../results/px1-work-callback-identity-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary builds were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/work-callback-identity --out results/NEW-RUN
python3 experiments/proto/archive/runtime/work-callback-identity/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/work-callback-identity/measurements.csv
```

Next question: if the callback stays unchanged but a successor goes to another
workqueue, can the two bodies overlap, and which executing instance does item
cancellation join?
