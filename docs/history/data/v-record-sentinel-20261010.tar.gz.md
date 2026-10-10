# v-record-sentinel-20261010.tar.gz

Recorded 2026-10-10 from `results/v-record-sentinel-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/RECORD-ZERO-SENTINELS-20261010.md](../../../experiments/v-verifier/RECORD-ZERO-SENTINELS-20261010.md):

> Raw `results/v-record-sentinel-20261010/`, compressed as
> `results/v-record-sentinel-20261010.tar.gz`, retains frozen compilers, derived
> units/objects, commands and all guest logs. Canonical IR/BTF/images are
> referenced in place. Only this affected Linux body received scoped loads;
> WK alone measures the image. Key CSV,
> effective inputs and paired outputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-record-sentinel-20261010/differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=3 instructions=203
- `v-record-sentinel-20261010/differential/stock-verifier.log`: processed 3051 insns (limit 1000000) max_states_per_insn 4 total_states 243 peak_states 119 mark_read 0
- `v-record-sentinel-20261010/first-unrolled/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=3 instructions=138
- `v-record-sentinel-20261010/first-unrolled/stock-verifier.log`: processed 192 insns (limit 1000000) max_states_per_insn 4 total_states 20 peak_states 18 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 154 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-record-sentinel-20261010.tar.gz.001.csv](v-record-sentinel-20261010.tar.gz.001.csv).
