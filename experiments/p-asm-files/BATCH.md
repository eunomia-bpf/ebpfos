# Assembly batch

Completed `001808`: **13,851/20,965 compiled; 2,813 own-body admitted; 2,605 closure-complete**. Scoped gains unattributed; full WK gains pending. Pairs below use separate native/BPF KVM. Retired CPU arrays violate design; U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| RDRAND/RDSEED64 register/flags; one-byte SETCCm; RDRAND KOperation | **1 scoped admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions). **4/4 newly compiled**, including `extract_entropy` (175 reached closures). Other three unmeasured: unresolved `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update`. Canonical: only RDSEED wrapper compiles; gain pending | **1,024 pairs**, zero flag/value-relationship failures; register/memory SETcc and all defined condition flags. Stock rejects a one-byte store past its map. Random words/availability are independent. No hardware failures; failure-return path untested. Five host constraint tests/three descriptor tests pass |
| MC/constraint memory-KOperation classification; first-failure rank | **0; unchanged.** Four already-compiled matching-L1 core bodies: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; pointer exchanges `wake_q_add`/`mark_oom_victim` need V storage/alignment. Read-only WK classification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family/48 report tests pass; four paired objects byte-identical. Stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (no own-body verdict). Semantics unchanged; unexecuted |
| Unlocked BTS/BTR64: CF/inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray rejects nullable parameter read at instruction 10 (V); others unmeasured: recursion/unresolved `strlen`. full gain pending | **1,024 matching pairs**; signed indices/immediate wrap/aligned/unaligned words/neighbor bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Padding-free initialized byte/short arrays: LOCK AND/OR/XOR8 word spans | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. full gain pending | **1,024 matching pairs**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Typed CPU/storage contracts → U; other MC/recovery failures → P | **0.** Eight prior admissions blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | Semantics unchanged; differential unrun |
| Existing MOV64 exception lowering/highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

**Evidence/open:** [bitword](../../results/p-bitword-20261010.tar.gz),
[random/flags](../../results/p-rng-20261010.tar.gz),
[routing](../../results/p-regression-routing-20261010.tar.gz),
[six-core check](../../results/p-core-rmw-20261010.tar.gz),
[local carry](../../results/p-local-carry-20261010.tar.gz): loads/outputs/differentials. Executed family object matches final bytes; sequential comparison, no concurrency proof.

Canonical lacks `fault_mov64` (25 bindings); matching L1 has 59. `c8da94d59` adds `local_bit64_carry`, retaining void/locked contracts; RDRAND adds descriptor. Matching image/BTF: `.build/p-rng-kernel-20261010/` (61 bindings); WK needs `--kernel-build .build/p-rng-kernel-20261010`. Canonical carry controls: four unmapped; numeric IDs differ, no replay/headline gain. `copy_from_kernel_nofault`/`_prb_read_valid` first reach GS (U); former retains P7 fault-result context.

Matching-L1 all-120 MC: **34 lifted/47 weak aliases/39 unavailable**, zero losses; frozen canonical WK **29/47/44**, different inputs. SC owns trampolines. Random archive retains MC-only `assembly.bc`/report; no full-image codegen. [Flags limits](../../docs/lessons/machine-flags-and-atomicity.md). [Configured branches](../../results/p-inert-ex-20261010.tar.gz): 1,024 separate native/BPF pairs, zero differences; eleven CFG/register/ten batch controls. P7/P8 context/stack open; verifier unchanged; boot/BusyBox untested.

[Full report/rounds](../../docs/history/2026-10-10-p-asm-files-rounds.md#hardware-random-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-p-hardware-random-report-20261010.tar.gz).
[Cleanup CSV](cleanup-p-hardware-random-report.csv).
