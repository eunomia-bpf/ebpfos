# u-busybox-import-frontier-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-import-frontier-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 462,848 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-COMPILE-IN.md](../../../experiments/u-imports/BUSYBOX-COMPILE-IN.md):

> A follow-up import audit of the same guest run classified its ten first
> missing-BTF failures: one assembly static call, two reads of native mutable
> `jiffies`, six native ops-table address uses whose initializers name a C
> callback, and one direct callback-address store. Copying the callback bodies
> would not preserve the native addresses used by those instructions. The exact
> linked IR has eight aliases, only two of functions, and neither function alias
> is called by this image. Thus aliases hide no further direct C callee in this
> set. Row-level evidence is in
> `results/u-busybox-import-frontier-20261002/`; the guest admissions remain
> 22/1,071 because this audit made no compiler change or new guest run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-busybox-import-frontier-20261002/aliases.tsv`: rows=9
- `u-busybox-import-frontier-20261002/alias-uses.tsv`: rows=2
- `u-busybox-import-frontier-20261002/same-ir-externs.tsv`: rows=7
- `u-busybox-import-frontier-20261002.tar.gz:artifact-counts`: regular_files=10
- `u-busybox-import-frontier-20261002.tar.gz:artifact-counts`: member_bytes=5192921
- `u-busybox-import-frontier-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-busybox-import-frontier-20261002/aliases.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-import-frontier-20261002/alias-uses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-import-frontier-20261002.tar.gz.001.csv](u-busybox-import-frontier-20261002.tar.gz.001.csv).
