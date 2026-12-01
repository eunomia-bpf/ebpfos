# u-field-hook-20261005.tar.gz

Recorded 2026-10-10 from `results/u-field-hook-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 126,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Kernel commit `953b1ab38` passes the loading `bpf_prog` to the standard
> `btf_struct_access` program-type callback. It preserves the existing
> sched-ext callback and all current write decisions. The canonical config's
> `kernel/bpf/verifier.o` compiled; raw output is in
> `results/u-field-hook-20261005/verifier-build.log`. That config disables
> sched-ext, so its callback was updated by signature inspection but was not
> compiled in this variant. No field-write grant or syscall callback is
> installed yet, and no admission gain is claimed for this plumbing step.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-field-hook-20261005/program-fields-rebase-self.tsv`: rows=286
- `u-field-hook-20261005/program-fields-current.tsv`: rows=315
- `u-field-hook-20261005/declarations-current.tsv`: rows=3326
- `u-field-hook-20261005/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#6)
- `u-field-hook-20261005.tar.gz:artifact-counts`: regular_files=7
- `u-field-hook-20261005.tar.gz:artifact-counts`: member_bytes=761541

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-field-hook-20261005/declarations-current.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-field-hook-20261005.tar.gz.001.csv](u-field-hook-20261005.tar.gz.001.csv).
