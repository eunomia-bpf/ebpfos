# u-typed-store-read-facts-20261010.tar.gz

Recorded 2026-10-10 from `results/u-typed-store-read-facts-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 6,643,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/typed-pointer-stores/README.md](../../../tests/typed-pointer-stores/README.md):

> For the renewed control, apply `l1-read-facts-control.patch` instead of
> `l1-control.patch`. Use `u-typed-store-read-facts-kernel` and
> `u-typed-store-read-facts-control` as the respective build directories and
> `results/u-typed-store-read-facts-20261010` as the output below. Do not apply
> both patches.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-typed-store-read-facts-20261010/extract.json`: cases[5].verdict=rejected
- `u-typed-store-read-facts-20261010/extract.json`: cases[6].verdict=rejected
- `u-typed-store-read-facts-20261010/native.serial.log`: NATIVE input=0 result=0
- `u-typed-store-read-facts-20261010/native.serial.log`: NATIVE input=1 result=0
- `u-typed-store-read-facts-20261010/native.serial.log`: NATIVE input=2 result=0
- `u-typed-store-read-facts-20261010/source-describe.log`: {"call_parameters":4,"container_relations":0,"field_accesses":17,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":17,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-typed-store-read-facts-20261010.tar.gz:artifact-counts`: regular_files=60
- `u-typed-store-read-facts-20261010.tar.gz:artifact-counts`: member_bytes=106613951

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 60 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-typed-store-read-facts-20261010.tar.gz.001.csv](u-typed-store-read-facts-20261010.tar.gz.001.csv).
