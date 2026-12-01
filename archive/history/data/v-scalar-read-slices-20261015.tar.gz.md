# v-scalar-read-slices-20261015.tar.gz

Recorded 2026-10-10 from `results/v-scalar-read-slices-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/READ-SLICES-BEFORE-CAPTURES-20261015.md](../../../experiments/v-verifier/READ-SLICES-BEFORE-CAPTURES-20261015.md):

> Raw: `results/v-scalar-read-slices-20261015/`, including checked `checks.tar.gz`. Frozen compiler `4bdeb2c4fd`, LLVM18.1.3, unchanged L1 image `351475e5dc93`; admission four CPUs/4GiB, differential four CPUs/1GiB with separate canonical native image `20261006-2d3e88d9f`. Canonical inputs are borrowed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-scalar-read-slices-20261015/differential/bpf-before.txt.gz`: libbpf: prog 'scalar_read_probe': BPF program load failed: -EACCES
- `v-scalar-read-slices-20261015/differential/bpf-before.txt.gz`: libbpf: prog 'scalar_read_probe': failed to load: -EACCES
- `v-scalar-read-slices-20261015/differential/candidate-types.log.gz`: {"call_parameters":2,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `v-scalar-read-slices-20261015/identity.json.gz`: hashes..build/v-scalar-read-slices-20261015/toolkit/loop-counts.so=9671eb6a83aa1b1c021f435753d075350bf9d3edf0512a03271dbe579450415f
- `v-scalar-read-slices-20261015/identity.json.gz`: current_pass_source=9fef7e234116808497ab9315a2390d33e0345ccf
- `v-scalar-read-slices-20261015/identity.json.gz`: current_pass_sha256=bf29699ed2987ea3e47e0d73743ef24be00f3c94ad4ac714334953c35fb2626e

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 371 regular files and read 91 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-scalar-read-slices-20261015.tar.gz.001.csv](v-scalar-read-slices-20261015.tar.gz.001.csv), [v-scalar-read-slices-20261015.tar.gz.002.csv](v-scalar-read-slices-20261015.tar.gz.002.csv), [v-scalar-read-slices-20261015.tar.gz.003.csv](v-scalar-read-slices-20261015.tar.gz.003.csv), [v-scalar-read-slices-20261015.tar.gz.004.csv](v-scalar-read-slices-20261015.tar.gz.004.csv), [v-scalar-read-slices-20261015.tar.gz.005.csv](v-scalar-read-slices-20261015.tar.gz.005.csv), [v-scalar-read-slices-20261015.tar.gz.006.csv](v-scalar-read-slices-20261015.tar.gz.006.csv), [v-scalar-read-slices-20261015.tar.gz.007.csv](v-scalar-read-slices-20261015.tar.gz.007.csv), [v-scalar-read-slices-20261015.tar.gz.008.csv](v-scalar-read-slices-20261015.tar.gz.008.csv), [v-scalar-read-slices-20261015.tar.gz.009.csv](v-scalar-read-slices-20261015.tar.gz.009.csv), [v-scalar-read-slices-20261015.tar.gz.010.csv](v-scalar-read-slices-20261015.tar.gz.010.csv), [v-scalar-read-slices-20261015.tar.gz.011.csv](v-scalar-read-slices-20261015.tar.gz.011.csv), [v-scalar-read-slices-20261015.tar.gz.012.csv](v-scalar-read-slices-20261015.tar.gz.012.csv), [v-scalar-read-slices-20261015.tar.gz.013.csv](v-scalar-read-slices-20261015.tar.gz.013.csv), [v-scalar-read-slices-20261015.tar.gz.014.csv](v-scalar-read-slices-20261015.tar.gz.014.csv), [v-scalar-read-slices-20261015.tar.gz.015.csv](v-scalar-read-slices-20261015.tar.gz.015.csv), [v-scalar-read-slices-20261015.tar.gz.016.csv](v-scalar-read-slices-20261015.tar.gz.016.csv), [v-scalar-read-slices-20261015.tar.gz.017.csv](v-scalar-read-slices-20261015.tar.gz.017.csv).
