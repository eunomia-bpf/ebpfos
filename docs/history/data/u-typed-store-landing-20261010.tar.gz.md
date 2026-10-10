# u-typed-store-landing-20261010.tar.gz

Recorded 2026-10-10 from `results/u-typed-store-landing-20261010.tar.gz`. Run date 2026-10-10 (name); lane U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/u-imports/typed-store-landing-20261010.md](../../../experiments/u-imports/typed-store-landing-20261010.md):

> Raw: `results/u-typed-store-landing-20261010/`: `before/` preserves the unsafe
> admission, `after/` and `retained-scope/` the intermediate corrections, `final/`
> the landed-source run. Commands, serial/verifier logs, source/field/object
> snapshots, configuration and product build logs are retained. Product object
> build and checkpatch pass; initial fixture-split and pinned-header failures are
> retained as host diagnostics. Active `.build/u-nullable-store-*` directories
> are reused for the next memory-model step. Raw retires only after this analysis
> and extracts are pushed; its byte-verified archive will remain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-typed-store-landing-20261010/after/candidate.serial.log`: libbpf: prog 'control': BPF program load failed: -EACCES
- `u-typed-store-landing-20261010/after/candidate.serial.log`: libbpf: prog 'control': failed to load: -EACCES
- `u-typed-store-landing-20261010/after/candidate.serial.log`: BPF input=0 result=0 rc=0
- `u-typed-store-landing-20261010/after/candidate.serial.log`: BPF input=1 result=0 rc=0
- `u-typed-store-landing-20261010/after/candidate.serial.log`: BPF input=2 result=0 rc=0
- `u-typed-store-landing-20261010/retained-scope/native.serial.log`: NATIVE input=62 result=0
- `u-typed-store-landing-20261010/retained-scope/native.serial.log`: NATIVE input=63 result=1
- `u-typed-store-landing-20261010/retained-scope/source-describe.log`: {"call_parameters":12,"container_relations":0,"field_accesses":116,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":16,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":127,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 146 regular files and read 100 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-typed-store-landing-20261010/final-run.log: text exceeded the reader limit; its size is recorded in the CSV
- u-typed-store-landing-20261010/fixture-before.json: scalar include/uapi/linux/bpf.h too large for a key-data record
- u-typed-store-landing-20261010/fixture-before.json: scalar kernel/bpf/syscall.c too large for a key-data record
- u-typed-store-landing-20261010/retained-scope.log: text exceeded the reader limit; its size is recorded in the CSV
- u-typed-store-landing-20261010/run.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [u-typed-store-landing-20261010.tar.gz.001.csv](u-typed-store-landing-20261010.tar.gz.001.csv).
