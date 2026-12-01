# r-empty-barrier-20261004.tar.gz

Recorded 2026-10-10 from `results/r-empty-barrier-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> The real 4-vCPU, 3-GiB KVM run used the tmpfs BusyBox command in
> `results/r-empty-barrier-20261004/twentyfour-acpi/console.log`. Native and
> substituted output were both `EBPFOS\nhello from the initramfs\nSHMEM\n`;
> `first_divergence=-1`. All 24 selected providers admitted, 22 were exercised,
> and they made **816 compiled calls**, with zero native fallbacks and zero trace
> drops or overruns. The image SHA-256 was
> `10fea967be96e01774db37efdc4e3608b34dfff3e68118c15389a9ecbbff45d1`.

Recorded command/input/tool observations:

- `r-empty-barrier-20261004/twentyfour-acpi/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 05:37:26 UTC 2026
- `r-empty-barrier-20261004/twentyfour/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 05:31:36 UTC 2026

Observed results (source statements, including failed attempts):

- `r-empty-barrier-20261004/twentyfour-acpi/console.log`: COMPOSED_RESULT selected=24 substituted=24 exercised=22 compiled_calls=816 trace_calls=80349 native_trace_calls=72826 share=0.010156 first_divergence=-1
- `r-empty-barrier-20261004/twentyfour/console.log`: COMPOSED_FAIL native command or trace
- `r-empty-barrier-20261004/twentyfour-acpi/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-empty-barrier-20261004/twentyfour-acpi/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-empty-barrier-20261004/twentyfour-acpi/console.log`: libbpf: BTF loading error: -22
- `r-empty-barrier-20261004.tar.gz:artifact-counts`: regular_files=5
- `r-empty-barrier-20261004.tar.gz:artifact-counts`: member_bytes=41254

The extract contains 36 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-empty-barrier-20261004.tar.gz.001.csv](r-empty-barrier-20261004.tar.gz.001.csv).
