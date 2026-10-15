# Direct prefix of a scheduler loop

Question: can a finite direct loop prefix, with private loop state promoted to
register values, beat four source steps per helper callback in `cpupri_find`?

Setup: LLVM18 C++ transformation of the retained, admitted 135-body scheduler
object; native and compiled bodies measured separately in KVM with fixed
direct calls, TSC and identical objects. A final guest alternates five compiled
forms over three resident copies. Normal verifier checks and limits remain.

Result: 8 guests, 34 full-object admissions, 207,552 matching timing windows /
2,329,440 timed source calls. The 128-step prefix is about 82 ns slower than
four-step callbacks at 100 buckets in the paired comparison; the 32-step prefix
is about 235 ns slower. The normal verifier processes 433,167 instructions for
the128-step form versus 19,586 for four-step callbacks in the real-entry load
context. No new Linux entries are activated.

What it teaches: eliminating callback crossings and promoting private state
is insufficient to improve this loop. Keep the previous four-step form;
inspect the remaining code generation before proposing a product change.
[Analysis and handoff](analysis.md), [paired results](paired-summary.csv),
[all per-input tails](latency.csv).

Raw evidence: `results/proto-sched-priority-direct-prefix-20261015-01/`.
`run.py --out <path> --stage build|context|native|step|quad|memory|ssa32|ssa128|paired`
records commands and source snapshots. Recovery requires the preceding derived
artifacts; raw retention/removal is recorded separately when cleanup occurs.

[Disk cleanup](cleanup.md) records removed predecessor raw archives. Existing
current-run inputs remain available for active code inspection; fresh replay
requires regenerating removed predecessor artifacts.

[Compiler frames](frames.csv) show 8–9 new driver spill slots after direct
prefix formation, despite a one-byte temporary after scalar replacement.
The final recognizer checks all enclosing state drivers; 16 host controls pass
and final-source replay reproduces all six executed transformed ELF objects.
