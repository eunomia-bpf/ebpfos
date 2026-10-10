# m2-u-map-export-selected891-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-u-map-export-selected891-20261004.tar.gz`. Run date 2026-10-04 (name); lane M2; stored allocation 27,901,952 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-two-pipeline-20261005.md](../../../docs/history/m2-busybox-two-pipeline-20261005.md):

> - `91747cd3` V terminal-diagnostic parser and pinned-cut classification landing: current selected **891/1031 compiled / 222/1031 individually admitted / 25 route providers** (+0/+0/+0; no compiled or admitted object was selected by the classifier). V's 890-object terminal table recovers one printk-split failed case without changing its verdict. Current 891-object first failures: verifier_pointer_type=204, libbpf_open_failed=192, unresolved_external_btf=113, unmapped_x86_operation=91, verifier_invalid_access=75, verifier_reject=61, llvm_error=15, verifier_unknown_opcode=13, libbpf_load_failed=11, codegen_failed=9, bpf_return_abi=9, bpf_call_abi=8, backend_select=5, builtin_memcpy=2, entry_failed=1; x86 opcode/section split, 91-root cut hub table; denied native imports: **149 full-load cases**. Current nine-batch full KVM and focused `io_serial_in` reconciliation: `results/m2-p-div64-merged-20261004/`; latest separate composed route remains 25 substituted / 22 exercised / 817 compiled calls. Arena compat isolates; it does not verify.
> - `1f423fe6` Q pinned PUSHF audit (diagnostic-only) and fresh composition of the current selected cut: **891/1031 compiled / 222/1031 individually admitted / 25 substituted providers** (+0/+0/+0); the 891 selected objects, pinned image and loader have not changed since the nine-batch full load at `results/m2-p-div64-merged-20261004/`. First failure [context excerpt ends]

Recorded command/input/tool observations:

- `m2-u-map-export-selected891-20261004/full/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-map-export-selected891-20261004/full/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-map-export-selected891-20261004/full/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-u-map-export-selected891-20261004/full/guest-6/guest.log`: libbpf: object '12976__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m2-u-map-export-selected891-20261004/full/guest-6/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m2-u-map-export-selected891-20261004/q-pinned-ids.tsv`: rows=16
- `m2-u-map-export-selected891-20261004/full/map-exports.tsv`: rows=891
- `m2-u-map-export-selected891-20261004/full/guest-6/qemu-exit-code.txt`: 0
- `m2-u-map-export-selected891-20261004.tar.gz:artifact-counts`: regular_files=194
- `m2-u-map-export-selected891-20261004.tar.gz:artifact-counts`: member_bytes=86188260
- `m2-u-map-export-selected891-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=123

The extract contains 21,404 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 194 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-u-map-export-selected891-20261004/q-pinned-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-u-map-export-selected891-20261004.tar.gz.001.csv](m2-u-map-export-selected891-20261004.tar.gz.001.csv), [m2-u-map-export-selected891-20261004.tar.gz.002.csv](m2-u-map-export-selected891-20261004.tar.gz.002.csv), [m2-u-map-export-selected891-20261004.tar.gz.003.csv](m2-u-map-export-selected891-20261004.tar.gz.003.csv).
