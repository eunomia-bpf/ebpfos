# u-context-pairs-20261005.tar.gz

Recorded 2026-10-10 from `results/u-context-pairs-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/CONTEXT-PAIR-GENERATOR.md](../../../docs/history/toolchain-before-end-state/u-imports-native/CONTEXT-PAIR-GENERATOR.md):

> Clang 18.1.3, retained pahole 1.31, and libbpf decoded a test image with
> both raw-spinlock and mutex context tags. The generator emitted the one
> raw-spinlock pair and excluded the mutex; removing the imported release
> emitted zero pairs. The emitted C definitions compiled and the host fixture
> ran with exit zero. Raw input, generated output and command transcript:
> `results/u-context-pairs-20261005.tar.gz`.

Recorded command/input/tool observations:

- `u-context-pairs-20261005/versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-context-pairs-20261005/commands.txt`: clang -g -O0 -c u_lock_fixture.c -o u_lock_fixture.o
- `u-context-pairs-20261005/commands.txt`: pahole -J --btf_gen_optimized u_lock_fixture.o

Observed results (source statements, including failed attempts):

- `u-context-pairs-20261005/u_current_pairs.tsv`: rows=1
- `u-context-pairs-20261005/u_none_report.tsv`: rows=1
- `u-context-pairs-20261005/u_context_report.tsv`: rows=2
- `u-context-pairs-20261005.tar.gz:artifact-counts`: regular_files=12
- `u-context-pairs-20261005.tar.gz:artifact-counts`: member_bytes=6683
- `u-context-pairs-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-context-pairs-20261005/u_current_pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-context-pairs-20261005/u_none_report.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-context-pairs-20261005/u_context_report.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-context-pairs-20261005.tar.gz.001.csv](u-context-pairs-20261005.tar.gz.001.csv).
