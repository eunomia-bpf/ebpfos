# Read scalar global fields without repeated range guards

Question: can the compiler reduce the two largest new getter costs in the
[linked state study](../sched-linked-state-cost/README.md), while keeping the
same real globals and all verifier checks?

Setup: a C++ LLVM transform replaces two constant-offset scalar global reads
with exact read-only field views. Native ELF symbols and two appended BTF VARs
describe the **same bytes** in the original Linux allocations. Each view's
owner, field offset, scalar type, allocation size and storage lifetime are
checked before linking. Ordinary verifier bounds/read-only checks then apply.
No new data, native function, operation, verifier or JIT is introduced.

The full RT135-function object remains linked. Only two loads change their
symbol reference;134 original functions retain identical bytecode. All3533
slots,842 source-write rows and15,517 processed instructions remain unchanged.
The normal JIT produces43 bytes for each getter, versus82/75 bytes before.

| Getter | Native, separate KVM | Original compiled | Scalar view, separate KVM | Paired saving in one KVM |
|---|---:|---:|---:|---:|
| `housekeeping_enabled` | 2.81ns | 4.38ns | 3.13ns | 0.94ns |
| `sched_clock_stable` | 2.81ns | 4.38ns | 3.44ns | 0.94ns |

Values are medians of three copy medians for32-call windows. The paired run
alternates both resident objects and native controls on the same CPU. Copy
savings are0.63–0.94ns. Single-call timer resolution is about10ns; no sub-ns
individual-call or tail claim follows. Unchanged arithmetic code also moves
with placement; its complete distributions remain reported.

Result: **12 complete-object admissions, three normal verifier refusals,
85,728 matching timing windows /962,160 timed source calls**. Both stores refuse
`cannot write into rdonly_mem`; an8-byte read through the4-byte view refuses
its bounds. Four malformed host view descriptions also refuse. All135 bodies
independently check on every positive load, with every budget unchanged.

What it teaches: preserve the containing object for typed uses/writes, and
describe an exact scalar field separately for scalar reads. This lets the
existing checker prove a bounded, read-only access instead of requiring a
guarded kernel-record read. Do not replace mutable globals with constants or
copies, or delete generated guards. No function is hidden from verification.

[Analysis](analysis.md), [exact U/V/P/RT shape](handoff.md),
[paired results](paired-summary.csv), [separate guests](comparison.csv),
[code](code.csv), [alias addresses](aliases.csv), [refusals](negative.csv).
Raw: `results/proto-sched-scalar-global-views-20261015-01/`.

This adds no real-entry switch or BusyBox activation credit. RT owns the
quiescent switch/journal. Combined unchanged-object body coverage remains73/135,
with62 untimed; the complete latest WK set has206 admissions. These results
do not complete the whole-set cost ranking.

Reproduce `run.py --out results/<unique-run> --stage build`, then `--stage
image`, `negative`, `native`, `baseline`, `views`, `paired` in that order;
run `report.py --out ...` and `paired_report.py --out ...`. The scripts borrow
RT's retained inputs and the prior state fixture in place. Restore their owned
retained work trees before reproduction after scratch retirement. Python only
orchestrates tools/KVM/reports; transformations and metadata checks are C++.
