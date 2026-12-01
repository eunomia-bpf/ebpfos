# Typed stores — shared read-side facts

Renewed option-(b) control: **39 KVM verdicts (9 admit, 30 reject), one untested
prerequisite**. The earlier wrong-NULL admission is retained in
[the failed control](typed-pointer-stores-20261010.md). No product rule,
kernel-submodule commit or new WK admission is claimed.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Store nullability uses stock read-side field/type predicates | **0 WK.** NULL stores to `group_leader`, `real_parent`, `cpus_ptr`, and immediate NULL to `group_leader` reject. Nullable list-field NULL admits, never executed. Required wrong-value/expired-reference negatives all reject. | **64/64 original `device_is_bound` outputs match**, separate four-vCPU native/candidate guests. No writer executed: real LRU / loaded-pointer insertion still reject unmodeled publication lifetime. |

Raw archive: `results/u-typed-store-read-facts-20261010.tar.gz`; [verdict CSV](typed-store-read-facts-20261010.csv)
and [64-pair differential CSV](typed-store-read-facts-differential-20261010.csv).
Kernel `286c34d8b` plus diagnostic, image **#1**, SHA `56ad7ed824409748…`;
canonical configuration plus existing L1, LLVM **18.1.3**, pahole **1.31**,
unchanged limits. The source diff records concurrent P KOperation edits as
well as this diagnostic; it does not attribute their effects to U.
Canonical IR/BTF/image are referenced in place. One selected-function control,
no whole-image run. [Test patch](../../tests/typed-pointer-stores/l1-read-facts-control.patch)
is retained outside product code; the checkout is restored, preserving P's
edits. Real source globals independently validate, including the rejected LRU
writer. `cgroups` is absent with canonical `CONFIG_CGROUPS=n`: **not tested**,
not a rejection. The extractor now distinguishes missing prerequisites.

Per-CPU `rcu_data.cpu` reads admit (4 processed); writes reject
`destination lifetime is unmodelled` (3). `current_task` slot load/dereference
still rejects `R1 invalid mem access 'scalar'` (4); the admitted current-task
helper into `task_prio` is not GS lowering. Scalar CPU slots read but remain
read-only. Persistent ownership transfer remains unmodeled; successful
negative controls alone cannot accept the memory model or enable rollout.

[Retirement CSV](typed-store-read-facts-retirement-20261010.csv): all 60 raw
files byte-verified in the 6,640,040-byte archive; raw directory removed only
after analysis and both key extracts were pushed in `27bc0e186`. Both completed
U diagnostic build directories are removed. No canonical inputs were copied
or another workstream's files retired.
