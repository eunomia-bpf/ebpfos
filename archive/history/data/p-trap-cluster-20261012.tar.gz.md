# p-trap-cluster-20261012.tar.gz

Recorded 2026-10-10 from `results/p-trap-cluster-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/trap-cluster-20261012.md](../../../experiments/p-asm-files/trap-cluster-20261012.md):

> Raw `results/p-trap-cluster-20261012/`, compressed after publication as
> `results/p-trap-cluster-20261012.tar.gz`; key CSV.
> Compression diagnostics: `results/p-trap-cluster-20261012-compression.json.gz`;
> one streamed archive traversal verifies all 3,477 files before raw removal.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-trap-cluster-20261012/check.log`: {"selected": 317, "compiled": 306, "same_wk_inputs": 317, "dependency_reader_failures": 0, "admission_measured": false}
- `p-trap-cluster-20261012/compile/12686/codegen.gz`: error: kernel-src/include/linux/list.h:0:0: in function __kmem_cache_shrink i32 (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `p-trap-cluster-20261012/compile/10130/assembly-requirements.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/p-trap-cluster-20261012/10130/types.bc", "-o", "/workspaces/repository/.build/p-trap-cluster-20261012/10130/assembly-requirements.bc"], "rc": 0}
- `p-trap-cluster-20261012/compile/10130/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/p-trap-cluster-20261012/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/p-trap-cluster-20261012/10130/idioms.bc", "-o", "/workspaces/repository/.build/p-trap-cluster-20261012/10130/assembly.bc"], "rc": 0}
- `p-trap-cluster-20261012/dependencies-before.log`: subprocess.CalledProcessError: Command '['llc-18', '-filetype=obj', PosixPath('/tmp/tmpqgdad8tr/linked-exceptions.ll'), '-o', PosixPath('/tmp/tmpqgdad8tr/linked-exceptions.o')]' returned non-zero exit status 1.
- `p-trap-cluster-20261012/dependencies-before.log`: FAILED (errors=1)
- `p-trap-cluster-20261012/summary.json`: dependency_reader_failures=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,477 regular files and read 2,215 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-trap-cluster-20261012.tar.gz.001.csv](p-trap-cluster-20261012.tar.gz.001.csv), [p-trap-cluster-20261012.tar.gz.002.csv](p-trap-cluster-20261012.tar.gz.002.csv), [p-trap-cluster-20261012.tar.gz.003.csv](p-trap-cluster-20261012.tar.gz.003.csv), [p-trap-cluster-20261012.tar.gz.004.csv](p-trap-cluster-20261012.tar.gz.004.csv).
