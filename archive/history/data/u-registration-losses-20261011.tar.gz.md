# u-registration-losses-20261011.tar.gz

Recorded 2026-10-10 from `results/u-registration-losses-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/registration-losses-20261011.md](../../archive/experiments/u-imports/registration-losses-20261011.md):

> WK `081925Z` lost these four at `locked_or8` registration before body checks.
> The already-pushed kernel **743b4ca42** repairs duplicate hook registration;
> this control uses **c6e040983**, fresh descriptor IDs and the exact frozen WK
> compiler recipe. Each real canonical body passes its independent global check
> (185/51/44/84 processed instructions); none of these four source entries executes.
> No verifier limit, permission, memory representation or annotation changes (**+0**).
> The instruction-family differential uses initialized private data, not live
> mitigation state; it does not prove concurrency or source-closure completion.
> Raw `results/u-registration-losses-20261011/` is compressed and retained.
> The first final summary assertion counted its CSV header; saved-output parsing
> corrected that count without another build or KVM run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-registration-losses-20261011/compile/1253/assembly-requirements.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/u-registration-losses/compile-1253/types.bc", "-o", "/workspaces/repository/.build/u-registration-losses/compile-1253/assembly-requirements.bc"], "rc": 0}
- `u-registration-losses-20261011/compile/1253/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-registration-losses/compile-1253/idioms.bc", "-o", "/workspaces/repository/.build/u-registration-losses/compile-1253/assembly.bc"], "rc": 0}
- `u-registration-losses-20261011/compile/1253/optimize.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/memory.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/bounds.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/cttz.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/returns.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/offsets.so", "-passes=ebpfos-source-return-types,ebpfos-memory-loops,function(ebpfos-coupled-bounds,ebpfos-constant-pointer-offsets),ebpfos-lower-cttz,default<O2>", "/workspaces/repository
- `u-registration-losses-20261011/compile/1305/types.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":3,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-registration-losses-20261011/compile/1305/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/sections.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/u-registration-losses/tools/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/u-registration-losses/prepared-1305/linked.bc", "-o", "/workspaces/repository/.build/u-registration-losses/compile-1305/idioms.bc"], "rc": 0}
- `u-registration-losses-20261011/wk-identity.json.gz`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 110 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-registration-losses-20261011.tar.gz.001.csv](u-registration-losses-20261011.tar.gz.001.csv).
