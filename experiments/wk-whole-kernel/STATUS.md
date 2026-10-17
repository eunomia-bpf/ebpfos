# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,145/20,965** | 16 observed (any wave) | Unmeasured |
| Target kernel/sched | **268/827** | 4 observed (any wave) | Unmeasured |
| VFS core fs/*.c | **97/1,684** | 0 observed (any wave) | Unmeasured |
| BusyBox paths | **142/1,012** | 15 observed (any wave) | Unmeasured |

[RT2145 three-arm switch](../rt-live/image-intake-analysis.md):both guests restore all entries,0 errors;2 normal final-cohort blocks match native. Observed entries are lower bounds;9,060 recursion misses. Instrumented body/callee Δ0..+1,360ns does not isolate binding cost. [Scope readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **1 bounded no-hook loop /2 processes /1 selected**;measured keep and resource-budget rollback. [Five questions and KVM data](../eval/agent-evolution/analysis.md). Typed TGID routing adds hot-path work;general routing and per-call selector price remain open. [Coverage twice daily](../eval/agent-evolution/cadence.md).

Open-boundary whole image: **624 own admitted /1,120 compiled /1,920 completed of20,965**;19,045 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

Open-boundary first stops: [Cause-only frontier, body/load PCs and missing native targets](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md); actual scope refusals preserved, measured flags unchanged.

Target **kernel/sched**: all827 measured independently; **646 compiled /323 own /323 complete objects admitted**. Own admissions:235 logic/42 trace-forwarders/44 tracing/2 initstubs;new links:+5 logic/0 wrappers. [Complete scope/CSVs](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md). Last closed cut **814/346/82**; boundary/compiler changed, so Δ−168/−23 is unisolated.

**390 currently compiled but unlinked:229 named refusals /75 not checked /86 admitted without a current link receipt.** Twelve of268 resident scheduler names use previously verified artifacts that do not compile in this stricter context. [Route all86](open-image/wk-open-image-20261017T055349Z/scheduler/runtime-routing/analysis.md):40 argument-contract(38 wrappers/2 logic),9 no entry site,6 non-live text,2 attachment refusals;22 emitted/unmeasured without link evidence.

| Normalized cause (current compiled gap) | Functions | Owner |
|---|---:|---|
| Admitted; current link receipt absent | 86 | RT |
| Native argument pointee restriction | 81 | V |
| Reference type size unknown | 54 | V |
| Must be referenced or trusted | 39 | U/V |
| Variable BTF-pointer offset | 16 | V |
| Destination not writable | 11 | V |
| Negative BTF-pointer offset | 10 | V |
| Dependency not compiled | 0 | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Every cause/PC/owner](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md). [Pointee producers](open-image/wk-open-image-20261017T055349Z/scheduler/native-arguments/analysis.md):73 zero-extent/4 stack/3 scalar/1 bounded. Uncompiled:113 missing native bindings/59 source ABI/7 storage/2 typed atomic-assembly. [Native targets by measured callers](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv); closure still needs real compiled callees, no placeholders.

Scoped open boundary BusyBox: **931 compiled /185 own /19 closed of1,012 (1.88%)**;Δ+2/−3/+1. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers: do_no_restart_syscall975; console/semaphore965. Goal810 closed,791 short. [All flags/stops](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md).

BusyBox refresh superseded before KVM under the fixed focus;[467 emitted objects retained,0 verdict credit](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T062801Z-redirect/analysis.md). VFS one-shot **1,518 compiled /258 own /94 closed of1,684**; [classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Last complete closed whole image **17,720/3,996/2,017**; [historical table](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Cache bound: **190/200GB**, existing collector active. Removed44 pushed scratch/raw paths,828,021 file entries;**one active census build** remains. [Retirement CSV](../../docs/history/wk-runs/wk-disk-retirement-20261017T0635Z/analysis.md). No canonical copies. **Verifier limit caveat:** inherited2048 subprograms versus upstream256;unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). EV/WK: [measured coverage/costs](../eval/linked364-costs/analysis.md) and [crypto usefulness](../eval/crypto-continuation/analysis.md) remain separate cohort/window evidence.
