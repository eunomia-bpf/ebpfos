# Current scheduler typed inputs for real-entry work

The [completed103846Z scheduler cut](../wk-sched-compiler-refresh-20261015T103846Z/completion.md) retains **175/175 own-admitted original typed inputs**, including **92 internal closures**;83 still have closure obligations. The22,266,815-byte source ZIP has zero missing inputs, and every final typed unit was independently hash-read. [Every input/current RT preparation](source-handoff.csv), [counts](source-handoff-counts.csv), [prior135-input handoff](source-handoff-093420Z.md). Source availability supplies no entry-ready or execution credit.

The40 admission gains comprise38 real raw-trace forwarding wrappers and two state-update functions (`init_rt_rq`, `min_vruntime_cb_rotate`). The wrappers retain their original `bpf_trace_runN` checked native calls; they are not empty-body stand-ins. Only `init_rt_rq` newly closes. [All38 retained root bodies/native callees](../wk-sched-compiler-refresh-20261015T103846Z/trace-forwarding-gains.csv). These gains are not40 newly executing scheduling-policy functions.

RT’s current matching-image source join has85 emitted adapters,45 native-instruction binding stops, three source-prototype layout stops, one physical-pointer layout stop and41 names outside the older selection. Only `arch_cpu_idle_exit` and `__accumulate_pelt_segments` currently execute at real scheduler entries. The matching execution count remains2, and the earlier missing-input comparison stays historical. [Actual execution/cost scopes](analysis.md).

Extract derived source inputs with the existing interface:

```sh
python3 experiments/wk-whole-kernel/admitted_sources.py \
  results/wk-sched-compiler-refresh-20261015T103846Z/sched \
  --extract .build/wk-whole-kernel/runtime-inputs/scheduler-103846Z
```

Numeric units and `artifact-manifest.json.gz` retain real source names, IDs and hashes for RT’s `--units`/`--unit-manifest`. Canonical IR/BTF/images are not copied. This cut uses compiler71713b575/imagec431e6a202d5; RT’s execution image remains4da1eb99f715. Source availability and admission do not transfer verification, ABI/storage/import contracts or execution across images. Internal closure obligations remain real compiled bodies, with no placeholder or native-body admission credit. The next U typed-storage image is a pending separate measurement.

Generated build units/load objects retire after pushed result/audit CSVs; the source ZIP remains. Raw `results/wk-sched-compiler-refresh-20261015T103846Z/sched/completion-readback/` retains the executed host enrichment and38 exact root IR extracts. This readback adds no compiler or KVM run, source-equivalence proof, extra real-entry execution or jointly replaced module.

Retained-stage correction: these archived inputs are types.bc from before late checks, as recorded in the [producer/log audit](../wk-retained-ir-stage-20261015.md). Their hashes and the actual measured verdicts remain unchanged; they are not final codegen inputs.
