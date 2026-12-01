# proto-bpf-loop-wide-guard-form-20261010.tar.gz

Recorded 2026-10-10 from `results/proto-bpf-loop-wide-guard-form-20261010.tar.gz`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bpf-loop-wide-guard-form/README.md](../../../experiments/proto/archive/loops/bpf-loop-wide-guard-form/README.md):

> **Data/raw:**
> results/proto-bpf-loop-wide-guard-form-20261010/
> retains 115 gzip files (4,157,402 bytes): compiler output, seven executed
> source snapshots, KVM output, complete stock logs, admitted public code,
> generated work and separate post-run inspection/script. Bound-33 rejection
> logs are 27,423/27,428 bytes. The archive preserves 60 generated files
> (4,364,676 uncompressed bytes).
> The adjacent 18 CSVs total 463,144 bytes, each below 1 MB. Alongside linked
> extracts, execution.csv, elf.csv, ir.csv,
> frontend.csv, stack.csv,
> functions.csv, jit-entries.csv,
> native-functions.csv, inputs.csv,
> permutations.csv and walks.csv retain scope,
> code and input details. Raw remains; byte-exact archived work retires only
> after this analysis and
> CSVs are pushed. No canonical IR/BTF/image copy, kernel edit, bytecode
> rewrite or whole-image batch. WK's guest helper transports this fixture.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-wide-guard-form-20261010/checks.txt.gz`: libbpf: prog 's33_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-wide-guard-form-20261010/checks.txt.gz`: libbpf: prog 's33_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-wide-guard-form-20261010/parameters.json.gz`: count_widths[0]=64
- `proto-bpf-loop-wide-guard-form-20261010/parameters.json.gz`: count_widths[1]=64
- `proto-bpf-loop-wide-guard-form-20261010/parameters.json.gz`: count_widths[2]=64
- `proto-bpf-loop-wide-guard-form-20261010/results.json.gz`: verification.d31_guard_inline.statistics[0].total_states=30512
- `proto-bpf-loop-wide-guard-form-20261010/results.json.gz`: verification.d32_guard_inline.statistics[0].total_states=29518
- `proto-bpf-loop-wide-guard-form-20261010/results.json.gz`: verification.d33_guard_inline.statistics[0].total_states=31881

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 115 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-wide-guard-form-20261010.tar.gz.001.csv](proto-bpf-loop-wide-guard-form-20261010.tar.gz.001.csv).
