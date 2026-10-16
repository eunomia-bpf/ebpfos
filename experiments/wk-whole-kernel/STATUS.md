# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| kernel/sched | **231/827**;186 logic/42 instrumentation/3 forwarders | 55 originals observed in267 cohort | Current unmeasured; older224:task_woken_rt80→150/140ns |
| VFS core fs/*.c | **5/1,684** | 4 observed in267 cohort | Unmeasured |
| Whole image | **273/20,965**;231 scheduler/42 other | 85 observed in267 cohort | Current unmeasured; separate memory entry30→40/30ns |
| BusyBox paths | **69/1,012** | 55 members observed in267 cohort | Unmeasured |

RT links all5 newly ready guarded scheduler functions together after267 resident entries:272 restored,5,726 entry checks, complete BusyBox blocks match native, zero load/controller errors. Current272 source hits/state/costs remain unmeasured. [RT analysis/CSVs](../rt-live/ready272-analysis.md), [WK source readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/rt272-readback.md). EV267 observations retain their original cohort; workload ratios0.946–1.018×native (accounting1.310–1.595×) and reversing RR rankings are not per-call costs. [Execution/cost contexts](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md). Link verified functions independently at each switch; direct caller binding, unverified entries stay native.
Latest RT switch:273 linked together (+1),231 scheduler/42 other modules;69 canonical BusyBox members. All ready arrivals (init_dl_rq only) link at the next switch point after272 retained selected rows. Three fresh scoped KVM boots restore273/pass5,766 entry checks; all complete BusyBox bodies equal separate native, zero load/cold/controller errors. This initialization-only source is installed, not observed executing under BusyBox; zero aligned direct oracle caller edges. Dump209 instructions and categorize all117 JIT instructions;24 helper global probe-check instructions remain. No instruction removal/new timing study; current hits/state differentials/costs stay unmeasured. EV267 observations keep their scope. [RT evidence/CSVs](../rt-live/ready273-analysis.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched (827 originals)**: **778 compiled /283 own-body admitted /80 closure-complete of827**; compiler019a98d3d, image4523b5a21be1. Delta+0/+1/+0:logic1 gain/0 losses, trace-forwarders/instrumentation/init wrappers0/0. First stops1 new/0 established advances/0 regressions;29 direction unknown,797 unchanged.530 unchanged input pairs reused;246 changed ELFs checked;58.40min to result, excluding publication. [Counts/classes/cache](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T100321Z/joined-readback.md). Active110548 compiler ef6e9cbc0/image72623b5c3df3 keeps its pins; refreshed idle observer selects [SC's7371-ID catalog image](../../docs/history/wk-runs/wk-native-catalog-replay-20261016T1120Z.md) next.

PX2 paired scheduler prototype: separate seven-rule recipe273→285 own:12 logic/0 wrapper gains,0 losses; complete affected programs0→5. Its no-inserted-check reference150 and ordinary WK283 remain distinct; no link/closure credit. [PX2 counts/cost scope](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/composed-readback.md).

Scoped open boundary BusyBox: completed084744; **898 compiled /156 own-body /18 closure of1,012 (1.78%)**; compiler66e325660,image4523b5a21be1;80% gap792. Delta **+21/−13/−2**:4 admission gains/17 losses,0 closure gains/2 losses. First stops **4 newly admitted /19 advanced (storage17,argument ABI1,component source type1)/18 regressed**;31 changed cause/22 changed position with direction unknown,918 unchanged. Original145 subset1 new/1 advanced/2 regressed. Scheduler logic0 gains/6 losses; all wrapper categories0/0. [Every function/class/position](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/joined-readback.md). All17 lost-admission ELFs changed;12 field-authority,3 fixed-memory write-authority,1 unwritable-store,1 untrusted-pointer.572 verdicts reused/322 fresh KVM; independent closure matches all1,012 flags. Uncompiled callees each block956 paths (overlap):assembly-role `__get_user_nocheck_8`, `__filename_parentat`, `choose_new_asid`, `flush_tlb_one_user`, `kernel_fpu_begin_mask`, `mm_get_unmapped_area_vmflags`. [Ranked callees](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/uncompiled-callees.csv).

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

Cache bound: collector190.00GB/200GB; content-addressed stages/verdicts remain enabled. Removed pushed failed catalog build17,600,512 bytes and obsolete7370 image119,107,584 bytes; retained active inputs/shared headers. [Removal/evidence](../../docs/history/wk-runs/wk-native-catalog-replay-20261016T1120Z.md). Completed scoped units/load objects/builds retire after analysis/CSV push.

**Verifier limit caveat:** historical2,048 subprograms versus upstream256; unchanged budgets, no claim of upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
