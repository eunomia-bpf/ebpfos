# r-field-writeback-20261003.tar.gz

Recorded 2026-10-10 from `results/r-field-writeback-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> The four-vCPU, 3-GiB KVM guest produced `EBPFOS\nhello from the initramfs\n`
> on both native and substituted paths, with `first_divergence=-1`. All 22
> selected providers admitted; 20 received compiled calls, totalling **399**,
> with zero native fallbacks and zero trace drops or overruns. The image SHA-256
> is `69d6d8fcf3ec0cc507ccf2fb085787612005d8db1f8f559a78876470fed07688`.
> Raw: `results/r-field-writeback-20261003/twentytwo/console.log`.

Recorded command/input/tool observations:

- `r-field-writeback-20261003/twentytwo/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #8 SMP PREEMPT Sat Oct  3 23:22:43 UTC 2026

Observed results (source statements, including failed attempts):

- `r-field-writeback-20261003/twentytwo/console.log`: COMPOSED_RESULT selected=22 substituted=22 exercised=20 compiled_calls=399 trace_calls=45006 native_trace_calls=38731 share=0.008865 first_divergence=-1
- `r-field-writeback-20261003/twentytwo/console.log`: libbpf: BTF loading error: -22
- `r-field-writeback-20261003/twentytwo/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-field-writeback-20261003/twentytwo/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-field-writeback-20261003/twentytwo/guest-result.txt`: done_second=6
- `r-field-writeback-20261003.tar.gz:artifact-counts`: regular_files=3
- `r-field-writeback-20261003.tar.gz:artifact-counts`: member_bytes=31089

The extract contains 34 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-field-writeback-20261003.tar.gz.001.csv](r-field-writeback-20261003.tar.gz.001.csv).
