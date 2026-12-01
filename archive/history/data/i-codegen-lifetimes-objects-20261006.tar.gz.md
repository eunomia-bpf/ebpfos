# i-codegen-lifetimes-objects-20261006.tar.gz

Recorded 2026-10-10 from `results/i-codegen-lifetimes-objects-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 215,277,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw/decoded guest logs, build/load tables, diagnostics, measured source,
> input hashes, candidate summary and object digests are archived in
> `results/i-codegen-lifetimes-20261006.tar.gz`: **36,093 hash-verified files
> /45,161,145 bytes**, SHA-256
> `30a1635403ed8935f085706e795bfdcd2122e3f27fe865fdf25c73e6f815af54`.
> All **826** exact objects are retained in
> `results/i-codegen-lifetimes-objects-20261006.tar.gz`: **593,998,288 bytes**,
> SHA-256 `998b1b6c0f5ccc6104a363e764b064799d500ac283c131920283de2fece97d8f`.
> Both archives are read back sequentially and every file hash is checked
> before deleting owned build and unpacked result directories. Large IR and
> images remain outside results in the matching canonical artifact directory.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-codegen-lifetimes-objects-20261006.tar.gz:artifact-counts`: regular_files=826
- `i-codegen-lifetimes-objects-20261006.tar.gz:artifact-counts`: member_bytes=593998288
- `i-codegen-lifetimes-objects-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=826

The extract contains 4 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 826 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-codegen-lifetimes-objects-20261006.tar.gz.001.csv](i-codegen-lifetimes-objects-20261006.tar.gz.001.csv).
