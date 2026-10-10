# p-vector-phis-20261010.tar.gz

Recorded 2026-10-10 from `results/p-vector-phis-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Packed-state CSV cites
> `results/p-vector-phis-20261010.tar.gz`
> (expanded `results/p-vector-phis-20261010/`). LLVM 18.1.3; same-input all-120
> MC comparison remains **29 definitions / 47 aliases / 44 unavailable**, 79
> inline bindings, none lost. Only the six lifted vector originals use scoped
> WK `110731` stages and canonical stock KVM; no original execution.
> BLAKE AVX512 spill slots fall 78→57; RORX rises 64→66 and remains blocked.
> Four previously compiled bodies grow by 4–70 instructions; their load failures
> are unchanged. Native family runs on canonical `2d3e88d9f`, BPF separately on
> retained `070ca0e24`; limits unchanged. No completed WK admission loss;
> WK's next full run supplies image-level admission/closure attribution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-vector-phis-20261010/all-missing-btf.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/.build/p-vector-phis-20261010/baseline-batch', '/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc', '/workspaces/repository/.build/p-vector-phis-20261010/catalog.json', '/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv', '-', '/workspaces/repository/results/p-vector-phis-20261010/baseline.bc', '/workspaces/repository/results/p-vector-phis-20261010/baseline.json', '--kop-bindings-plugin', '/workspaces/repository/.build/p-vector-phis-20261010/baseline-bindings.so']' died with <Signals.SIGABRT: 6>.
- `p-vector-phis-20261010/all-script-syntax.log`: SyntaxError: unmatched ')'
- `p-vector-phis-20261010/baseline-after-frame.log`: error: /workspaces/repository/kernel/lib/crypto/x86/blake2s-core.S:210:0: in function blake2s_compress_avx512 void (ptr, ptr, i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `p-vector-phis-20261010/scoped-extra-candidate/summary.json`: rows[3].subprogram_verdicts[0].instruction=135
- `p-vector-phis-20261010/scoped-extra-candidate/summary.json`: rows[3].failed_subprogram=sha256_transform_ssse3
- `p-vector-phis-20261010/scoped-extra-candidate/summary.json`: rows[3].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 196 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-vector-phis-20261010/all.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-vector-phis-20261010.tar.gz.001.csv](p-vector-phis-20261010.tar.gz.001.csv).
