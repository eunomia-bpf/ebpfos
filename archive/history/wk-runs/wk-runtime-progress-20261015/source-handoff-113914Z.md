# Scheduler typed inputs for real-entry work

The [completed113914Z scheduler cut](../wk-sched-compiler-refresh-20261015T113914Z/completion.md) retains **190/190 own-admitted original typed inputs**, including **70 internal closures**;120 retain closure obligations. The24,564,349-byte source ZIP has zero missing inputs; all final typed units were independently SHA-read. [Every input/current RT preparation](source-handoff.csv), [counts](source-handoff-counts.csv), [previous175-input handoff](source-handoff-103846Z.md). Source availability supplies no new entry or execution credit.

This compiler/image pair gains27 non-trace bodies and loses12 own admissions: net+15. Trace-forwarding wrappers gain/loss0/0. Non-trace gains include one boot initstub and26 scheduler logic/initialization functions; this is not27 new runtime policy replacements. Closures gain0/lose22. [Names and exact losses](../wk-sched-compiler-refresh-20261015T113914Z/named-changes.csv), [gain/loss split](../wk-sched-compiler-refresh-20261015T113914Z/admission-gains-by-kind.csv). The preceding pair's38 trace-wrapper/two logic gains remain historical.

RT's older matching-image selection joins75 emitted adapters,44 native-instruction stops,3 source-prototype stops,0 physical-pointer stops and68 names outside that selection. Only1 of RT's two executing scheduler functions remains own-admitted in this new cut: `arch_cpu_idle_exit`. `__accumulate_pelt_segments` now stops during linked real-storage preparation; its failed final typed input is retained. This admission loss on image2ce9c4a2248f does not revoke the separately measured RT execution on image4da1eb99f715. Actual replacement count stays2 scheduler/13 BusyBox until a new RT measurement. [Actual execution/cost scopes](analysis.md).

Extract through the existing interface:

```sh
python3 tools/eval/whole_image/admitted_sources.py \
  results/wk-sched-compiler-refresh-20261015T113914Z/sched \
  --extract .build/wk-whole-kernel/runtime-inputs/scheduler-113914Z
```

The units and artifact manifest preserve source names, IDs and hashes for RT's existing loader. Canonical IR/BTF/images remain borrowed. Compiler3737fb8a1 and typed-storage image2ce9c4a2248f both differ from the previous cut; the unchanged limits/configuration do not isolate a causal rule. Real caller ABI, imported native contracts and actual Linux storage obligations still require checking at RT's entry. [All32 regressed first stops and repair workstreams](../wk-sched-compiler-refresh-20261015T113914Z/regression-repair-owners.csv) retain cause/instruction comparisons without invented commit causality.

Raw `results/wk-sched-compiler-refresh-20261015T113914Z/sched/` retains compressed KVM triplets, final-source ZIPs and host audit/enrichment receipts. Generated units/load objects retire after the result analysis/CSV push. This host readback adds no compiler or KVM run.

Retained-stage correction: these archived inputs are types.bc from before late checks, as recorded in the [producer/log audit](../wk-retained-ir-stage-20261015.md). Their hashes and the actual measured verdicts remain unchanged; they are not final codegen inputs.
