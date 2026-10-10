# p-assembly-inputs-20261010.tar.gz

Recorded 2026-10-10 from `results/p-assembly-inputs-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Assembly-input CSV cites
> `results/p-assembly-inputs-20261010.tar.gz`
> (expanded `results/p-assembly-inputs-20261010/`). Both all-120 arms use the
> same frozen LLVM 18.1.3 MC compiler and canonical 25-descriptor BTF/features;
> only input preparation changes. The existing
> `p-string-ports` archive now
> supplies WK's **29 source objects / 66 matched functions** and is an active
> compiler input. No canonical IR/BTF/image is copied. Six BLAKE/SHA bodies and
> `__memmove`, `__memset`, `__pi_memcpy`, `__pi_memset` regain definitions.
> Only these ten use scoped WK `110731` stages and canonical stock KVM;
> no original is executed. Family native execution uses canonical Linux,
> BPF separately uses retained `070ca0e24`. The family orchestrator redirects
> the real lifter to the restored catalog; it substitutes no execution result.
> WK's watcher includes the preparation code and source archive; the next
> full run supplies admission/closure attribution. No completed WK admission
> losses. STAC/context, descriptors and frame bounds remain unresolved.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-assembly-inputs-20261010/scoped.log`: {'id': 0, 'function': 'blake2s_compress_avx512', 'compiled': False, 'compiler_stage': 'codegen', 'compiler_message': 'error: /workspaces/repository/kernel/lib/crypto/x86/blake2s-core.S:210:0: in function blake2s_compress_avx512 void (ptr, ptr, i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.', 'admitted': False, 'verification': 'not_compiled'}
- `p-assembly-inputs-20261010/scoped.log`: {'id': 6, 'function': 'sha256_transform_rorx', 'compiled': False, 'compiler_stage': 'codegen', 'compiler_message': 'error: /workspaces/repository/kernel/lib/crypto/x86/sha256-avx2-asm.S:525:0: in function sha256_transform_rorx void (ptr, ptr, i64): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.', 'admitted': False, 'verification': 'not_compiled'}
- `p-assembly-inputs-20261010/scoped.log`: {'id': 1, 'function': 'blake2s_compress_ssse3', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 909, 'load_preparation': 'ready'}
- `p-assembly-inputs-20261010/scoped.log`: {'id': 4, 'function': 'sha256_ni_transform', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 2944, 'load_preparation': 'ready'}
- `p-assembly-inputs-20261010/baseline.json`: functions[119].decode_failure=
- `p-assembly-inputs-20261010/baseline.json`: functions[119].failure=no observed caller ABI
- `p-assembly-inputs-20261010/baseline.json`: functions[119].status=unavailable

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 189 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-assembly-inputs-20261010.tar.gz.001.csv](p-assembly-inputs-20261010.tar.gz.001.csv).
