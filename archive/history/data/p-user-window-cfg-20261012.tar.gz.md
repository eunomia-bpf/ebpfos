# p-user-window-cfg-20261012.tar.gz

Recorded 2026-10-10 from `results/p-user-window-cfg-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/user-window-cfg-20261012.md](../../../experiments/p-asm-files/user-window-cfg-20261012.md):

> Native Linux #14 runs separately from fixture-free L1 #28. The family carries
> an open window through 1–8 loop iterations and both cleanup arms; arithmetic
> flags are caller-clobbered, and no user memory is accessed. The old lowering
> still refuses that source CFG. One initial standalone-lifter/plugin mismatch
> failed before any guest; raw retains it. Guests are bounded/owned and cleaned
> up. No separate whole-image run or canonical asset copy; the private native
> build was reused in place.
>
> Raw: `results/p-user-window-cfg-20261012/`, compressed after publication as
> `results/p-user-window-cfg-20261012.tar.gz`; key CSV
> retains exact images, counts, verdicts and remaining diagnostics.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-user-window-cfg-20261012/family/assembly-report.json`: functions[0].abi_failure=
- `p-user-window-cfg-20261012/family/assembly-report.json`: functions[0].decode_failure=
- `p-user-window-cfg-20261012/family/assembly-report.json`: functions[0].failure=
- `p-user-window-cfg-20261012/originals/before/757/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-user-window-cfg-20261012/tools-before/types.so", "-load-pass-plugin=/workspaces/repository/.build/p-user-window-cfg-20261012/tools-before/abi.so", "-load-pass-plugin=/workspaces/repository/.build/p-user-window-cfg-20261012/tools-before/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/p-user-window-cfg-20261012/tools-before/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/p-user-window-cfg-20261012/tools-before/fences.so", "-load-pass-plugin=/workspaces/repository/.build/p-user-window-cfg-20261012/tools-before/wide-integers.so", "
- `p-user-window-cfg-20261012/originals/before/757/types.gz`: pointer_result_abi get_sigframe
- `p-user-window-cfg-20261012/originals/before/757/types.gz`: {"call_parameters":2,"container_relations":0,"field_accesses":41,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"integer_pointer_values":8,"koperation_pointer_results":1,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":80,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 494 regular files and read 332 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-user-window-cfg-20261012.tar.gz.001.csv](p-user-window-cfg-20261012.tar.gz.001.csv).
