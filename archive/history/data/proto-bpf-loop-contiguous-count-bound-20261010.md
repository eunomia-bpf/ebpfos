# proto-bpf-loop-contiguous-count-bound-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-contiguous-count-bound-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/README.md](../../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/README.md):

> **Data/raw:**
> results/proto-bpf-loop-contiguous-count-bound-20261010/
> retains 80 gzip files (4,488,941 bytes): compiler output, seven executed
> source snapshots, KVM output, full stock verifier logs and generated work,
> plus a separate post-run inspection script and its output. The six complete
> rejection logs are 664,816 bytes (bound 31) and 664,867 bytes each (32–36).
> The archive preserves 24 generated files (4,349,224 uncompressed bytes).
> The adjacent 19 CSVs total 383,935 bytes, each below 1 MB. Alongside linked
> extracts, checks.csv, functions.csv and
> jit-entries.csv explicitly have zero data rows;
> execution.csv records the executed scope.
> proof-delta.csv, code.csv, elf.csv,
> ir.csv, frontend.csv, stack.csv,
> native-functions.csv, inputs.csv,
> permutations.csv and walks.csv retain code
> and input details. Raw remains; byte-exact archived work retires only after
> this analysis and CSVs are pushed. No canonical IR/BTF/image copy, kernel/product change,
> bytecode rewriting or whole-image batch. WK's guest helper transports
> only this small fixture.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-contiguous-count-bound-20261010/checks.txt.gz`: libbpf: prog 'b31_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-contiguous-count-bound-20261010/checks.txt.gz`: libbpf: prog 'b31_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-contiguous-count-bound-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-loop-contiguous-count-bound-20261010/parameters.json.gz`: counts[1]=112
- `proto-bpf-loop-contiguous-count-bound-20261010/results.json.gz`: verification.b34_guard_inline.statistics[0].total_states=32348
- `proto-bpf-loop-contiguous-count-bound-20261010/results.json.gz`: verification.b35_guard_inline.statistics[0].total_states=32348
- `proto-bpf-loop-contiguous-count-bound-20261010/results.json.gz`: verification.b36_guard_inline.statistics[0].total_states=32348

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The KVM fixture guards the requested visits with adjacent upper bounds while a separate unit-step counter tracks a branching circular cursor. The [CSV](proto-bpf-loop-contiguous-count-bound-20261010.001.csv) retains parameters, stock admission failures and verifier statistics. All guarded entries hit the unchanged processed-instruction limit; they do not execute as BPF. Their statistics are stopped verification work, not completed costs. The additional source guard also changes control flow relative to the mask fixture, so the comparison does not isolate bound size. No Linux or whole-kernel admission gain follows.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-contiguous-count-bound-20261010.001.csv](proto-bpf-loop-contiguous-count-bound-20261010.001.csv).
