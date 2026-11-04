# Why RT refuses records containing callbacks

Question: which type comparison blocks the 24 refused members of RT's
111-entry scheduler candidate set?

Setup: read RT's retained KVM journal and its actual native/compiled BTF in
place. A small C++ diagnostic reproduces the current draft's record-layout
comparison and reports the first mismatch. A second host model adds complete
function-prototype comparison: return type, parameter count and each parameter
type. No kernel, verifier, loader or compiled body changes.

| Observation | Count |
|---|---:|
| Actual RT KVM preparation refusals (`EPROTOTYPE`) | 24 |
| Host comparisons stopping at the unsupported function-prototype kind | 23 |
| Those layouts matching with strict prototype comparison | 23 |
| Remaining scalar-pointer / array-pointer mismatch | 1 |
| New entries installed by this experiment | 0 |

Result: task and runqueue records stop at their embedded deadline timer's
function pointer; the CPU-frequency record stops at `update_util.func`.
`sched_get_rd` stops at `rcu.func`. Both sides have the same function-prototype
kind, which the current comparison rejects in its default arm. Seven host
controls retain return, argument, qualifier, size and offset refusals.

What it teaches: complete the missing checked type case, then rerun RT's real
preflight. This could unblock the layouts of 23 candidates; **110 installed
is a prediction, not an execution result**. The existing 87-entry publication
and whole-call quiescence work remain separate.

[P/RT handoff and analysis](analysis.md), [exact paths](findings.csv),
[actual refusals](refusals.csv), [controls](controls.csv).
Raw: `results/proto-sched-callback-layout-20261015-01/`, reading existing
`results/rt-scheduler-switch-20261015-05/entry-kvm-01-compiled/compiled/`.
There is no new KVM run or performance claim here. Verifier checks and limits
are unchanged.

Replay the host diagnosis: `python3 archive/experiments/proto/archive/native-abi/sched-callback-layout/run.py --out results/proto-sched-callback-layout-20261015-01`.

P's subsequent [paired KVM check](../../../../../../experiments/p-asm-files/entry-callback-layout-20261015.md) confirms **110 prepared together, zero activated**. [All 23 predicted names match](followup.csv); PX2 only reads those pushed journals, with no duplicate guest run. RT's retained handoff image is `.build/p-entry-callbacks-20261015/image-controlled/`.
