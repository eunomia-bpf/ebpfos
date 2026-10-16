# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **232/827**;187 logic/42 instrumentation/3 forwarders | 58 originals observed (272-entry cohort) | Current unmeasured; task_woken_rt:80→150/140ns (224 cohort) |
| VFS core fs/*.c | **5/1,684** | 4 observed (272-entry cohort) | Unmeasured per function |
| Whole image (same scoped switch) | **274/20,965**;232 scheduler/42 other modules | 88 observed (272-entry cohort) | Current unmeasured; older separate memory entry30→40/30ns |
| BusyBox paths | **69/1,012** | 56 members observed (272-entry cohort) | Unmeasured per function |

Latest switch:273 linked/231 scheduler;init_dl_rq is the sole new logic arrival,0 wrappers;5,766 entry checks pass. Current273 hits/costs unmeasured. EV272 observes88 total/58 scheduler/56 canonical BusyBox/4 VFS;all85 EV267 observations recur. Ordinary BusyBox0.970–1.018×/accounting1.490–1.866×native are workload ratios, not per-call costs. [RT273 readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/rt273-readback.md), [EV272 raw replay](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev13-readback.md). [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
Latest RT protocol:the same273 entries (231 scheduler/42 other;69 canonical BusyBox members) publish/update/restore under one journal per compiled arm, replacing the historical234-entry split. Three fresh scoped native/normal/forced-failure KVM boots pass2,730 entry checks and all complete BusyBox bodies equal native, zero load/cold/controller errors. All330 loaded body extents retain14,651 instructions/52,183B and equal decoded code after transfer/export address normalization. No new source name/execution hit, body optimization or timing study; current per-function differentials/costs remain unmeasured. [Single-journal evidence/CSVs](../rt-live/single-journal-analysis.md).
Latest RT intake:274 linked together (+1),232 scheduler/42 other modules;69 canonical BusyBox members unchanged. One newly ready affinity root links at the next switch point after273 exact resident rows; the initial273 retain one journal and the arrival has one journal. Three fresh scoped KVM boots restore274/pass4,378 entry checks; all complete BusyBox bodies equal native, zero load/cold/controller errors. Dump180 instructions/3 aligned native caller edges, including the24-instruction native helper that BPF inlines. No instruction removal/new timing study; current hits/state differentials/costs stay unmeasured and prior EV observations retain their cohorts. [RT evidence/CSVs](../rt-live/ready274-analysis.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched (827 originals)**: **778 compiled /283 own-body admitted /80 closure-complete of827**; compiler019a98d3d, image4523b5a21be1. Delta+0/+1/+0:logic1 gain/0 losses, trace-forwarders/instrumentation/init wrappers0/0. First stops1 new/0 established advances/0 regressions;29 direction unknown,797 unchanged.530 unchanged input pairs reused;246 changed ELFs checked;58.40min to result, excluding publication. [Counts/classes/cache](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T100321Z/joined-readback.md). Active110548 compiler ef6e9cbc0/image72623b5c3df3 keeps its pins; refreshed idle observer selects [SC's7371-ID catalog image](../../docs/history/wk-runs/wk-native-catalog-replay-20261016T1120Z.md) next. Compiler-only checkpoint: **807/827** (29 gains/0 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/analysis.md). Compile gains:10 logic/19 instrumentation/0 trace-forwarders; admission pending. [Named split](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/compile-readback.md). Uncompiled __schedule/wake_q_add/sched_balance_rq each block the same709 compiled closures (overlap). [Ranked frontier](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/closure-frontier.md).

PX2 paired scheduler prototype: separate seven-rule recipe273→285 own:12 logic/0 wrapper gains,0 losses; complete affected programs0→5. Its no-inserted-check reference150 and ordinary WK283 remain distinct; no link/closure credit. [PX2 counts/cost scope](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/composed-readback.md).

Scoped open boundary BusyBox: completed084744; **898 compiled /156 own-body /18 closure of1,012 (1.78%)**; compiler66e325660,image4523b5a21be1;80% gap792. Delta **+21/−13/−2**:4 admission gains/17 losses,0 closure gains/2 losses. First stops **4 newly admitted /19 advanced (storage17,argument ABI1,component source type1)/18 regressed**;31 changed cause/22 changed position with direction unknown,918 unchanged. Original145 subset1 new/1 advanced/2 regressed. Scheduler logic0 gains/6 losses; all wrapper categories0/0. [Every function/class/position](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/joined-readback.md). All17 lost-admission ELFs changed;12 field-authority,3 fixed-memory write-authority,1 unwritable-store,1 untrusted-pointer.572 verdicts reused/322 fresh KVM; independent closure matches all1,012 flags. Uncompiled callees each block956 paths (overlap):assembly-role `__get_user_nocheck_8`, `__filename_parentat`, `choose_new_asid`, `flush_tlb_one_user`, `kernel_fpu_begin_mask`, `mm_get_unmapped_area_vmflags`. [Ranked callees](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/uncompiled-callees.csv). U focused same-object/image recovery:12 field-authority losses→12 loads (3 scheduler logic),0 losses; full census pending. [Inputs/limits](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/u-regression-readback.md).

Active BusyBox 113039: compiler1ef242ade/imagec4e3025fcf13: [launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T113039Z.md); counts pending.

VFS core **fs/*.c (1,684 originals)**: one-shot; **1,518 compiled /258 own /94 closure of1,684**; compilerc6d99311d,image4523b5a21be1.57 cached/1,233 fresh; causes dependency349/component ABI219/storage98. Uncompiled `___d_drop`446/`free_vfsmnt`378/`alloc_vfsmnt`181 roots (overlap). BusyBox subset260/24/2 of287. [Counts/classes/blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Adds0 linked entries; no repeat queued.

**Whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**; compiler2896cca7973c,image5b663475275d. Delta−427/+299/−1,228; own972 gains/673 losses. BusyBox closure23; scheduler gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/causes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor054519 remains active.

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

Cache bound: collector190.00GB/200GB; content-addressed stages/verdicts remain enabled. Removed pushed failed catalog build17,600,512 bytes and obsolete7370 image119,107,584 bytes; retained active inputs/shared headers. [Removal/evidence](../../docs/history/wk-runs/wk-native-catalog-replay-20261016T1120Z.md). Completed scoped units/load objects/builds retire after analysis/CSV push. Retired pushed abandoned compiler attempt and3 host-replay payloads; [paths/bytes](../../docs/history/wk-runs/wk-published-metadata-retirement-20261016T1201Z.md).

**Verifier limit caveat:** historical2,048 subprograms versus upstream256; unchanged budgets, no claim of upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
