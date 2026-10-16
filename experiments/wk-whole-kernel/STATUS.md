# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **237/827**;192 logic/42 instrumentation/3 forwarders | **60/827** observed (281 cohort) | Unmeasured for scheduler entries |
| VFS core fs/*.c | **6/1,684** | **5/1,684** observed | get_next_ino:55→130/60ns median;other5 unmeasured |
| Whole image (same scoped switch) | **281/20,965**;237 scheduler/44 other functions | **92/20,965** observed | 2 fs entries:+5..75ns median;other279 unmeasured |
| BusyBox paths | **72/1,012** | **59/1,012** members observed | ino55→130/60ns;permissions100→130/130ns median |

RT281 is the coherent switch. Separate [UART](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev24-readback.md) selection observes3/4 bodies (+150..5470ns median);[procfs](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev26-readback.md) checks16 cases/743,706 returns. Neither adds links or a combined observation count. Costs remain workload/copy specific. Separate [filesystem lifetime run](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev28-readback.md) observes4/4 existing bodies,including count_mounts;0 new links/per-call prices. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six historical native hub probes: compiled/own/closure delta0/0/0. [Evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **809 compiled /307 own-body admitted /81 closure-complete**,delta0/0/0;all827 first stops unchanged,logic/forwarder/instrumentation/init gains/losses0/0.806 verdicts reused,0 fresh loads;50.24min cached cycle. Compiler2a977186c,image56dee84a9d81. [Result/CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/joined-readback.md). [Active211428](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T211428Z/setup.md),compiler7cde4f854;next serial guest aeda2428a840 passed4CPU/4GiB registration/guards. [Verified handoff](../../docs/history/wk-runs/wk-final-storage-catalog-20261016T213741Z/handoff.md). Compiler-only checkpoint: **809/827** (0 gains/0 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T211428Z/sched-compile/analysis.md).

Linking: **237 scheduler linked /572 compiled-but-unlinked**:333 named verifier rejects/121 unchecked/118 admitted with runtime obligations. Largest classes/leads:pointee80(P),reference extent66(V),entry contract42(SC),dependency37(SCH/callee owners),trust26(U). [All78 classes/counts/owners](scheduler-frontier.md). [SCH C-import follow-up](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/c-input-readback.md):5 roots pass but real callee fails(U/V),1 root store(U/P),1 entry context(RT/P);0 links. SC replay:38/42 entry-contract names also lack trace sites(RT);context fix alone adds0 links. P pointee rule:4 logic advance to format-map write refusal(U/V/P),0 admissions/links. Asm0/opcode0. [RT pending-offer repair](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/pending-arrival-readback.md) acknowledges284/284,links281 unchanged. RT offers every eligible arrival;report linked before→after and logic/wrapper gains after each rule.

Active BusyBox `20261016T205113Z`:compiler5b41ac32a,image56dee84a9d81;counts pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z.md). Queued after205113:verified guest aeda2428a840;active pin unchanged.
Scoped open boundary BusyBox: **928 compiled /187 own /18 closure of1,012 (1.78%)**,delta0/−3/0. First stops:1 newly admitted/0 advanced/4 regressed;55 unordered classes/5 PCs. Scheduler logic0 gained/1 lost;wrappers0/0.704 verdicts reused/223 changed inputs rechecked.80% needs792 more closed functions;console/semaphore callees each block963 overlapping paths. [Every loss/cause/PC](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/admission-losses.md). Sole gain i8042_command refused runtime trust atPC17(U/V/P),0 links. [Offer](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/runtime-arrival-readback.md).

PX2 paired scheduler:**290 known own/827**,151 proof;latest word rule0 gains/losses. P's4 object-formal exports and32 native forwarding-frame removals await coherent guest integration;80 fewer static native instructions,0 measured cost delta. [Separate cohorts/stops](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/latest-handoffs.md).

VFS core **fs/*.c (1,684 originals)**: **1,518 compiled /258 own /94 closure**;one-shot c6d99311d/image4523b5a21be1,57 reused/1,233 fresh. Causes:dependency349/ABI219/storage98. Uncompiled ___d_drop446/free_vfsmnt378/alloc_vfsmnt181 roots(overlap). [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

**Whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**,delta−427/+299/−1,228;own972 gains/673 losses. Scheduler logic54/20,forwarders40/0,instrumentation1/0. Compiler2896cca7973c/image5b663475275d;changed guest. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md). Sole full successor054519:17,739 originals+427 auxiliaries compiled;verification/closure pending,no comparable compiler baseline. [Checkpoint](../../docs/history/wk-runs/wk-20261016T054519Z.md).

| Normalized cause | Functions |
|---|---:|
| dependency not compiled | 9344 |
| unresolved indirect call target set | 2092 |
| native argument pointee must be scalar/scalar-only struct | 615 |
| reference type size cannot be determined | 486 |
| unmaterialized native function address | 485 |
| invalid memory access:scalar | 318 |
| must be referenced or trusted | 282 |
| map write forbidden | 252 |
| native source ABI differs from matching-image FUNC_PROTO | 237 |
| inline assembly: POP64r requires lowering | 22 |
| unimplemented opcode | 0 |

Uncompiled __traceiter_mmap_lock_released,missing bound tracepoint,asm_exc_invalid_op each block15,492 roots(overlap). [Ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md). Loads require real compiled global callees;missing bodies mean dependency-not-compiled.

Cache bound:190.00GB/200GB latest collector;P9 reuse/collector active. [Actual receipt](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/cache-collector-current.md). Two full raw runs retained;generated units/load objects retire after analysis/CSV push. [Retirement](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T134827Z/payload-retirement.md),[remaining preparation cost](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/preparation-cache-readback.md).

**Verifier limit caveat:** historical2,048 subprograms versus upstream256;budgets unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md),[limit readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
