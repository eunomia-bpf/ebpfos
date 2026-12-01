# u-context-lowering-20261005.tar.gz

Recorded 2026-10-10 from `results/u-context-lowering-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/CONTEXT-PAIR-LOWERING.md](../../archive/experiments/u-imports/CONTEXT-PAIR-LOWERING.md):

> Host evidence: Clang 18.1.3 produced an IR fixture with one matched pair and
> one ambiguous double acquire. The LLVM pass, `verify`, and BPF `llc` passed.
> The matched call sites use the acquire token at release; the ambiguous source
> calls remain native. The BPF object contains both wrapper externs and BTF.
> Kbuild compiled `kernel/ebpfos/imports-generated.o` with generated
> `_raw_spin_lock`/`_raw_spin_unlock` wrapper definitions and both BTF ID
> entries. Raw fixture, generated files, BPF object, Kbuild log and commands:
> `results/u-context-lowering-20261005.tar.gz`.

Recorded command/input/tool observations:

- `u-context-lowering-20261005/versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-context-lowering-20261005/commands.txt`: clang -g -O1 -emit-llvm -c u_context_ir.c -o u_context_ir.bc
- `u-context-lowering-20261005/commands.txt`: U_CONTEXT_PAIRS=u_context_report.tsv opt -load-pass-plugin=context_pairs.so -passes=u-context-pairs,verify u_context_ir.bc -o u_context_lowered.bc

Observed results (source statements, including failed attempts):

- `u-context-lowering-20261005/u_context_report.tsv`: rows=2
- `u-context-lowering-20261005/u_real_pairs.tsv`: rows=2
- `u-context-lowering-20261005/u_real_effect_bindings.tsv`: rows=2
- `u-context-lowering-20261005.tar.gz:artifact-counts`: member_bytes=141241
- `u-context-lowering-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1
- `u-context-lowering-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 13 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-context-lowering-20261005/u_context_report.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-context-lowering-20261005/u_real_pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-context-lowering-20261005.tar.gz.001.csv](u-context-lowering-20261005.tar.gz.001.csv).
