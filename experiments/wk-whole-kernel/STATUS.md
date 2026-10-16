# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **237/827**;192 logic/42 instrumentation/3 forwarders | **60/827** observed (281 cohort) | Unmeasured for scheduler entries |
| VFS core fs/*.c | **6/1,684** | **5/1,684** observed | get_next_ino:55→130/60ns median;other5 unmeasured |
| Whole image (same scoped switch) | **281/20,965**;237 scheduler/44 other functions | **92/20,965** observed; separate UART3/4 | 2 fs entries:+5..75ns median;other279 unmeasured; separate UART3:+150..5470ns median |
| BusyBox paths | **72/1,012** | **59/1,012** members observed; separate UART3/4 | 2 entries only:get_next_ino55→130/60ns;has_pid_permissions100→130/130ns; separate UART3:+150..5470ns median |

Current RT281 cohort:281 linked/92 observed;237/60 scheduler,72/59 BusyBox,6/5 VFS-core. Two filesystem entries cost+5..75ns median versus native;other279 unmeasured. Ordinary whole-command ratios:BusyBox0.922–1.005x,RR0.577–1.055x,accounting1.660–1.814x,pipe1.005–1.116x. [Exact native/copy distributions and scope](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev23-readback.md). No causal compiler-cost attribution. Separate4-entry UART selection observes3 BusyBox-path bodies,+150..5470ns median versus native;[scope/copies/tails](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev24-readback.md). No combined-cohort count. Separateprocfs1-entry selection checks16 allow/deny cases,743706 actual returns;[finite scope](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev26-readback.md). No new link/per-call price. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **809 compiled /307 own-body admitted /81 closure-complete**;delta0/0/0. All827 first stops unchanged;logic/forwarder/instrumentation/init own gains/losses0/0.806 exact verdicts reused,0 fresh KVM checks;all827 closure flags reproduced.50.24min(all-cache cycle;no fresh-verification speedup).Compiler2a977186c,image56dee84a9d81. [Readback/CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/joined-readback.md). Next serialized compiler refresh coalesces committed fixes. Incremental compiler refresh `7cde4f854` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T211428Z/setup.md). Next serial guest`aeda2428a840` passed4CPU/4GiB registry8459;storage recovery admission pending. [Queued handoff](../../docs/history/wk-runs/wk-final-storage-catalog-20261016T213741Z/handoff.md).

Linking: **237 scheduler linked /572 compiled-but-unlinked**:333 named verifier rejects/121 unchecked/118 own-admitted with runtime obligations. Immediate classes/leads:pointee80(P),reference extent66(V),entry contract42(SC),trust26(U),real-callee closure37(SCH;callee owners). Full cause rank,all counts/owners and per-function evidence: [route-review table/CSV](scheduler-frontier.md). Report linked-in-place before→after after each generic rule;logic/wrappers separate. RT switches every eligible arrival. Asm0/opcode0;dependency37 explicit.

PX2 paired scheduler prototype:**290 known own-admitted/827**,151 proof;latest producer-word rule0 gains/losses,70 scoped loads/2 already-admitted complete controls. select_task_rq_fair advances to flexible-mask extent(U/V);0 scheduler-body timing. P advances2 native imports;4 new exports await coherent SC guest. [Stops/counts/owners](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/latest-handoffs.md).


VFS core **fs/*.c (1,684 originals)**: one-shot; **1,518 compiled /258 own /94 closure of1,684**; compilerc6d99311d,image4523b5a21be1.57 cached/1,233 fresh; causes dependency349/component ABI219/storage98. Uncompiled `___d_drop`446/`free_vfsmnt`378/`alloc_vfsmnt`181 roots (overlap). BusyBox subset260/24/2 of287. [Counts/classes/blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). One-shot census adds0 links; current RT cohort has6 VFS-core links; no census repeat queued.

**Whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**; compiler2896cca7973c,image5b663475275d. Delta−427/+299/−1,228; own972 gains/673 losses. BusyBox closure23; scheduler gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/causes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor054519:host compile17,739/20,965 originals+427 auxiliaries;KVM/closure pending,no comparable compiler baseline. [Checkpoint](../../docs/history/wk-runs/wk-20261016T054519Z.md).

| Normalized cause | Functions |
|---|---:|
| dependency not compiled | 9344 |
| unresolved indirect call target set before BPF code generation | 2092 |
| native argument pointee must be scalar/scalar-only struct | 615 |
| reference type size cannot be determined | 486 |
| unmaterialized native function address | 485 |
| invalid memory access:scalar | 318 |
| must be referenced or trusted | 282 |
| map write forbidden | 252 |
| native source ABI differs from matching-image FUNC_PROTO | 237 |
| inline assembly: POP64r requires lowering | 22 |
| unimplemented opcode | 0 |

Uncompiled `__traceiter_mmap_lock_released`, missing bound tracepoint and `asm_exc_invalid_op` each block15,492 roots (overlap). [Callee ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md). Real compiled global callee bodies required; otherwise dependency-not-compiled, never placeholders. Six historical native hub probes add0/+0/+0; [scoped evidence](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).

Cache bound: latest collector189.98GB/200GB; P9 compile/verdict reuse and collector active. Completed generated units/load objects retire after analysis/CSV push; compressed sources/verdicts remain. Two full raw runs retained; no canonical IR/BTF/image copies. [Retirement evidence](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T134827Z/payload-retirement.md). [Host prep/extraction still runs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/preparation-cache-readback.md).

**Verifier limit caveat:** historical2,048 subprograms versus upstream256; unchanged budgets, no claim of upstream-budget admission. [Frozen stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
Active BusyBox `20261016T205113Z`: compiler `5b41ac32a`, image `56dee84a9d81`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Queued after205113:verified final-storage`aeda2428a840`;active pin unchanged.
Scoped open boundary BusyBox: **928 compiled /187 own /18 closure of1,012(1.78%)**;delta0/−3/0:1 gain(i8042_command:RT trust refusal at17,U/V/P;0 new links),4 losses(V:pointer/type at18/21/117/35). First stops1 new/0 advanced/4 regressed;55 unordered classes/5 PCs. Scheduler logic0 gained/1 lost;all wrappers0/0.704 unchanged verdicts reused;223 changed ELF/protocols rechecked. All1,012 closure flags match;4/4 rejected typed inputs retained.80% gap792;console/semaphore callees963 overlapping paths. [Every loss/class/PC/input](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/admission-losses.md). [Immediate runtime offer](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/runtime-arrival-readback.md). Serial compiler successor queued.
