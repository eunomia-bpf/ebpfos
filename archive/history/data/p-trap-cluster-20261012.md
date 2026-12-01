# p-trap-cluster-20261012

Recorded 2026-10-10 from `results/p-trap-cluster-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/trap-cluster-20261012.md](../../../experiments/p-asm-files/trap-cluster-20261012.md):

> Raw `results/p-trap-cluster-20261012/`, compressed after publication as
> `results/p-trap-cluster-20261012.tar.gz`; key CSV.
> Compression diagnostics: `results/p-trap-cluster-20261012-compression.json.gz`;
> one streamed archive traversal verifies all 3,477 files before raw removal.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-trap-cluster-20261012/dependencies-baseline.log`: FAIL: test_linked_exception_records_keep_each_handler (tools.componentizer.whole_kernel.test_compiled_calls.CompiledCalls.test_linked_exception_records_keep_each_handler)
- `p-trap-cluster-20261012/dependencies-baseline.log`: AssertionError: 1 != 0 : b'invalid exception entry name\n'
- `p-trap-cluster-20261012/dependencies-baseline.log`: self.assertEqual(result.returncode,0,result.stderr)
- `p-trap-cluster-20261012/compile/12738/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/types.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/abi.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/fences.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-ob
- `p-trap-cluster-20261012/compile/12738/types.gz`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-trap-cluster-20261012/compile/12738/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/p-trap-cluster-20261012/units/12738.bc", "-o", "/workspaces/repository/.build/p-trap-cluster-20261012/12738/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,477 regular files and read 2,215 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-trap-cluster-20261012.001.csv](p-trap-cluster-20261012.001.csv), [p-trap-cluster-20261012.002.csv](p-trap-cluster-20261012.002.csv), [p-trap-cluster-20261012.003.csv](p-trap-cluster-20261012.003.csv), [p-trap-cluster-20261012.004.csv](p-trap-cluster-20261012.004.csv).
