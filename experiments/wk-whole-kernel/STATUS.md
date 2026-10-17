# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **261/827** | 66 fixed /66 any | Unmeasured |
| VFS core fs/*.c | **13/1,684** | 12 fixed /12 any | Unmeasured |
| Whole image (same scoped switch) | **364/20,965** | 154 fixed /160 any | Unmeasured |
| BusyBox paths | **134/1,012** | 118 fixed /124 any | Unmeasured |

Latest aa83 switch:364 linked/261 scheduler; +6 scheduler logic/0 trace-forwarders since358. [Actual switch/CSVs](../rt-live/cpu-offers-analysis.md). Current364-cohort replay:32 fixed jobs,728 healthy loads,55 observer recursion misses;0/6 new names observed. [Current execution/CSVs](../eval/linked364/analysis.md). Per-call prices unmeasured. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **814 compiled / 310 own-body admitted / 82 closure-complete**; compiler `f976c2d8d`, image `aeda2428a840`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/analysis.md). Delta compiled/own-body/closure: +1/-13/+1. First stops: 21 newly admitted /6 advanced phase /35 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/1; scheduler logic and initialization 21/33. Scoped refresh043830 is running on compiler01061f9f6, aa83/8518 image and8290 selected compiler targets; its actual complete-source preparation passes. [Setup and actual preparation](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043830Z/preparation-readback.md), [repaired setup refusals](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043405Z/analysis.md).

**553 compiled but unlinked:**351 named rejects /92 unchecked /110 runtime obligations. Own-body **21 gains/34 losses**(32 per-CPU offset,2 scalar);21 logic gains/0 trace-forwarders,33 logic/1 initstub losses. Runtime now261 linked.

| Normalized cause | Named rejects | Owners |
|---|---:|---|
| `btf_prototype: native argument pointee must be scalar or a scalar-only struct` | 77 | P / V |
| `offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed` | 65 | U / V |
| `pointer_provenance: # invalid mem access 'scalar'` | 22 | U / V |
| `ownership: # must be referenced or trusted` | 18 | U / V |
| `memory_write_authority: write into map forbidden, value_size=# off=# size=#` | 17 | U / V |
| `other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #)` | 17 | U / V |
| Dependency not compiled | 0 named; 6 unchecked | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Every current stop/PC/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-022753-linked261/verifier-stops.md). Full [cause-first frontier](scheduler-frontier.md) retains dependency/assembly/opcode rows andtype breakdown. Uncompiled `wake_q_add` blocks525/553 overlapping roots. New closed __accumulate_pelt_segments hasno native symbol in either actualELF,0 link credit;[new offers/callee ranking](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-022753-linked261/analysis.md). WK's generic CPU-offset rule: paired98-root KVM **0→35 own admitted,0 lost;31/32 prior losses restored;0→27 whole-object passes;closure0**. Gains34 logic/1 initstub/0 trace-forwarders;27 already linked/8 new offers checked:3 host refusals,5 KVM object rejects;0 new links. Per-CPU stops97→1;next trust17(U/V),typed-value9(7 function tokens/1 scalar callback:P/SC;1 data pointer:U/V),nonwritable7(untrusted destinations:U/V). [17 operand contexts/owners](../../docs/history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/store-contexts/analysis.md). **WK entry attempt255→255;later RT packet rule362→364 total/259→261 scheduler (2 logic/0 wrappers)**. [Actual entry stops/10 receipts](../../docs/history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/entry-readback.md). [Every cause/PC/owner and paired counts](../../docs/history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/paired-readback.md).

Active BusyBox `20261017T030348Z`: compiler6790/aeda; compilation/admission/closure pending. [Setup](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z.md). Serial queue: aa83/8518 with committed compiler changes; [plan/CSV](../../docs/history/wk-runs/wk-busybox-030348-8518-queue.md). Last complete **929 compiled /188 own /18 closed of1,012 (1.78%)**, delta **+1/+1/0**,0 admission losses. First stops: **1 newly admitted;6 advanced(3 typed-write/2 entry-trust/1 stack);4 phase regressions**;9 cause/3 PC changes unordered. Four caller-contract refusals mask older body stops. 16 reuses/911 fresh graphs; all927 receipts audited. Console/semaphore/storage blockers each reach964 overlapping paths;80% needs792 more closed. The new VMA own admission refuses native-entry argument0 on its then-current352 image(P/U/V),0 new links. [Flags/stops/blockers/closure](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/joined-readback.md). Root compilation: **931/1012**; 2 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-compile/analysis.md).

VFS one-shot: **1,518 compiled /258 own /94 closed of1,684**; dependency349/ABI219/storage98. Uncompiled `___d_drop` blocks446,`free_vfsmnt`378,`alloc_vfsmnt`181 overlapping roots. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Whole-image last complete: **17,720 compiled /3,996 own /2,017 closed of20,965**, delta−427/+299/−1,228. Causes: dependency9,344,indirect targets2,092,pointee615,extent486,inline-asm POP64r22,opcode0. [Every flag/class/callee rank](../../docs/history/wk-runs/wk-20261015T143402Z.md). Full022937 remains active: **2,812 compiled/3,536 completed original rows**,17,429 originals pending;native/auxiliary rows separate,admission/closure pending. [Frozen original-function cutoff/classes](../../docs/history/wk-runs/wk-full022937-compile-20261017T051825Z/analysis.md). [Packet ABI normalization:2 names/1 cause](../../docs/history/wk-runs/wk-full022937-compile-20261017T051825Z/native-packet-causes/analysis.md). Real compiled global callees are mandatory; missing bodies receive dependency-not-compiled. Last completed collector sweep **190.00/200GB, bounded** (04:59 UTC); watcher remains active. Two full raw directories;2912 pushed scoped raw files and14 store-context scratch files additionally retired. [Cleanup](../../docs/history/wk-runs/wk-published-raw-retirement-20261017T050643Z/analysis.md). No canonical copies. [Retirement](../../docs/history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/retirement.md). [Durable inputs/retirement](../../docs/history/wk-runs/wk-durable-inputs-20261017/analysis.md). Configuration/limits unchanged; historical2048-subprogram cap versus upstream256 remains [disclosed](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md); [stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md).

EV/WK current364 cost study:8 separate native/compiled ordinary/observed boots in2 reversed-order repetitions are running;all costs pending. [Setup/selected16](../../docs/history/wk-runs/wk-linked364-costs-20261017T051226Z/analysis.md). Prior8 crypto boots,1,695,744 pairs,30 active faulty-load refusals,52/60 switches overlap timed loops. Conditional unlocked costs fall46–55%/30%/6.7% at64B/1KiB/16KiB; locked zero-hit/copy controls remain. No kernel per-call/general-speed claim. [Five research questions/CSVs](../eval/crypto-continuation/analysis.md).
