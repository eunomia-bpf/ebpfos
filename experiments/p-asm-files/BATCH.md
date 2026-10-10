# Assembly batch

WK alone runs the full image. Completed `wk-20261009T212020Z`:
**13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
Active `wk-20261010T001808Z`: **13,851 compiled**, admission pending.
Its 58 GS losses include eight previously admitted/five closed bodies.
Scoped replay restores retired CPU arrays, contrary to the design; U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC RDRAND/RDSEED64 register and flag results; one-byte SETCCm stores; distinct RDRAND KOperation | **1 scoped admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions). **4/4 newly compiled**, including `extract_entropy` (175 reached closures). Other three unmeasured: unresolved `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update`. Canonical compiles only the RDSEED wrapper; WK full-run gain pending | **1,024 separate native/eBPF KVM pairs**, zero flag/value-relationship failures; register/memory SETcc and all defined condition flags. Stock rejects a one-byte store past its map. Random words/availability are independent. No hardware failures observed, so failure-return path untested. Five host constraint tests/three descriptor tests pass |
| Classify missing memory KOperations with MC/constraints; rank first assembly failure | **0; semantics unchanged.** Four already-compiled core bodies on matching L1: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; pointer exchanges `wake_q_add`/`mark_oom_victim` need V storage/alignment. Read-only WK classification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family/48 report tests pass; four paired objects byte-identical. Stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (no own-body verdict). No instruction semantics change/execution |
| Unlocked BTS/BTR64: CF/inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray rejects nullable parameter read at instruction 10 (V); others unmeasured: recursion/unresolved `strlen`. WK gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; signed indices/immediate wrap/aligned/unaligned words/neighbor bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Initialized padding-free byte/short global arrays: MC LOCK AND/OR/XOR8 word spans | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. WK full-run gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
| Existing MOV64 exception lowering, tested on the highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

**Evidence/open:** [bitword](../../results/p-bitword-20261010.tar.gz),
[random/flags](../../results/p-rng-20261010.tar.gz),
[routing](../../results/p-regression-routing-20261010.tar.gz),
[six-core check](../../results/p-core-rmw-20261010.tar.gz),
[local carry](../../results/p-local-carry-20261010.tar.gz): raw loads/outputs/differentials. Executed family object byte-identical
to final compiler output; sequential comparison, not concurrency proof.

Canonical lacks `fault_mov64` (25 bindings); matching L1 supplies it (59).
L1 `c8da94d59` adds `local_bit64_carry`; old void/locked contracts remain.
RDRAND adds one descriptor; matching image/BTF:
`.build/p-rng-kernel-20261010/` (61 bindings).
Canonical lacks carry: four controls unmapped. WK alone measures whole-image
gains; explicitly select matching image/BTF via
`--kernel-build .build/p-rng-kernel-20261010`.
Canonical objects' numeric descriptor IDs differ: no replay on matching image;
no canonical headline gain.
`copy_from_kernel_nofault`/`_prb_read_valid` first reach GS (U); former also
retains incoming fault-result context (P7).

Matching-L1 all-120 MC: **34 lifted / 47 weak C-body alias obligations /
39 unavailable**, zero losses. Active WK frozen compiler/canonical BTF:
**29 / 47 / 44**, different inputs. SC owns trampolines.
Refreshed MC-only overlay/report: `assembly.bc`/`assembly-report.json` in the
random/flags archive; no full image codegen batch. The
[flags lesson](../../docs/lessons/machine-flags-and-atomicity.md) records the
hardware-random comparison's limits.
[Configured-branch evidence](../../results/p-inert-ex-20261010.tar.gz):
1,024 separate native/eBPF KVM pairs, zero differences; eleven CFG/register,
ten batch host controls.
P7/P8 execution-context/stack obligations; verifier semantics/limits unchanged;
all-eBPF boot/BusyBox untested.
[Full report/rounds](../../docs/history/2026-10-10-p-asm-files-rounds.md#core-rmw-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-p-core-rmw-report-20261010.tar.gz).
