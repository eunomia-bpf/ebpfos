# Fork retains original mapping methods after parent unmap

**Question:** If fork inherits a reader mapping, does parent unmap leave the
child's original fault and close methods alive until the child unmaps?

**Setup:** Two Unix datagram receivers queue each other and two native reader
files. Map one reader read-only and shared; leave it untouched or prefault
it. Check a rooted collection, close all socket and reader descriptors, then
fork. The child closes inherited writers and control descriptors and waits
without touching the mapping. Collect the socket cycle, unmap in the parent,
hold for 30 ms, then let the child validate the original layout and payload.
Update the shared page through the parent's writer, hold for 30 ms, validate
in the child and unmap there. Test both layouts, selected readers, last
receivers and parent page states twice: 32 cases in four-vCPU KVM Linux.

**Result:** All 32 passed. Fork added a second mapping holder; parent unmap
removed only its holder in 11.230–20.780 µs. The child's first access invoked
the original fault method in every case, including all 16 prefaulted-parent
controls, taking 9.410–17.700 µs for fault and validation. All 1,024 updated
payload bytes and both layout fields matched. Child unmap took
26.690–141.360 µs and allowed final reader release with zero mapping holders.
All 64 objects were freed and unload succeeded.

**What it teaches:** Fork copies mapping ownership and future methods, but
can omit the child's page translations. Prefaulting in the parent therefore
does not eliminate the child's future original fault callback. An effect
ledger must follow inherited mappings beyond the creating task. This native
diagnostic executes no eBPF or replacement and does not prove frame quiescence.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-inherited-mapping).
Raw: [`results/px1-scm-rights-cycle-inherited-mapping-20261010a/`](../../../../../results/px1-scm-rights-cycle-inherited-mapping-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/measurements.csv
```

Next question: does successful exec discard this inherited mapping and release
its reader, while failed exec preserves the mapping and original callbacks?
