# u-packet-core-replay-20261010.tar.gz

Recorded 2026-10-10 from `results/u-packet-core-replay-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/scalar-argument-packet-lifetimes.md](../../../docs/lessons/scalar-argument-packet-lifetimes.md):

> The same frozen recipe also restores core `event_trace_init_fields`: eleven
> packets share a 48-byte area, the complete body reaches an 80-byte stack
> offset including its logging path, and code generation emits 221 instructions.
> The targeted `perf_event_ksymbol` check remains a stock stack failure: its
> source already has overlapping 40-byte record and 512-byte name storage.
> Shortening compiler-owned packet lifetimes does not shrink simultaneous
> source objects or authorize moving them into shared storage. Both positive
> and negative logs are in `results/u-packet-core-replay-20261010.tar.gz`, with
> a retained `summary.json`; original-body admission and execution await WK.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-packet-core-replay-20261010/event-trace/baseline-codegen.log`: error: kernel-src/kernel/trace/trace_events.c:4810:3: in function event_trace_init_fields void (): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-packet-core-replay-20261010/event-trace/baseline-codegen.log`: error: kernel-src/kernel/trace/trace_events.c:4813:3: in function event_trace_init_fields void (): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-packet-core-replay-20261010/event-trace/fixed-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":1,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-packet-core-replay-20261010.tar.gz:artifact-counts`: regular_files=26
- `u-packet-core-replay-20261010.tar.gz:artifact-counts`: member_bytes=57369
- `u-packet-core-replay-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 26 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-packet-core-replay-20261010.tar.gz.001.csv](u-packet-core-replay-20261010.tar.gz.001.csv).
