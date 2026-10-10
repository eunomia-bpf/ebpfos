# q-pushf-pinned-cut-20261004.tar.gz

Recorded 2026-10-10 from `results/q-pushf-pinned-cut-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 3,616,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> A focused matching-image cut rerun used the committed `1e4cc0c1` driver and
> compiler, the same linked IR, image, provider inputs and 33 executed roots
> whose preceding cut first reported `opcode:pushf`. The only intended input
> change was regenerating KOperation IDs from that image. Ready sidecar rows
> rose from 0 to 419. Among these 33 roots, 17 had PUSHF as their first
> unready source form before the refresh; afterward 16 first reach CLI and
> one reaches LEA. All 33 still stop at `unmapped_x86_operation`, with
> **0 BPF objects and 0 admissions before and after**. The raw inputs,
> coverage, ready rows and per-root first-form comparison are at
> `results/q-pushf-pinned-cut-20261004/`. No new BPF object was produced, so
> there was no new guest opcode batch or composed BusyBox run. The earlier
> four-vCPU PUSHF fixture remains the execution evidence for the recipe.
> **Measured movement among the 33 targeted canonical roots: zero unblocked,
> zero additional BPF compilations or stock-verifier admissions, and zero
> additional composed functions.** The full 1,031-root cut was not rerun.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-pushf-pinned-cut-20261004/run/coverage.tsv`: counts.first_failure.unmapped_x86_operation=33
- `q-pushf-pinned-cut-20261004/run/coverage.tsv`: outcomes[0].first_failure=unmapped_x86_operation
- `q-pushf-pinned-cut-20261004/koperation-ids.tsv`: rows=14
- `q-pushf-pinned-cut-20261004/first-unready-forms.tsv`: rows=66
- `q-pushf-pinned-cut-20261004/irq-image-ids.tsv`: rows=16
- `q-pushf-pinned-cut-20261004.tar.gz:artifact-counts`: regular_files=72
- `q-pushf-pinned-cut-20261004.tar.gz:artifact-counts`: member_bytes=23477426
- `q-pushf-pinned-cut-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=11

The extract contains 18,544 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 72 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-pushf-pinned-cut-20261004/irq-image-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-pushf-pinned-cut-20261004/run/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-pushf-pinned-cut-20261004.tar.gz.001.csv](q-pushf-pinned-cut-20261004.tar.gz.001.csv), [q-pushf-pinned-cut-20261004.tar.gz.002.csv](q-pushf-pinned-cut-20261004.tar.gz.002.csv).
