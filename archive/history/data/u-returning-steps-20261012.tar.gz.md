# u-returning-steps-20261012.tar.gz

Recorded 2026-10-10 from `results/u-returning-steps-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/returning-steps-20261012.md](../../archive/experiments/u-imports/returning-steps-20261012.md):

> Measurements. Compressed raw:
> `results/u-returning-steps-20261012/`, including all scope attempts, full named
> logs, separate guest outputs, derived inputs, products and compiler sources.
> Images/IR/BTF are read in place. L1 image SHA256
> `537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
> native image SHA256
> `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-returning-steps-20261012/named-pcpu-step-load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-returning-steps-20261012/named-pcpu-step-load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-returning-steps-20261012/diff-bpf-execution-verifier.log.gz`: processed 564 insns (limit 1000000) max_states_per_insn 0 total_states 52 peak_states 52 mark_read 0
- `u-returning-steps-20261012/diff-bpf-execution-execute.log.gz`: RESULT,2045,17606889857441804620,7,11
- `u-returning-steps-20261012/diff-bpf-execution-execute.log.gz`: RESULT,2046,9273175753499968963,119,12
- `u-returning-steps-20261012/diff-bpf-execution-execute.log.gz`: RESULT,2047,6326927182207659291,344,11

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 244 regular files and read 190 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-returning-steps-20261012.tar.gz.001.csv](u-returning-steps-20261012.tar.gz.001.csv).
