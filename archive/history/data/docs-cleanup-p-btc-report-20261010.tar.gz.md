# docs-cleanup-p-btc-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-p-btc-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> BTC raw/CSV: zero P-owned losses among WK's 53.
> Matching `.build/p-btc-kernel-20261010/` has 62 bindings; canonical has 25,
> lacks `fault_mov64`/carry/BTC descriptors. Numeric IDs differ; WK requires
> matching BTF/fresh compilation. All-120 MC matching **34/47/39**, frozen
> canonical **29/47/44**: different inputs, no losses. P7/P8 context/stack open;
> limits unchanged, boot/BusyBox untested.
>
> Full report, evidence and rounds.
> Cleanup audit; CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | RDRAND/RDSEED64 register/flags; one-byte SETCCm; RDRAND KOperation | **1 scoped admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions). **4/4 newly compiled**, including `extract_entropy` (175 reached closures). Other three unmeasured: unresolved `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update`. Canonical: only RDSEED wrapper compiles; gain pending | **1,024 pairs**, zero flag/value-relationship failures; register/memory SETcc and all defined condition flags. Stock rejects a one-byte store past its map. Random words/availability are independent. No hardware failures; failure-return path untested. Five host constrai
- `original-report.md`: | MC/constraint memory-KOperation classification; first-failure rank | **0; unchanged.** Four already-compiled matching-L1 core bodies: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; pointer exchanges `wake_q_add`/`mark_oom_victim` need V storage/alignment. Read-only WK classification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family/48 report tests pass; four paired objects byte-identical. Stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (no own-body verdict). Seman
- `original-report.md`: Completed `001808`: **13,851/20,965 compiled; 2,813 own-body admitted; 2,605 closure-complete**. Scoped gains unattributed; full WK gains pending. Pairs below use separate native/BPF KVM. Retired CPU arrays violate design; U owns routing.
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `original-report.md`: | Unlocked BTC64 register/immediate memory updates; CF/inverted CF or ignored result; image-bound `local_btc64` | **0 new original-body admissions; 1 newly compiled:** `input_handle_event` (439 instructions; 81 reached closures). Load unmeasured: unresolved `input_handle_abs_event`. Canonical lacks the descriptor. WK gain pending | **1,024 matching KVM pairs**, zero differences; signed offsets, immediate wrapping, aligned/unaligned words, guards and ignored CF. Stock rejects bit 256 outside its 8-byte map. Three host constraints, 21 real-BTF controls and two descriptor tests pass |
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-p-btc-report-20261010.tar.gz:artifact-counts`: regular_files=5
- `docs-cleanup-p-btc-report-20261010.tar.gz:artifact-counts`: member_bytes=15500

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-p-btc-report-20261010.tar.gz.001.csv](docs-cleanup-p-btc-report-20261010.tar.gz.001.csv).
