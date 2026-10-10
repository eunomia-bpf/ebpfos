# Per-CPU pointers

The [generic typed-store rule](memory-model.md) admits original-storage
`rcu_data.cpu` read/write controls (four/five processed instructions), not
executed. Scalar slots remain read-only, current-task slot loads remain scalar,
and now rejects the earlier NULL-reload invalid destination. The general
memory-model implementation continues before per-CPU rollout; no operator
wait or alternative storage representation is adopted. Current-task-only
bindings remain deferred to that general rule.

## Rule and stock control, 2026-10-10

Linux's areas, layouts, template addresses and dynamic allocations stay put.
`this_cpu_off` is a delta: base = `__per_cpu_start + delta`; a variable adds
its section offset. Another CPU uses `__per_cpu_offset[cpu]` and the same
template displacement. Never type the delta itself as bounded memory.

Stock `BPF_PSEUDO_BTF_ID` describes an original symbol as `MEM_PERCPU`;
`this_cpu_ptr` returns a struct `PTR_TO_BTF_ID`, whose fields get stock bounds
checks. The single-GS KOperation must implement that exact selection.
**This control proves helper typing, not single-instruction emission:** JIT
bytes call a helper that reads GS then adds the template. A pointer to the
whole DATASEC remains unsupported; no alternate storage representation is used.

The compiler preserves source width, volatility and selection points. Writes
use [field authority](kernel-writes.md) and the generic typed-store check;
non-null publication proofs and general CPU storage typing remain open.
Entry/re-entry must preserve Linux's preemption/migration conditions;
reacquire current-CPU selection after migration. Code switches retain the
areas; layout changes quiesce their users, migrate instances and publish
all users with one live version. Instance arrays are retired.

| Four-vCPU control, original storage | Admission |
| --- | --- |
| Canonical `rcu_is_cpu_rrupt_from_idle`, `context_tracking` reads | Yes; full-width reads retained |
| Canonical `sched_idle_set_state(NULL)`, `rq.idle_state` table | Yes, 6 instructions; not executed |
| Scalar `cpu_number` / `this_cpu_off` read, then write | Reads yes; writes reject `cannot write into rdonly_mem` |
| `current_task` slot then task access | Rejected: `invalid mem access 'scalar'` |
| Typed current-task helper into canonical `task_prio` | Helper global: 9; single-GS KOperation + inlined source: 4, executed |

The existing current-task KOperation emits one GS-relative MOV and the actual
inlined `task_prio` read matches five native-oracle priority results. Its
canonical global-call variant rejects `reference type('STRUCT task_struct')
is ambiguous`. This isolated control grants no general CPU-storage rule;
the current-task-only compiler binding is held and removed.

Scalar slots need a sound writable producer preserving layout/context;
the stock slot view is read-only. Current-task access needs its typed producer,
not promotion of a loaded scalar. The combined [memory-model decision](kernel-writes.md) rejects the unsafe
write candidate;
**no rollout or WK gain**. [Control/differential/raw](../../tests/typed-kernel-memory/README.md).
[Prior controls](../history/2026-10-10-per-cpu-pointers-before-typed-control.md).
