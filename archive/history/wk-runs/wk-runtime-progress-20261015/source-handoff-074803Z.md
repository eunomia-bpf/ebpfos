# Current scheduler typed inputs for real-entry work

The [completed074803Z scheduler cut](../wk-sched-compiler-refresh-20261015T074803Z/analysis.md) retains **135/135 own-admitted original typed inputs**, including **126 functions** whose older RT selection reported `compiled_ir_unavailable`. **91** have complete internal closure under that strict cut. The44 own-admitted entries without internal closure still need their real internal eBPF dependencies and closed-call obligations; their retained source inputs are not ready-to-activate programs. This supplies current source artifacts for the actual observed missing-input barrier, not126 admissions in the replacement framework. [Every current input and prior RT preparation](source-handoff-074803Z.csv); [counts](source-handoff-074803Z-counts.csv).

Of these135 names,134 were in RT’s older selected cohort; the additional name is `account_user_time`. Seven previously reached object emission, one had an absent/ambiguous native entry and126 lacked compiled IR. Only three current own-admitted names overlap RT’s actually executed scheduler entries: `arch_cpu_idle_exit`, `__accumulate_pelt_segments` and `vruntime_eligible`. The latter still lacks internal closure in this cut. The fourth actual RT scheduler execution, `swake_up_one`, is blocked before its own body check by real internal callee linkage in the newer strict cut. Preserve its earlier actual execution credit on the RT image; do not infer current strict-cut admission from that older execution or combine the cohorts.

Use the existing compressed runtime source archive:

```sh
python3 tools/eval/whole_image/admitted_sources.py \
  results/wk-sched-compiler-refresh-20261015T074803Z/sched \
  --extract .build/wk-whole-kernel/runtime-inputs/scheduler-074803Z
```

The resulting numeric `.bc` files and `artifact-manifest.json.gz` match RT’s existing `--units`/`--unit-manifest` interface. Names, original numeric IDs and source hashes are retained in the [source manifest](../wk-sched-compiler-refresh-20261015T074803Z/sched-admitted-sources-01.csv). The17,791,101-byte archive has zero missing inputs and all135 archived source contents were independently read back in the [completion audit](../wk-sched-compiler-refresh-20261015T074803Z/completion.md). Generated compiler units and load objects were retired after that evidence push; the compressed runtime inputs remain. Extraction materializes derived source units only; canonical IR, BTF and images are borrowed.

These are current compiler `ba37b2996` inputs measured on registered image `88c947901ce9`, with real outside native bindings and inside compiled bodies. RT’s earlier actual executions use image `ce79bfa9328c`. The new inputs need normal common-framework native entry/ABI/storage/import checks on a matching registered image; source availability does not establish those checks. No original body, caller trust, placeholder or budget is substituted. This handoff does not prove original-caller workload coverage, pointer/source equivalence across compiler versions or joint replacement of the scheduler.

This is a read-only join of already published tables and the retained archive `results/wk-sched-compiler-refresh-20261015T074803Z/sched/admitted-sources.zip`, plus RT’s published `archive/experiments/rt-live/inline-data/functions.csv`. No new compiler/KVM run or raw directory; **zero new real-entry execution or cost credit**. All17 RT executing names independently join the canonical1,012 BusyBox trace, and four join the827 scheduler members. The running scheduler and BusyBox refreshes keep their frozen inputs and publish their own eventual deltas.

Retained-stage correction: these archived inputs are types.bc from before late checks, as recorded in the [producer/log audit](../wk-retained-ir-stage-20261015.md). Their hashes and the actual measured verdicts remain unchanged; they are not final codegen inputs.
