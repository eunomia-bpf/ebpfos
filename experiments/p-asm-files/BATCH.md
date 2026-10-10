# Assembly batch

Completed WK `001808`: **13,851/20,965 compiled; 2,813 own-body admitted;
2,605 closure-complete**. Scoped results below have no attributed full-run gain.
Native/BPF comparisons ran separately in KVM. Retired CPU arrays violate design;
U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Native MC upper-register facts retained at inline CALL alternatives | **0 admissions; 1 newly compiled:** `clear_page` (17 instructions). Load stops before verifier: missing `init_top_pgt` BTF. **75 sites** annotated across image, remaining compile gain awaits WK | **1,024 matching pairs**, live i32 inputs with configured ADD/ROR/XOR replacing CALL; 12 CFG/two register controls. Canonical admits; test-run `-524`; execution uses existing L1 image |
| Unlocked BTC64 memory; CF/inverse/ignored result; `local_btc64` | **0 original admissions; 1 newly compiled:** `input_handle_event` (439 instructions; 81 closures). Unmeasured: unresolved `input_handle_abs_event`. Canonical descriptor absent | **1,024 matching pairs**; signed offsets, immediate wrap, aligned/unaligned words, guards/ignored CF. Stock rejects bit 256 beyond 8-byte map. Three constraints/21 BTF/two descriptor checks |
| RDRAND/RDSEED64 flags, SETCCm, RDRAND KOperation | **1 wrapper admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions); **4/4 newly compiled**, including `extract_entropy` (175 closures). Others unmeasured: `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update` unresolved. Canonical compiles only wrapper | **1,024 pairs**, zero flag/value-relationship failures; register/memory SETcc, defined flags. Out-of-bounds store rejects. Independent random availability; no hardware failures observed, failure-return untested. Five constraints/three descriptor checks |
| Memory-KOperation classification/first-failure rank | **0.** Four already compiled: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; `wake_q_add`/`mark_oom_victim` need V. Corrected 238 owners, including `copy_from_kernel_nofault` → U | Ten memory/48 report checks; four byte-identical objects. KVM: two nullable rejects, unresolved IRQ, entry complexity; no own-body verdict/execution |
| Unlocked BTS/BTR64, CF/inverse; nonvolatile memory clobbers | **0 admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray nullable read rejects at instruction 10 (V); others recursion/unresolved `strlen` | **1,024 matching pairs**; signed/wrapped/aligned/unaligned indexes, neighbors. Bounds reject; six bit/BTF controls |
| Padding-free initialized byte/short arrays; LOCK AND/OR/XOR8 spans | **3 original admissions:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 unresolved loads, two missing spans | **1,024 matching pairs**; SF/ZF, array/guard bytes; seven host controls |
| Typed CPU/storage → U; MC/recovery → P | **0.** Eight prior admissions blocked; eleven original checks/44 report tests | Unchanged semantics; differential unrun |
| Existing MOV64 exception lowering | **0.** `sized_strscpy` compiles with L1 `fa4111f7e`; named body rejects at instruction 21, `mem_or_null` arithmetic (V) | Load only |

[Register raw](../../results/p-call-registers-20261010.tar.gz)/[CSV](call-registers-20261010.csv): scoped WK `035509` stages, same compiler with/without native facts. All-120 MC **34/47/39**, zero lost bodies; no separate full compile/load batch. WK next full run supplies admission attribution.

[BTC raw](../../results/p-btc-20261010.tar.gz)/[CSV](btc-20261010.csv): zero P-owned losses among WK's 53.
Matching `.build/p-btc-kernel-20261010/` has 62 bindings; canonical has 25,
lacks `fault_mov64`/carry/BTC descriptors. Numeric IDs differ; WK requires
matching BTF/fresh compilation. All-120 MC matching **34/47/39**, frozen
canonical **29/47/44**: different inputs, no losses. P7/P8 context/stack open;
limits unchanged, boot/BusyBox untested.

[Full report, evidence and rounds](../../docs/history/2026-10-10-p-asm-files-rounds.md#btc-report-before-condensation).
[Cleanup audit](../../results/docs-cleanup-p-btc-report-20261010.tar.gz); [CSV](cleanup-p-btc-report.csv).
