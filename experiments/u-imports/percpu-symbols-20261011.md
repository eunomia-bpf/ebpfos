# Original per-CPU symbols: GS read step

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Original-symbol BTF typing; single GS reads; selection at the source read | WK pending; focused `rcu_is_cpu_rrupt_from_idle` reject→admit. `_prb_read_valid` emits | Canonical GS current-task read + source `task_prio`: 5/5 separate native priority cases |
| Source fields follow typed CPU objects and exact final writer names | WK pending; sampled writer still rejects its untyped stored value | Load only: wrong-owner authority and scalar pointer stores reject |

Raw **`results/u-percpu-symbols-20261011/`**, compressed: four-vCPU KVM,
LLVM 18.1.3/pahole 1.31, unchanged limits, **0 annotations**.
[All verdicts/messages](percpu-symbols-20261011-verdicts.csv),
[comparisons](percpu-symbols-20261011-differential.csv),
[compilation](percpu-symbols-20261011-compile.csv),
[WK baseline](percpu-symbols-20261011-wk-baseline.csv),
[host checks](percpu-symbols-20261011-host.csv),
[identities](percpu-symbols-20261011-identities.csv).
No canonical IR/BTF/image was copied. Kernel **0a490e24d** was pushed first;
P's subsequent kernel/gitlink includes it. The executed image is identified
by SHA: base 094d11884 plus U's step and concurrent cache-control edits,
not a clean image of the new commit.

Eleven original-storage load controls: **5 admit / 6 reject**. JIT bytes
retain single GS MOVZX/MOV and selected-object GS ADD. Nullable destinations,
scalar 7, changed templates, bounds violations and missing authority reject.
The real RCU global independently admits (23 processed instructions).
The repaired writer binder reaches `stored value is not a BTF pointer`;
permission only for its caller still rejects `field authority missing`.
**No store executes.** Host counts: 14 CPU, 15 object-argument, 25 write-table
and 12 owner-binding controls pass.

Execution uses the actual GS instruction from canonical
`copy_from_kernel_nofault` and inlined source `task_prio` on the live task.
Separate native Linux runs original `task_prio` IR on a private source object
populated from `getpriority`. Five valid priorities match; this does not test
native GS-slot substitution, migration stress or invalid-pointer faults.
Stock probe reads may return zero where native Linux faults.

`copy_from_kernel_nofault` next fails `unbound.register.8`; `_prb_read_valid`
needs its real callees for a load verdict. Remote offset regressions, allocated
storage and indivisible GS stores/RMW remain open. The 3,705 first failures
and overlapping 9,315/9,312 core hubs indicate reach, not predicted gains.
WK alone runs the next image, rebuilt from the pushed kernel with these
new descriptors. Tested image/BTF: `.build/u-percpu-symbols/kernel/`.

Raw retains failed linkage/header/deleted-tool attempts and first candidates.
Tool replacement hashes prevent an unchanged-cohort delta claim. Review fixed
later CPU re-selection before execution. Complete base64 lines recover both
rejected-writer logs after an empty JIT glob contaminated transport; original
bytes remain. [Lessons](../../archive/lessons/percpu-delta.md). Raw stays retained
until this analysis and extracts are pushed.
