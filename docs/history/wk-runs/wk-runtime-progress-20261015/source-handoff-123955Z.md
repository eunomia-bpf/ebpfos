# Scheduler typed inputs for real-entry work

The [completed123955Z scheduler cut](../wk-sched-compiler-refresh-20261015T123955Z/completion.md) retains **198/198 own-admitted final typed inputs**, including **70 internal closures**;128 retain closure obligations. The25,554,677-byte source ZIP has zero missing inputs and every unit is SHA-read. [Input/RT join](source-handoff.csv), [counts](source-handoff-counts.csv), [previous190-input handoff](source-handoff-113914Z.md). Source availability is not entry-ready or execution credit.

Own-body admission gains nine implementation functions and loses `__pick_last_entity`; trace and boot-init wrapper gains/losses are zero. Eight gains previously stopped at loop checks and `__cond_resched_lock` at trusted/reference arguments. [Actual final root inputs](../wk-sched-compiler-refresh-20261015T123955Z/gains-final-inputs.csv), [names/causes](../wk-sched-compiler-refresh-20261015T123955Z/admission-frontier-changes.csv). All nine gains retain incomplete closure. The lost function now fails an unreleased reference at instruction93, and its failed final input/previous admitted hash are retained separately.

RT's older matching selection joins75 emitted adapters,43 native-instruction stops,3 source-prototype stops,0 physical-pointer stops and77 unselected names. Only1 of RT's two executing scheduler functions is admitted in this cut. `__accumulate_pelt_segments` still has a linked-storage preparation failure on this image. Actual RT execution remains2 scheduler/13 BusyBox on its separately measured image; no new original-entry replacement is claimed. [Execution/cost scopes](analysis.md), [full-object frontier](rt-publication-progress.md).

```sh
python3 experiments/wk-whole-kernel/admitted_sources.py \
  results/wk-sched-compiler-refresh-20261015T123955Z/sched \
  --extract .build/wk-whole-kernel/runtime-inputs/scheduler-123955Z
```

This uses compiler efb7374cf and unchanged typed-storage image2ce9c4a2248f,4 CPUs/4GiB and ordinary limits. All13 external input hashes match the preceding cut; multiple compiler changes remain a combined comparison. U's [final checked-IR delivery repair](../../../../experiments/u-imports/scheduler-final-ir-20261015/analysis.md),460741fd2, separately controls the earlier types.bc/late-check mismatch. This measurement does not isolate all nine gains to that commit or prove full Linux equivalence. Real native caller ABI, lifetime and whole-object verification remain RT obligations. Raw source/audit/root excerpts stay compressed under `results/wk-sched-compiler-refresh-20261015T123955Z/sched/completion-readback/`; generated units/load objects retire after pushed analysis/CSV evidence.
