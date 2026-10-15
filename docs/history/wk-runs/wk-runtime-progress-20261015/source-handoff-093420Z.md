# Current scheduler typed inputs for real-entry work

The [completed093420Z scheduler cut](../wk-sched-compiler-refresh-20261015T093420Z/completion.md) retains **135/135 own-admitted original typed inputs**, including **91 internal closures**;44 still have internal closure obligations. The17,763,785-byte `admitted-sources.zip` has zero missing inputs, and every final typed unit was independently hash-read. [Every input/current RT preparation](source-handoff.csv), [counts](source-handoff-counts.csv). These are available source artifacts, not135 entry-ready replacements.

Join to RT's latest matching-image round:85 adapters emitted;43 stop at native instruction binding, three at source-prototype layout and one at physical-pointer layout. Three names were outside RT's older selection (`account_idle_ticks`, `account_idle_time`, `account_user_time`). Only `arch_cpu_idle_exit` and `__accumulate_pelt_segments` currently execute at their original entries. No matched selected member is still labelled `compiled_ir_unavailable`; the earlier122-missing comparison is historical. [Current runtime counts and clock-limited costs](analysis.md), [previous084851 handoff](source-handoff-084851Z.md).

Extract the existing compressed inputs through RT's established interface:

```sh
python3 experiments/wk-whole-kernel/admitted_sources.py \
  results/wk-sched-compiler-refresh-20261015T093420Z/sched \
  --extract .build/wk-whole-kernel/runtime-inputs/scheduler-093420Z
```

Numeric bitcode files plus `artifact-manifest.json.gz` retain actual names, IDs and source hashes for RT's `--units`/`--unit-manifest`. Extraction materializes derived units only; canonical IR/BTF/images remain borrowed. Matching native entry, source ABI/storage/import checks and real internal callee obligations still apply. The scheduler cut uses compiler024730ba1 and imagec431e6a202d5; RT's current execution image is4da1eb99f715. Neither typed-source availability nor an old admission transfers verification or execution across these images. No native fallback, placeholder body, changed budget or manufactured callback traffic supplies credit.

Generated build units/load objects retire after the completed cut's analysis and CSV push; the source ZIP remains for consumers. This handoff reads existing results with zero compiler/KVM calls and adds no entry execution, source-equivalence proof or jointly replaced scheduler.

Retained-stage correction: these archived inputs are types.bc from before late checks, as recorded in the [producer/log audit](../wk-retained-ir-stage-20261015.md). Their hashes and the actual measured verdicts remain unchanged; they are not final codegen inputs.
