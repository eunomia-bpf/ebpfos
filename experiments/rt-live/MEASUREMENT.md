# Measure work through the named link interface

`function_measure.cpp` is a client of the resident command interface. It owns
no linker, verifier, entry adapter or policy. Use the same controller, manager,
ready catalog and running image as named linking.

Build the client through the shared builder:

```python
from pathlib import Path
import sys
sys.path.insert(0, "experiments/rt-live")
from function_measure_build import build_measurement
build_measurement(Path("BUILD"), Path("RECEIPTS"))
```

Run it inside the guest, keeping `/output` available for receipts:

```sh
BUILD/function-measure CONTROLLER CATALOG MANAGER /output resident PLAN
```

Replace `resident` with `native` for a separate oracle with no controller,
objects or entry bindings loaded. A plan contains arbitrary catalog names
and executable argument vectors:

```json
{
  "functions": ["__x64_sys_munmap"],
  "rounds": 4,
  "samples": 4,
  "warmups": 1,
  "workloads": [
    {"name": "application", "argv": ["/workload", "@OUTPUT@"]}
  ]
}
```

`@OUTPUT@` is replaced with a unique per-job output prefix. Commands execute
directly through `execv`; no shell parsing or function-specific adapter is used.
The client pins itself and its children to CPU0. Cold verification/link and
restoration precede measured rounds. Every round runs native, linked and native
phases with identical argv, recording warmups separately. Native neighbors
retain the same loaded controller and program bodies. Refusals or incomplete
active sets stop the run; a successful application exit alone cannot turn a
failed link into a compiled timing sample. EOF invokes the service's existing
restoration and descriptor close.

`measurement-jobs.csv` records complete subprocess walls and return status.
`command-times.csv` records complete cold/warm command walls, including IPC,
verification where applicable and journaling. Both default to CLOCK_MONOTONIC_RAW.
Set plan `"clock": "CLOCK_MONOTONIC"` when matching ordinary kernel-call
windows timed by bpf_ktime_get_ns. The reader requires the selected clock in
every actual job, command and summary; timing sources are never mixed.
Application-owned inner timing tables may be retained separately. Command
walls are not isolated switch pauses, and syscall/application measurements
are not an ordinary inner-function binding price. Probe-free and observed
arms stay separate; per-process selection is not provided by this client.

The common reader `function_measure_report.py RAW --out TABLES` consumes the
standard `component_run.guest` output under `RAW/kvm/` and the exact plan from
`RAW/consumed-inputs.zip` member `build/plan.json`. It checks actual clocks,
job counts/results, acknowledged active sets and entry-byte receipts, then
extracts paired application and command-cost tables. Workload-specific
differential checks remain in the workload reader.

[First real KVM use and bounded costs](../eval/named-measure/analysis.md):
the already-linked munmap entry, unchanged libsodium and a syscall control.
This adds no linked original, verifier rule or execution runtime on the call path.
