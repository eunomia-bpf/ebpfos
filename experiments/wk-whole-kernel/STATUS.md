# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | **262/827** | 4 sampled (any wave) | Unmeasured |
| VFS core fs/*.c | **86/1,684** | 0 sampled (any wave) | Unmeasured |
| Whole image | **1,757/20,965** | 15 sampled (any wave) | Unmeasured |
| BusyBox paths | **138/1,012** | 14 sampled (any wave) | Unmeasured |

[RT1757 three-arm switch](../rt-live/image-intake-analysis.md): both switched guests restore all entries,0 errors;2 normal final-cohort workload blocks match native. Samples are lower bounds;8,292 recursion misses. Instrumented body/callee Δ−10..+555ns does not isolate binding cost. [Scope readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **253 own admitted /495 compiled /640 completed of20,965**;20,325 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

Open-boundary first stops: [Cause-only frontier, body/load PCs and missing native targets](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md); actual scope refusals preserved, measured flags unchanged.

Target **kernel/sched**: **814 compiled /346 own /82 closed of827**,Δ0/+36/0. Gains:35 logic/1 initstub;0 trace-forwarders/0 tracing. [812 audited KVM receipts](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043830Z/analysis.md). Compiler/image changed; no single-rule attribution.

**552 compiled but unlinked:348 named refusals /88 not checked /116 admitted without a current link receipt.** Runtime entry/link outcomes for the116 remain unmeasured.

| Normalized cause (gap only) | Functions | Owner |
|---|---:|---|
| Admitted; current link receipt absent | 116 | RT |
| Native argument pointee restriction | 89 | P/V |
| Reference type size unknown | 57 | P/V |
| Must be referenced or trusted | 35 | U/V |
| Invalid scalar memory access | 25 | U/V |
| Variable BTF-pointer offset | 20 | U/V |
| Stored value lacks BTF pointer type | 17 | U/V |
| Dependency not compiled | 6 | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Every cause/PC/owner](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043830Z/linked-gap/analysis.md). Uncompiled callees by overlapping gap reach: wake_q_add527,do_idle2,housekeeping_setup2. Real compiled global callees are required in closed cuts; no placeholders.

Scoped open boundary BusyBox: **931 compiled /185 own /19 closed of1,012 (1.88%)**;Δ+2/−3/+1. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers: do_no_restart_syscall975; console/semaphore965. Goal810 closed,791 short. [All flags/stops](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md).

Active BusyBox `20261017T062801Z`: cached refresh pending on compiler a251/image aa83;configuration/limits unchanged. VFS one-shot **1,518 compiled /258 own /94 closed of1,684**; [classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Last complete closed whole image **17,720/3,996/2,017**; [historical table](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Cache bound: **190/200GB**, existing collector active. Removed44 pushed scratch/raw paths,828,021 file entries;**two active builds** remain. [Retirement CSV](../../docs/history/wk-runs/wk-disk-retirement-20261017T0635Z/analysis.md). No canonical copies. **Verifier limit caveat:** inherited2048 subprograms versus upstream256;unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). EV/WK: [measured coverage/costs](../eval/linked364-costs/analysis.md) and [crypto usefulness](../eval/crypto-continuation/analysis.md) remain separate cohort/window evidence.
