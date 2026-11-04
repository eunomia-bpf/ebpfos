# Exec outcome determines an inherited mapping's lifetime

**Question:** Does successful exec discard an inherited reader mapping and
release its reader, while early exec failures preserve its original callbacks?

**Setup:** Map one of two native readers read-only and shared, then queue both
readers in a Unix socket cycle. Check collection with one external receiver
retained, close every socket and reader descriptor, and fork. The child closes
inherited writers and control descriptors. Collect the cycle and unmap in the
parent. Leave the child's page untouched or prefault it, then execute the
static client again, a missing path, or a file with unsupported executable
format. Hold the child alive after the outcome. Failed attempts subsequently
validate the original layout, observe a shared-page update and unmap. Test
both layout assignments, selected readers, child page states, three exec
outcomes and two last receivers: 48 cases in four-vCPU KVM Linux.

**Result:** All 48 passed. All 16 successful execs released the last mapping
and reader before the new program reported, observed 0.687–9.643 ms after the
parent's trigger. All 32 ENOENT/ENOEXEC attempts retained one reader and VMA
through a 30.107–35.845 ms hold. Untouched pages invoked their original fault
method afterwards; prefaulted pages needed no second fault. All 1,024 updated
payload bytes and both layout fields matched. Explicit unmap after failure
took 15.310–111.670 µs. All 96 objects were freed and unload succeeded.

**What it teaches:** Successful exec replaces the address space and removes
mapping ownership independently of descriptor flags. These early failures
retain both existing page translations and future original fault methods.
An attempted exec is not a retirement boundary. This native diagnostic runs
no eBPF or component replacement and does not prove frame quiescence.

[Analysis](analysis.md), [48-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-mapping-exec).
Raw: [`results/px1-scm-rights-cycle-mapping-exec-20261010a/`](../../../../../results/px1-scm-rights-cycle-mapping-exec-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/measurements.csv
```

Next question: does splitting a mapping with mprotect create extra file
owners, leaving original fault and close methods alive after one part unmaps?
