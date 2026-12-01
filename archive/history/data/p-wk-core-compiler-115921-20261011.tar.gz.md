# p-wk-core-compiler-115921-20261011.tar.gz

Recorded 2026-10-10 from `results/p-wk-core-compiler-115921-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/wk-core-compiler-115921-20261011.md](../../../experiments/p-asm-files/wk-core-compiler-115921-20261011.md):

> CSV cites
> `results/p-wk-core-compiler-115921-20261011.tar.gz`: 22 selected original
> WK rows, both compiler identities and the checked reader. This reads WK
> `115921Z` at 12:29 UTC; no compilation or KVM run is added. LLVM 18.1.3,
> matching kernel build `c6e040983`; verifier limits unchanged.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-wk-core-compiler-115921-20261011/selected.json`: [0].current.admitted=false
- `p-wk-core-compiler-115921-20261011/selected.json`: [1].current.admitted=false
- `p-wk-core-compiler-115921-20261011/selected.json`: [2].current.admitted=false
- `p-wk-core-compiler-115921-20261011/current-identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `p-wk-core-compiler-115921-20261011/before-identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `p-wk-core-compiler-115921-20261011/checks.log`: PASS: 22 CSV rows match retained WK rows; 2 exchanges + 16 XOR compile; all verdicts pending; 22 changed prepared hashes; existing family evidence linked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-wk-core-compiler-115921-20261011.tar.gz.001.csv](p-wk-core-compiler-115921-20261011.tar.gz.001.csv).
