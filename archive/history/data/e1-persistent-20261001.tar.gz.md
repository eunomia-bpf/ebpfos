# e1-persistent-20261001.tar.gz

Recorded 2026-10-10 from `results/e1-persistent-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 929,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> The next E1 entry, `entry_component.c`, combines the extracted Linux
> `anon_pipe_read` and `anon_pipe_write` bodies. It initializes a ring once
> for one object handle, keeps the pipe root at the arena's fixed first page,
> and allocates per-call wrappers inside that arena. This is a
> single-handle feasibility prototype, not a general componentizer output;
> poll, release, object migration and Linux pipe construction remain outside
> it. Clang 18.1.3 compiled the combined object
> (`results/e1-persistent-20261001/component.o`).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `e1-persistent-20261001.tar.gz:artifact-counts`: regular_files=7
- `e1-persistent-20261001.tar.gz:artifact-counts`: member_bytes=2046357
- `e1-persistent-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 7 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [e1-persistent-20261001.tar.gz.001.csv](e1-persistent-20261001.tar.gz.001.csv).
