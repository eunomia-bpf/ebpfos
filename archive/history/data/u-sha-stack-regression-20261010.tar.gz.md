# u-sha-stack-regression-20261010.tar.gz

Recorded 2026-10-10 from `results/u-sha-stack-regression-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 618,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/sha-source-control-20261010.md](../../archive/experiments/u-imports/sha-source-control-20261010.md):

> Inputs: source SHA `4cad50b72725a0d308e7371245f8fd4e35743040373a3c736fffa38f540f1399`,
> read from WK's existing compressed single-function blob; prepared BPF unit
> from `results/u-sha-stack-regression-20261010.tar.gz`,
> `payloads/linear-switches.assembly-requirements.bc` (SHA `f9af0808d76edd6fbd08de68b45b9731e31cdd8ab59bf2f511afbf8cb82a2ae2`).
> LLVM **18.1.3**, BPF **v3**. Canonical stock image SHA `b068d04e…cba3`
> loads the controls; existing canonical-configuration L1 image #32 SHA
> `fefd5968…b0b8` executes them with stock verifier rules/limits unchanged
> (syscall test-run moved unchanged into BPF core). Each guest reports four CPUs.
> Final static objects: `b4ad506c…d651` / `59d70d17…a76b`; global object
> `7c24a371…4505`. Full hashes and commands are retained in raw.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-sha-stack-regression-20261010/post-1-codegen.log`: error: kernel-src/lib/crypto/sha256.c:0:0: in function sha256_blocks_generic void (ptr, i64, ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-sha-stack-regression-20261010/post-1-codegen.log`: error: <unknown>:0:0: in function sha256_blocks_generic void (ptr, i64, ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-sha-stack-regression-20261010/old-abi-types.log`: {"call_parameters":2,"container_relations":0,"field_accesses":16,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":7,"prototypes":0,"read_chain_loads":16,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-sha-stack-regression-20261010.tar.gz:artifact-counts`: member_bytes=2026051
- `u-sha-stack-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2
- `u-sha-stack-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 149 regular files and read 134 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-sha-stack-regression-20261010.tar.gz.001.csv](u-sha-stack-regression-20261010.tar.gz.001.csv).
