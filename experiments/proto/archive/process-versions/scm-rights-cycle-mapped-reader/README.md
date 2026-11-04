# A mapping retains the original reader and fault methods

**Question:** Does a memory mapping keep an original file and its methods
alive after every descriptor and queued reference is removed, until unmap?

**Setup:** Two Unix datagram receivers each queue the other receiver and a
native reader. Map one reader's page read-only and shared, using the opposite
task creation selector. Leave the page untouched or fault it in. Close every
reader descriptor and sender. Request collection with one receiver retained,
hold for 30 ms, then close it and collect again. Read the original mapped
layout, update its payload through the surviving writer, check the update,
hold for 30 ms and unmap. Test both ring/linear assignments, selected readers,
last receivers and page states twice: 32 cases in four-vCPU KVM Linux.

**Result:** All 32 cases passed. Collection released the unmapped peer reader
within 1.409–12.734 ms of request start while the mapped reader stayed alive.
All 16 untouched mappings invoked their original fault methods afterwards;
the 16 prefaulted controls needed no second fault. All 1,024 updated payload
bytes and both layout fields matched. The mapping retained them for
30.095–34.480 ms. Unmap took 29.200–133.700 µs and allowed clean final reader
release after the mapping close. All 64 objects were freed and unload succeeded.

**What it teaches:** A mapping is a file owner and retains future fault and
close methods even with no reader descriptor or entered read. Collection of
queued owners does not remove that effect. This native diagnostic executes
no eBPF or component replacement and does not prove frame quiescence or
general mapping-replacement safety.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-mapped-reader).
Raw: [`results/px1-scm-rights-cycle-mapped-reader-20261010a/`](../../../../../results/px1-scm-rights-cycle-mapped-reader-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/measurements.csv
```

Next question: if fork inherits that mapping, does parent unmap leave the
child's original fault and close methods alive until the child unmaps?
