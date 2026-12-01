# m2-composed-selected892-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-composed-selected892-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-two-pipeline-20261005.md](../../../docs/history/m2-busybox-two-pipeline-20261005.md):

> - `91747cd3` V terminal-diagnostic parser and pinned-cut classification landing: current selected **891/1031 compiled / 222/1031 individually admitted / 25 route providers** (+0/+0/+0; no compiled or admitted object was selected by the classifier). V's 890-object terminal table recovers one printk-split failed case without changing its verdict. Current 891-object first failures: verifier_pointer_type=204, libbpf_open_failed=192, unresolved_external_btf=113, unmapped_x86_operation=91, verifier_invalid_access=75, verifier_reject=61, llvm_error=15, verifier_unknown_opcode=13, libbpf_load_failed=11, codegen_failed=9, bpf_return_abi=9, bpf_call_abi=8, backend_select=5, builtin_memcpy=2, entry_failed=1; x86 opcode/section split, 91-root cut hub table; denied native imports: **149 full-load cases**. Current nine-batch full KVM and focused `io_serial_in` reconciliation: `results/m2-p-div64-merged-20261004/`; latest separate composed route remains 25 substituted / 22 exercised / 817 compiled calls. Arena compat isolates; it does not verify.
> - `1f423fe6` Q pinned PUSHF audit (diagnostic-only) and fresh composition of the current selected cut: **891/1031 compiled / 222/1031 individually admitted / 25 substituted providers** (+0/+0/+0); the 891 selected objects, pinned image and loader have not changed since the nine-batch full load at `results/m2-p-div64-merged-20261004/`. First failure [context excerpt ends]

Recorded command/input/tool observations:

- `m2-composed-selected892-20261004/oracle/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-composed-selected892-20261004/oracle/console.log`: COMPOSED_RESULT selected=26 substituted=26 exercised=23 compiled_calls=505 fallbacks=0 native_imports=0 trace_calls=45444 native_trace_calls=38809 share=0.011113 first_divergence=-1
- `m2-composed-selected892-20261004/input-cut-coverage.tsv`: counts.first_failure.unresolved_external_btf=116
- `m2-composed-selected892-20261004/oracle/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-composed-selected892-20261004/oracle/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-composed-selected892-20261004/oracle/console.log`: libbpf: BTF loading error: -EINVAL
- `m2-composed-selected892-20261004/input-cut-coverage.tsv`: numeric.native_calls.count=1031
- `m2-composed-selected892-20261004.tar.gz:artifact-counts`: regular_files=8
- `m2-composed-selected892-20261004.tar.gz:artifact-counts`: member_bytes=324129

The extract contains 3,306 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-composed-selected892-20261004.tar.gz.001.csv](m2-composed-selected892-20261004.tar.gz.001.csv).
