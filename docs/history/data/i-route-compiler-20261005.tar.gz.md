# i-route-compiler-20261005.tar.gz

Recorded 2026-10-10 from `results/i-route-compiler-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 495,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/COMPILER-PORT.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/COMPILER-PORT.md):

> The old recognizers are retained only as test oracles extracted from git.
> Their writeback policies are retired under c2f61029, not reintroduced through
> C++. `ebpfos-route-contracts` provides an IR/BTF comparison diagnostic only.
> I is removing the unfinished staged-store transformation. Python may launch
> compiler tools and report their JSON, but must not generate source, stubs or
> IR. Raw comparison and runtime evidence: results/i-route-compiler-20261005/.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-route-compiler-20261005/unified-entry-preserved/paired-summary.json`: baseline.failures.codegen=986
- `i-route-compiler-20261005/unified-entry-preserved/paired-summary.json`: baseline.failures.entry=42
- `i-route-compiler-20261005/removal-accounting.json`: total_lines=1700
- `i-route-compiler-20261005/removal-accounting.json`: total_regex_calls=119
- `i-route-compiler-20261005/preserved-cohort.json`: ___slab_alloc.error=native_argument_count
- `i-route-compiler-20261005.tar.gz:artifact-counts`: regular_files=75
- `i-route-compiler-20261005.tar.gz:artifact-counts`: member_bytes=2662761
- `i-route-compiler-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- i-route-compiler-20261005/candidates.json: JSON parsing failed; preserved diagnostic lines only

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-route-compiler-20261005.tar.gz.001.csv](i-route-compiler-20261005.tar.gz.001.csv), [i-route-compiler-20261005.tar.gz.002.csv](i-route-compiler-20261005.tar.gz.002.csv), [i-route-compiler-20261005.tar.gz.003.csv](i-route-compiler-20261005.tar.gz.003.csv), [i-route-compiler-20261005.tar.gz.004.csv](i-route-compiler-20261005.tar.gz.004.csv), [i-route-compiler-20261005.tar.gz.005.csv](i-route-compiler-20261005.tar.gz.005.csv).
