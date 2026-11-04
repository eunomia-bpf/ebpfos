# Native profile cost and a workload-shift counterexample

Raw:`results/wk-task-agent-profile-size-20261017T152707Z/`. Six real KVM boots use one controller,existing4ef3acb80f74 image read in place,4CPUs/2GiB,guest CLOCK_MONOTONIC and actual TSC before/after. The default shared controller still profiles4096 units;an explicit caller also requests64. Four aligned primary boots counterbalance profile size and copy order. A separate shifted-client control and compiled-entry probe remain diagnostic. This changes userspace measurement work,not kernel dispatch,component semantics or verifier budgets. [Preparation](preparation.md),[profile costs](profile-costs.csv).

| Boot | Profile units | Actual profile ms | Actual cold ms | Propose | Real graphs |
|---|---:|---:|---:|---:|---:|
| full-forward | 4096 | 345.145 | 345.467 | 0 | 0 |
| short-forward | 64 | 10.964 | 19.257 | 0 | 0 |
| short-reverse | 64 | 9.916 | 9.996 | 0 | 0 |
| full-reverse | 4096 | 215.743 | 215.863 | 0 | 0 |
| shift-control | 64 | 7.148 | 7.227 | 0 | 0 |
| observed | 64 | 35.389 | 1743.151 | 1 | 12 |

The profile helper still asks for a completed native observation with retries and more calls than units. Both sizes observe one mmap per aligned allocation and decline before any compilation event. Useful work remains65536 aligned units plus a64-unit probe per form/copy,with native-before/agent/native-after on the same held PID,three copy positions and reversed consumption. Five abstaining boots have no callback,no arrived object,no manager/view/admission and no selection requests. They receive zero compiled credit. [Actual profiles](profile.csv),[preflight decisions](preflight.csv),[matched jobs](native-work-matches.csv). Reducing profiling work is deliberate;the profile workloads differ,while the useful-job inputs/counts stay matched. Sequential boots do not isolate causal elapsed savings.

| Boot | Positive charged episodes | Signed sum vs faster native s |
|---|---:|---:|
| full-forward | 1/3 | -0.468 |
| short-forward | 1/3 | -0.324 |
| short-reverse | 0/3 | -0.237 |
| full-reverse | 1/3 | -0.302 |
| shift-control | 1/3 | -0.034 |

All actual profile/cold preparation is charged once to the first copy;useful windows,held native control probes,checks/reporting and actual episode wall stay charged;final retirement is charged once to the last copy,including measured native-only cleanup/reporting. [Complete signed episodes](episode-comparisons.csv),[exact cost partition](cost-components.csv). Installed tools/harness builds,startup and common backing/CLONE_VM setup remain excluded,as do native oracle windows. No host clock is added to a guest clock. Shorter observed profile time does not establish positive end-to-end benefit or future profit.

The [shift control](shift-control.csv) deliberately profiles64 already-aligned N allocations,then runs the raw-hint L client. It declines and remains native although all196800 selected useful units across its three agent episodes later perform one retry/two mmap calls each. That is an actual missed call-count opportunity,not a measured counterfactual speedup. This finite prefix cannot certify future input behavior. It is not evidence that4096 samples would prevent the same later shift. No workload is skipped or rewritten to conceal the miss.

The separate short L-profile probe observes64 native retries and still triggers fresh source composition,BPF emission,serial delivery and ordinary admission. Exact received bytes match the actual derived object. All12 real mmap/munmap graph instances admit and release;the selected PID witnesses960 compiled mmap and960 compiled munmap calls,with0 native-control hits. [Fresh compilation](live-compilation.csv),[real admissions](admissions.csv),[actual entry witnesses](observed-entry.csv),[release](releases.csv). Instrumented probe timings enter no primary table. This retains a positive compiler/verifier/activation path;no new source algorithm,distinct linked name or component demonstration is credited.

All2004 checks pass over2967744 completed units including profiles;all12 loaded graphs release. The held control shares the actual CLONE_VM address space but has a separate stack/descriptors/PID/group and a raw-syscall worker with0 direct calls/FS/GS operands. [Sharing](sharing.csv),[worker readback](raw-control-code.csv),[functional samples](samples.csv). Work is sequential,bounded effects do not prove concurrent compatibility,and native Linux owns permissions/locking/lifetime validation.

[Five questions](research-questions.csv) retain coverage and safety limits. [Matched ordinary-call costs](../task-component-cost/analysis.md),[switching progress](../task-switch-matrix/analysis.md) and [cold-inclusive kept-loss evidence](../task-agent-cold-horizon/analysis.md) stay separate;this is agent-profile expense,not ordinary-call or machine-wide pause cost. The inherited2048-subprogram cap versus upstream256 and million-instruction limit remain unchanged. No verifier,JIT,KOperation,code cache,budget change or canonical IR/BTF/image copy. Raw retains compressed commands/serial/tables,real verifier metadata and source/prepared/all-guest/derived-arrival archives. Replay`run.py --prepare`,six`--state STATE --arm ARM`,then`report.py --raw RAW --out OUT`.

[reader-controls host record](reader-controls.csv) adds no KVM execution.

[default-reader-readback host record](default-reader-readback.csv) adds no KVM execution.

[retirement host record](retirement.csv) adds no KVM execution.

[retirement-readback host record](retirement-readback.csv) adds no KVM execution.

After pushed analysis/extracts and a final35-table byte-identical replay,the older full raw retired during the [ordinary-import result cleanup](../../../../../experiments/wk-whole-kernel/ordinary-imports/retirement.csv). Its [post-retirement receipt](../../../../../experiments/wk-whole-kernel/ordinary-imports/retirement-readback.csv) reproduces all9 acceptance tables from committed extracts. Latest ready-application/import-repair full raws,six minimal replay inputs and the active census remain. Performance/shift outcomes are unchanged;this is0 new KVM calls,not a new measurement.
