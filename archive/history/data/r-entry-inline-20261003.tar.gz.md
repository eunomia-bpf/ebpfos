# r-entry-inline-20261003.tar.gz

Recorded 2026-10-10 from `results/r-entry-inline-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 1,617,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/entry-inline-metric.md](../../../docs/history/runtime-before-end-state/entry-inline-metric.md):

> Six real KVM guest batches used four vCPUs and 3 GiB each. Every guest log has
> `F_GUEST_END`; the compiler and verifier failures remain in the raw logs at
> `results/r-entry-inline-20261003/merged/` (coverage, compressed guest output,
> and exact source/plugin hashes in `manifest.json`). This result measures
> standalone admission of the exact set, not composed BusyBox execution.

Recorded command/input/tool observations:

- `r-entry-inline-20261003/merged/control-shared/guest-1.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-entry-inline-20261003/merged/control-shared/guest-0.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-entry-inline-20261003/merged/control-shared/guest-2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-entry-inline-20261003/merged/control-shared/guest-1.log.gz`: libbpf: object '11358__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `r-entry-inline-20261003/merged/control-shared/guest-1.log.gz`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `r-entry-inline-20261003/merged/control-shared/guest-1.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-entry-inline-20261003/merged/control-shared/guest-1.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-entry-inline-20261003/merged/candidate-shared/guest-2.log.gz`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100
- `r-entry-inline-20261003.tar.gz:artifact-counts`: regular_files=18
- `r-entry-inline-20261003.tar.gz:artifact-counts`: member_bytes=2248417

The extract contains 41,305 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 18 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-entry-inline-20261003.tar.gz.001.csv](r-entry-inline-20261003.tar.gz.001.csv), [r-entry-inline-20261003.tar.gz.002.csv](r-entry-inline-20261003.tar.gz.002.csv), [r-entry-inline-20261003.tar.gz.003.csv](r-entry-inline-20261003.tar.gz.003.csv), [r-entry-inline-20261003.tar.gz.004.csv](r-entry-inline-20261003.tar.gz.004.csv), [r-entry-inline-20261003.tar.gz.005.csv](r-entry-inline-20261003.tar.gz.005.csv).
