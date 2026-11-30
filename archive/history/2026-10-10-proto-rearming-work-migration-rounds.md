# Self-rearming work — retained report

Archived on 2026-10-10. The [current report](../../experiments/proto/archive/runtime/rearming-work-migration/analysis.md) remains one page. The original technical content below is preserved verbatim; commands keep their repository working-directory context.

## Original README

# Migrating a self-rearming work item

**Question.** Does flushing a Linux work queue finish a callback that requeues
itself? How can that callback's private state move to a new layout without
creating another old-layout invocation?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, built with GCC 13.3.0 and run with
QEMU 8.2.2. One work item on a private ordered queue holds private 24-byte
state. Old code reads `{id,count,flags}`; new code reads `{flags,id,count}`.
Each callback increments count. Hold the first old callback before its tail
enqueue and start a separate task that either flushes the queue or calls
`disable_work_sync`. Observe that task blocked in the operation, hold the
callback another 10 ms, then release it. Completions coordinate the test;
there is no timeout-based assumption that flushing has already begun.

The negative control flushes the queue, then holds the second old invocation
while inspecting the result. Eight positive cases disable the work item,
try an external enqueue while it remains disabled, manually migrate its
fields after the old body returns, replace the entry binding, enable the
item and run a finite chain of 64 new callbacks. Check id, flags and count
against the expected values after each migration.

**Result.** All nine cases passed and the module unloaded without warnings.

| Observation | Flush control | Disable and migrate, all eight cases |
|---|---:|---:|
| Old body's tail enqueue accepted | Yes | No |
| Old invocations | 2 | 1 |
| Work busy after operation returns | Running (`2`) | Idle (`0`) |
| External enqueue while disabled | Not attempted | Rejected |
| New invocations after resuming | 0 | 64 each |
| Final retained count | 2 | 65 each |
| Retained id and flags | Original layout | Both correct in new layout |

The flush returned in 13.48 ms while the next old invocation remained
active. Disable and drain took 11.14–24.24 ms, including the imposed 10 ms
hold and scheduling. The one-object field migration plus entry assignment
measured 30–40 ns without subtracting timing overhead; these single-object
figures do not establish a stable migration cost. Executing the resumed
64-callback chain took 0.092–10.313 ms.
These describe this run and do not establish latency bounds or comparative
throughput. Every case ended with a disabled, drained work item, cleared
entry and callback pointers, and a destroyed queue.

**What it teaches.** Queue flushing waits for the generation queued at its
start. Self-rearming work can create a later generation and keep old code
and old state active after the flush returns. Disabling the work item closes
that enqueue path and waits for the active body; retaining its completed
count then permits migration and an explicit resumption under the new code.
A canceled tail enqueue represents pending progress that the switch must
account for when it resumes the component.

This is a native diagnostic with explicit callback ownership, a manually
written migration and a runtime adapter. Both code versions remain mapped
until the whole module unloads. It does not discover arbitrary registration
graphs, generate BTF migration, replay arbitrary callbacks, test timers or
delayed work, migrate embedded Linux workqueue fields, unload versions
individually, prove the protocol or establish eBPF admission.

**Raw.** `results/px1-rearming-work-20261010a/`: `console.log.gz`,
`build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
`analysis.json`. The runner reads the existing kernel image in place and
removes temporary module and initramfs files.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/rearming-work-migration \
  --out results/px1-rearming-work-new
```

Follow-up question: if migration fails after disabling self-rearming work,
how can rollback resume the old chain without losing its completed increment
or running it twice?
