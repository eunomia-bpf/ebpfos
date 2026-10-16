# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **234/827**;189 logic/42 instrumentation/3 forwarders | 58 originals observed (272-entry cohort) | Current unmeasured; task_woken_rt:80→150/140ns (224 cohort) |
| VFS core fs/*.c | **5/1,684** | 4 observed (272-entry cohort) | Unmeasured per function |
| Whole image (same scoped switch) | **276/20,965**;234 scheduler/42 other modules | 88 observed (272-entry cohort) | Current unmeasured; older separate memory entry30→40/30ns |
| BusyBox paths | **69/1,012** | 56 members observed (272-entry cohort) | Unmeasured per function |

Latest switch:274 linked/232 scheduler;set_cpus_allowed_common is the sole new logic arrival,0 wrappers;4,378 entry checks pass. Current274 hits/costs unmeasured. EV272 observes88 total/58 scheduler/56 canonical BusyBox/4 VFS. Ordinary BusyBox0.970–1.018×/accounting1.490–1.866×native are workload ratios, not per-call costs. [RT274 readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/rt274-readback.md), [EV272 raw replay](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev13-readback.md). [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
Latest RT intake:276 linked together (+2),234 scheduler/42 other modules;69 canonical BusyBox members unchanged. Both checked arrivals share the next journal after274 exact residents. Three fresh scoped KVM boots admit/link/update/restore276, pass4,404 entry checks and match every complete BusyBox body to separate native; zero load/cold/controller errors. Code readback989 instructions/0 aligned direct native caller edges; no execution credit from inlined native roots. All19 host ABI controls pass after repairing the moved-header fixture; pointer-result emission/replace/global-verifier barriers remain. No new timing study or body instruction-removal credit; current hits/state differentials/costs stay unmeasured. [RT276 evidence/CSVs](../rt-live/ready276-analysis.md).
Latest RT cleanup:276 linked together/count unchanged (234 scheduler/42 other;69 canonical members), one journal per compiled arm. Generic stock LLVM cleanup after checked private-packet forwarding removes entity_eligible packet reservation/store:24→22 loaded instructions/88→77B; support189/707B stays byte-identical. Three fresh native/normal/forced KVM boots restore276/pass2,760 entry checks, every complete BusyBox body native-equal, zero load/cold/controller errors. All66 host controls/6,192 host pairs pass. All496 actual native/JIT instructions attributed; remaining checked reads, wide arithmetic and frames/spills retain their contracts. No new timing study, execution-hit or individual differential/cost claim. [RT cleanup evidence/CSVs](../rt-live/packet-cleanup-analysis.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched (827 originals)**: **807 compiled /291 own-body admitted /81 closure-complete**; compiler ef6e9cbc0,image72623b5c3df3. Delta **+29/+8/+1**,0 losses:all8 admission gains are logic; trace-forwarders/instrumentation/init wrappers0/0. First stops8 new/56 advanced (dependency27,outside binding18,storage10,source ABI1)/0 regressed;28 changed with direction unknown,735 unchanged. get_wchan adds1 closure. All805 objects checked in KVM;0 verdict reuse after changed image/BTF. Independent closure matches all827 flags. **66.91min to result**, before publication; well-under-hour target unmet. [Counts/identities/cache](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/joined-readback.md). Uncompiled __schedule/wake_q_add/sched_balance_rq each block the same709 compiled closures; [ranked callees/storage symbols](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/closure-frontier.md). Active121809 compiler33013317a/imagec4e302 includes U linked-write fix57a6a2fb8; counts pending. [Setup/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T121809Z/setup.md). Both current/prior images retain3,442 stale DATASEC offsets; U repair5623316ea advances3 storage stages in a host check,0 admission observed. [Coordinates/next-image scope](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/storage-coordinate-readback.md). Final-coordinate image9d510de9c0eb boots7371 IDs,0 errors;9557 named offsets exact,15 stripped aliases separately checked; [verified next-image scope](../../docs/history/wk-runs/wk-btf-storage-rebase-20261016T123922Z.md).

PX2 paired scheduler prototype: separate seven-rule recipe273→285 own:12 logic/0 wrapper gains,0 losses; complete affected programs0→5. Its no-inserted-check reference150 and ordinary WK283 remain distinct; no link/closure credit. [PX2 counts/cost scope](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/composed-readback.md).

Scoped open boundary BusyBox: completed084744; **898 compiled /156 own-body /18 closure of1,012 (1.78%)**; compiler66e325660,image4523b5a21be1;80% gap792. Delta **+21/−13/−2**:4 admission gains/17 losses,0 closure gains/2 losses. First stops **4 newly admitted /19 advanced (storage17,argument ABI1,component source type1)/18 regressed**;31 changed cause/22 changed position with direction unknown,918 unchanged. Original145 subset1 new/1 advanced/2 regressed. Scheduler logic0 gains/6 losses; all wrapper categories0/0. [Every function/class/position](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/joined-readback.md). All17 lost-admission ELFs changed;12 field-authority,3 fixed-memory write-authority,1 unwritable-store,1 untrusted-pointer.572 verdicts reused/322 fresh KVM; independent closure matches all1,012 flags. Uncompiled callees each block956 paths (overlap):assembly-role `__get_user_nocheck_8`, `__filename_parentat`, `choose_new_asid`, `flush_tlb_one_user`, `kernel_fpu_begin_mask`, `mm_get_unmapped_area_vmflags`. [Ranked callees](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/uncompiled-callees.csv). U focused same-object/image recovery:12 field-authority losses→12 loads (3 scheduler logic),0 losses; full census pending. [Inputs/limits](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-result/u-regression-readback.md).

Active BusyBox 113039: compiler1ef242ade/imagec4e3025fcf13: [launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T113039Z.md); counts pending. Borrowed helper retirement interrupted compilation; exact saved input restored and same pinned run restarted via cache. [Repair/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T113039Z-native-frame-repair.md).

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

Cache bound: collector189.97GB/200GB; content-addressed stages/verdicts enabled. Retired completed110548 generated objects/units/build/controllers after analysis/CSV push; active images, headers and real support remain. [All7 paths](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/payload-retirement.md). Exactly two full raw directories remain; [other retired payloads](../../docs/history/wk-runs/wk-published-metadata-retirement-20261016T1201Z.md).

**Verifier limit caveat:** historical2,048 subprograms versus upstream256; unchanged budgets, no claim of upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
