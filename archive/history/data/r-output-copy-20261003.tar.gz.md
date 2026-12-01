# r-output-copy-20261003.tar.gz

Recorded 2026-10-10 from `results/r-output-copy-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 118,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-writeback.md](../../../docs/history/runtime-before-end-state/composed-writeback.md):

> For `set_normalized_timespec64`, matching BTF says `struct timespec64` is
> 16 bytes. The unchanged source has two 64-bit stores in its final block and
> paired ±1,000,000,000 loop steps. The generated entry admits signed inputs
> within ±4,000,000,000 and sends others to native; the bounded source loops
> remain visible to the stock verifier. The unbounded trial exhausted verifier
> logging, and the first bounded trial reloaded an unchecked frame scalar,
> losing the bound. The final entry passes the checked SSA value to the source.
> Those diagnostic logs are compressed under `results/r-output-copy-20261003/`.

Recorded command/input/tool observations:

- `r-output-copy-20261003/eleven/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sat Oct  3 20:43:11 UTC 2026
- `r-output-copy-20261003/bounded-reuse/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sat Oct  3 20:43:11 UTC 2026
- `r-output-copy-20261003/one/console.log.gz`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sat Oct  3 20:43:11 UTC 2026

Observed results (source statements, including failed attempts):

- `r-output-copy-20261003/eleven/console.log`: COMPOSED_RESULT selected=11 substituted=11 exercised=10 compiled_calls=279 trace_calls=44024 native_trace_calls=39403 share=0.006337 first_divergence=-1
- `r-output-copy-20261003/bounded-reuse/console.log`: COMPOSED_RESULT selected=1 substituted=1 exercised=1 compiled_calls=6 trace_calls=40496 native_trace_calls=38591 share=0.000148 first_divergence=-1
- `r-output-copy-20261003/eleven/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-output-copy-20261003/eleven/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-output-copy-20261003/eleven/console.log`: libbpf: BTF loading error: -22
- `r-output-copy-20261003/bounded/console.log.gz`: libbpf: failed to load object '/opt/set_normalized_timespec64.o'
- `r-output-copy-20261003.tar.gz:artifact-counts`: regular_files=10
- `r-output-copy-20261003.tar.gz:artifact-counts`: member_bytes=178799

The extract contains 75 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-output-copy-20261003.tar.gz.001.csv](r-output-copy-20261003.tar.gz.001.csv).
