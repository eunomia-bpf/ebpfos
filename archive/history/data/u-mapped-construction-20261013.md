# u-mapped-construction-20261013

Recorded 2026-10-10 from `results/u-mapped-construction-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/mapped-construction-20261013.md](../../archive/experiments/u-imports/mapped-construction-20261013.md):

> One matched before/after field-tool build uses the frozen source commit in
> `results/u-mapped-construction-20261013/build-receipt.json.gz`; only the two
> rule headers differ. Six selected inputs retain exact scalar authority,
> load authority, writer rows, source sites and nullable tables. Both original
> constructors and the constructor linked with its real initialization helper
> also retain exact postconditions and call summaries. Their seven/six returned
> field results remain unresolved. Loaded-child writes in the initializer and
> unmodeled allocation/alias effects are still missing proof; a successful
> allocation check alone cannot promote the field.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-mapped-construction-20261013/allocator-scope-pcpu_next_md_free_region.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-mapped-construction-20261013/allocator-scope-pcpu_next_md_free_region.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-mapped-construction-20261013/allocator-scope-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 823630 (timeout)
- `u-mapped-construction-20261013/fixture-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/u-mapped-construction/fixture-types.bc", "-o", "/workspaces/repository/.build/u-mapped-construction/fixture-assembly-requirements.bc"], "rc": 0}
- `u-mapped-construction-20261013/fixture-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/memory.so", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/bounds.so", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/cttz.so", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/returns.so", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/offsets.so", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/loop-counts.so", "-passes=function(ebpfos-scalar-pair-progre
- `u-mapped-construction-20261013/fixture-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/.build/u-mapped-construction/fixture-optimize.bc", "-o", "/workspaces/repository/.build/u-mapped-construction/fixture-memory-lowering.bc"], "rc": 0}
- `u-mapped-construction-20261013/native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 824157 (timeout)
- `u-mapped-construction-20261013/fixture-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-core-loop-progress/frozen-products/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-mapped-construction/fixture-idioms.bc", "-o", "/workspaces/repository/.build/u-mapped-construction/fixture-assembly.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 52 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-mapped-construction-20261013.001.csv](u-mapped-construction-20261013.001.csv).
