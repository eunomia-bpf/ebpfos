# r-scalar-output-20261003.tar.gz

Recorded 2026-10-10 from `results/r-scalar-output-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-writeback.md](../../../docs/history/runtime-before-end-state/composed-writeback.md):

> `calc_wheel_index` has BTF signature `(u64, u64, u64 *) -> s32`. Its unchanged
> source stores the output word in every predecessor of its return block. The
> same generated staging path carries that word and the signed scalar result.
> A single-provider four-vCPU KVM run passed stock admission, executed **8
> compiled calls / 0 fallbacks**, and matched native BusyBox output. Raw:
> `results/r-scalar-output-20261003/one/console.log`.

Recorded command/input/tool observations:

- `r-scalar-output-20261003/one/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Sat Oct  3 20:58:24 UTC 2026
- `r-scalar-output-20261003/twelve/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #18 SMP PREEMPT Sat Oct  3 21:00:03 UTC 2026

Observed results (source statements, including failed attempts):

- `r-scalar-output-20261003/one/console.log`: COMPOSED_RESULT selected=1 substituted=1 exercised=1 compiled_calls=8 trace_calls=38387 native_trace_calls=39756 share=0.000208 first_divergence=-1
- `r-scalar-output-20261003/twelve/console.log`: COMPOSED_RESULT selected=12 substituted=12 exercised=11 compiled_calls=270 trace_calls=42734 native_trace_calls=41377 share=0.006318 first_divergence=-1
- `r-scalar-output-20261003/one/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-scalar-output-20261003/one/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-scalar-output-20261003/twelve/guest-result.txt`: done_second=6
- `r-scalar-output-20261003.tar.gz:artifact-counts`: regular_files=6
- `r-scalar-output-20261003.tar.gz:artifact-counts`: member_bytes=33966

The extract contains 47 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-scalar-output-20261003.tar.gz.001.csv](r-scalar-output-20261003.tar.gz.001.csv).
