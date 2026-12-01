# p-callbr-outputs-20261011.tar.gz

Recorded 2026-10-10 from `results/p-callbr-outputs-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Core output readback CSV cites
> `results/p-callbr-outputs-20261011.tar.gz`
> (expanded `results/p-callbr-outputs-20261011/`). One original compilation
> attempt uses frozen WK `020934` stages and the selector-read image/BTF; LLVM
> 18.1.3. No new rule, KVM execution or full-image batch.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-callbr-outputs-20261011/current-WK-summary.json`: statuses.libbpf_failure=10924
- `p-callbr-outputs-20261011/current-WK-summary.json`: statuses.verifier_failure=879
- `p-callbr-outputs-20261011/WK-frozen-identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `p-callbr-outputs-20261011/checks.json`: latest_completed_replay_lost.admitted=0
- `p-callbr-outputs-20261011/current-WK-summary.json`: admitted=2548
- `p-callbr-outputs-20261011/current-WK-summary.json`: gradient_delta.admitted.net=3
- `p-callbr-outputs-20261011/current-WK-summary.json`: gradient_delta.admitted.gained=3
- `p-callbr-outputs-20261011/current-WK-summary.json`: gradient_delta.admitted.lost=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 24 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-callbr-outputs-20261011.tar.gz.001.csv](p-callbr-outputs-20261011.tar.gz.001.csv), [p-callbr-outputs-20261011.tar.gz.002.csv](p-callbr-outputs-20261011.tar.gz.002.csv).
