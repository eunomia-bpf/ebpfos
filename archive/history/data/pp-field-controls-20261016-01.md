# pp-field-controls-20261016-01

Recorded 2026-10-10 from `results/pp-field-controls-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/field-analysis.md](../../archive/experiments/pp-process-versions/field-analysis.md):

> The separate contract KVM, raw
> `results/pp-field-controls-20261016-01/`, admits the valid policy but rejects
> a forged address at4 processed instructions and an unchecked nullable
> dereference at6. A shortened same-name VMA record verifies at23 instructions,
> then RT refuses publication with `EPROTOTYPE`. It is never installed. This
> distinguishes verifier memory safety from the native caller's full-layout
> contract. The first report expected different verifier wording; its assertion
> and source remain retained before the corrected extraction.

Recorded command/input/tool observations:

- `pp-field-controls-20261016-01/controls/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-field-controls-20261016-01/controls/control.log.gz`: libbpf: prog 'load_root': BPF program load failed: -EINVAL
- `pp-field-controls-20261016-01/controls/control.log.gz`: libbpf: prog 'load_root': failed to load: -EINVAL
- `pp-field-controls-20261016-01/controls-serial.log.gz`: RT_COMPONENT_RESULTS_BEGIN
- `pp-field-controls-20261016-01/controls-serial.log.gz`: RT_COMPONENT_RESULTS_END
- `pp-field-controls-20261016-01/controls/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-field-controls-20261016-01/controls/control.log.gz`: libbpf: prog 'load_root': BPF program load failed: -EACCES
- `pp-field-controls-20261016-01/controls/control.log.gz`: libbpf: prog 'load_root': failed to load: -EACCES
- `pp-field-controls-20261016-01/controls/control.log.gz`: libbpf: failed to load object '/unchecked-null.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-field-controls-20261016-01/controls/manager-55.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-field-controls-20261016-01/controls/field.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-field-controls-20261016-01/controls/field.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-field-controls-20261016-01.001.csv](pp-field-controls-20261016-01.001.csv).
